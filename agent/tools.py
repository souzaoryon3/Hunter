"""Ferramentas do assistente: somente leitura, parametrizadas e limitadas.

O usuario vem sempre do JWT (ctx.user_id), nunca dos argumentos do modelo.
"""

import json
import math
import unicodedata
from dataclasses import dataclass
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from starlette.concurrency import run_in_threadpool

from backend.repositories import alerts as alerts_repo
from backend.repositories import products as products_repo
from data_mining.analysis import analytical_history, statistics
from data_mining.repository import observations

MAX_RESULT_CHARS = 15000
BRASILIA = timezone(timedelta(hours=-3))
ISO_STAMP = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}')


@dataclass
class ToolContext:
    conn: object
    user_id: int


class ToolArgumentError(ValueError):
    pass


def _fn(name, description, properties, required=()):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(required),
                "additionalProperties": False,
            },
        },
    }


TERMO = {"type": "string", "description": "Nome ou parte do nome do produto, ex.: 'mouse g502'."}
TOOLS = [
    _fn(
        "buscar_produtos",
        "Busca produtos no catalogo pelo nome e devolve o preco mais recente de cada oferta. "
        "Use primeiro para descobrir o produto_id antes de consultar o historico.",
        {
            "termo": TERMO,
            "loja": {"type": "string", "description": "Filtra por uma loja exata (opcional)."},
            "preco_max": {"type": "number", "description": "Preco maximo em reais (opcional)."},
            "limite": {"type": "integer", "description": "Quantidade de resultados, 1 a 10.", "default": 8},
        },
        ["termo"],
    ),
    _fn(
        "estatisticas_produto",
        "Historico observado de um produto: preco atual, minimo, maximo, medio, variacao, queda recente, "
        "volatilidade, quantidade de observacoes e serie das coletas mais recentes com media movel.",
        {
            "produto_id": {"type": "integer", "description": "ID retornado por buscar_produtos."},
            "dias": {"type": "integer", "description": "Janela em dias, 1 a 365.", "default": 90},
        },
        ["produto_id"],
    ),
    _fn(
        "comparar_lojas",
        "Menor preco atual por loja para um termo de busca. Os nomes podem corresponder a modelos "
        "diferentes; confira o nome antes de afirmar que e o mesmo produto.",
        {"termo": TERMO},
        ["termo"],
    ),
    _fn(
        "oportunidades",
        "Produtos com queda de preco detectada no historico recente, ordenados pela maior queda.",
        {
            "dias": {"type": "integer", "description": "Janela em dias, 1 a 90.", "default": 30},
            "termo": {"type": "string", "description": "Filtra pelo nome (opcional)."},
            "preco_max": {"type": "number", "description": "Preco atual maximo em reais (opcional)."},
            "limite": {"type": "integer", "description": "1 a 10.", "default": 8},
        },
    ),
    _fn(
        "meus_alertas",
        "Alertas de preco do usuario logado, com o preco desejado, a melhor oferta atual e a distancia ate o alvo.",
        {},
    ),
]
TOOL_NAMES = frozenset(t["function"]["name"] for t in TOOLS)


def _text(args, name, required=False, max_length=100):
    value = args.get(name)
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ToolArgumentError(f"'{name}' deve ser um texto nao vazio.")
    return value.strip()[:max_length]


def _int(args, name, default, low, high):
    value = args.get(name, default)
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or int(value) != value):
        raise ToolArgumentError(f"'{name}' deve ser inteiro.")
    return max(low, min(high, int(value)))


def _price(args, name):
    value = args.get(name)
    if value is None:
        return None
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or not 0 < value <= 1_000_000_000):
        raise ToolArgumentError(f"'{name}' deve ser um valor positivo.")
    return float(value)


def _offer(row):
    return {
        "produto_id": row.get("produto_id"),
        "nome": row.get("nome"),
        "loja": row.get("loja"),
        "preco": row.get("preco"),
        "preco_cartao": row.get("preco_cartao"),
        "frete_gratis": row.get("frete_gratis"),
        "coletado_em": row.get("coletado_em"),
        "historico_disponivel": row.get("historico_disponivel"),
        "link": row.get("link"),
    }


def _fold(text):
    return unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()


SEARCH_SCAN = 500


def _words(termo):
    return [w for w in _fold(termo).split() if len(w) >= 2] or [_fold(termo)]


def _matches(name, words):
    folded = _fold(name or "")
    return all(w in folded for w in words)


async def _search(ctx, termo, loja, price_max, limit, observed=True):
    """Varias palavras em qualquer ordem e sem diferenciar acentos: busca pela mais longa
    e filtra pelas demais."""
    words = _words(termo)
    if len(words) == 1:
        result = await products_repo.search(ctx.conn, words[0], None, price_max, loja, "priceAsc", False,
                                            observed, 1, limit, accent_insensitive=True)
        return result["total"], result["produtos"]
    anchor = max(words, key=len)
    result = await products_repo.search(ctx.conn, anchor, None, price_max, loja, "priceAsc", False,
                                        observed, 1, SEARCH_SCAN, accent_insensitive=True)
    rows = [r for r in result["produtos"] if _matches(r["nome"], words)]
    return len(rows), rows[:limit]


async def _history_ready(conn):
    return await products_repo.history_available(conn)


async def buscar_produtos(ctx, args):
    termo = _text(args, "termo", required=True)
    loja = _text(args, "loja")
    if loja is not None and loja not in await products_repo.shops(ctx.conn):
        return {"erro": "Loja nao cadastrada.", "lojas_validas": await products_repo.shops(ctx.conn)}
    total, rows = await _search(ctx, termo, loja, _price(args, "preco_max"), _int(args, "limite", 8, 1, 10))
    return {"total_encontrado": total, "produtos": [_offer(r) for r in rows]}


async def estatisticas_produto(ctx, args):
    product_id = _int(args, "produto_id", None, 1, 2**62)
    days = _int(args, "dias", 90, 1, 365)
    if not await _history_ready(ctx.conn):
        return {"erro": "Historico ainda nao ativado neste ambiente."}
    item = await products_repo.product(ctx.conn, product_id)
    if not item:
        return {"erro": "Produto nao encontrado."}
    rows = await observations(ctx.conn, days, product_id)
    if not rows:
        return {"produto_id": product_id, "loja": item["loja"], "link": item["link"],
                "erro": f"Sem observacoes datadas nos ultimos {days} dias."}
    stats = await run_in_threadpool(statistics, rows)
    series = await run_in_threadpool(analytical_history, rows)
    return {
        "produto": dict(stats["produtos"][0], link=item["link"]) if stats["produtos"] else None,
        "dias": days,
        "serie_recente": series[-20:],
        "observacoes_na_serie": len(series),
        "aviso": stats["mensagem"],
    }


async def comparar_lojas(ctx, args):
    termo = _text(args, "termo", required=True)
    total, rows = await _search(ctx, termo, None, None, SEARCH_SCAN, observed=False)
    best = {}
    for row in rows:
        best.setdefault(row["loja"], row)  # ja vem ordenado por preco crescente
    return {
        "total_encontrado": total,
        "por_loja": sorted((_offer(r) for r in best.values()), key=lambda r: r["preco"]),
    }


async def oportunidades(ctx, args):
    days = _int(args, "dias", 30, 1, 90)
    termo = _text(args, "termo")
    words = _words(termo) if termo else []
    price_max = _price(args, "preco_max")
    limit = _int(args, "limite", 8, 1, 10)
    if not await _history_ready(ctx.conn):
        return {"erro": "Historico ainda nao ativado neste ambiente."}
    try:
        rows = await observations(ctx.conn, days)
    except ValueError as exc:
        return {"erro": str(exc)}
    stats = await run_in_threadpool(statistics, rows)
    found = [
        p for p in stats["produtos"]
        if p["queda_detectada"] and _matches(p["nome"], words)
        and (price_max is None or p["preco_atual"] <= price_max)
    ]
    found.sort(key=lambda p: p["queda_recente_percentual"] or 0, reverse=True)
    return {
        "dias": days,
        "produtos_analisados": stats["resumo"]["produtos"],
        "com_mais_de_uma_observacao": sum(p["observacoes"] >= 2 for p in stats["produtos"]),
        "quedas": found[:limit],
        "criterio": f"Queda de pelo menos {stats['limiar_percentual']}% entre as duas ultimas coletas, "
                    "com coleta recente e produto disponivel. 'oportunidade' exige ainda 3 coletas em 2 dias "
                    "e preco abaixo da media anterior.",
        "aviso": stats["mensagem"],
    }


async def meus_alertas(ctx, args):
    rows = await alerts_repo.list_owned(ctx.conn, ctx.user_id)
    items = []
    for row in rows:
        target, current = float(row["preco"]), row["preco_atual"]
        items.append({
            "alerta_id": row["id"],
            "produto": row["produto"],
            "preco_desejado": target,
            "melhor_oferta_atual": current,
            "loja": row["loja"],
            "link": row["link"],
            "atingido": current is not None and current <= target,
            "falta_percentual": None if current is None else round((float(current) / target - 1) * 100, 2),
        })
    return {"alertas": items, "total": len(items)}


HANDLERS = {
    "buscar_produtos": buscar_produtos,
    "estatisticas_produto": estatisticas_produto,
    "comparar_lojas": comparar_lojas,
    "oportunidades": oportunidades,
    "meus_alertas": meus_alertas,
}


def _json_default(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value)


def _local(value):
    """Datas com fuso viram horario de Brasilia: o modelo nao precisa converter UTC."""
    if isinstance(value, dict):
        return {k: _local(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_local(v) for v in value]
    if isinstance(value, str) and ISO_STAMP.match(value):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return value
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(BRASILIA).isoformat()
    return value


def dumps(result):
    text = json.dumps(_local(result), ensure_ascii=False, default=_json_default)
    if len(text) > MAX_RESULT_CHARS:
        text = text[:MAX_RESULT_CHARS] + '... [resultado truncado]'
    return text


async def run_tool(name, raw_arguments, ctx):
    """Sempre devolve texto para o modelo; argumentos invalidos viram mensagem de erro."""
    if name not in TOOL_NAMES:
        return dumps({"erro": f"Ferramenta desconhecida: {name}."})
    try:
        args = json.loads(raw_arguments or "{}")
        if not isinstance(args, dict):
            raise ToolArgumentError("Argumentos devem ser um objeto JSON.")
        return dumps(await HANDLERS[name](ctx, args))
    except json.JSONDecodeError:
        return dumps({"erro": "Argumentos em JSON invalido."})
    except ToolArgumentError as exc:
        return dumps({"erro": str(exc)})
    except (ValueError, OverflowError) as exc:
        # Ex.: limite de observacoes excedido; vira mensagem para o modelo, nao HTTP 500.
        return dumps({"erro": str(exc) or "Consulta invalida."})
