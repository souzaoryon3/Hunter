"""Rotas do assistente; exige login e a migracao 010 (limite por usuario)."""

import asyncio
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from agent.config import AgentNotConfigured, AgentSettings
from agent.llm import DeepSeekClient, LLMError
from agent.service import answer
from backend import database
from backend.repositories import products as products_repo
from data_mining.analysis import analytical_history, price_insight
from data_mining.repository import observations
from starlette.concurrency import run_in_threadpool
from backend.dependencies import usuario_autenticado

SUGESTOES = [
    {"categoria": "Preço de um produto", "perguntas": [
        "O preço do mouse Logitech G502 está bom agora?",
        "Qual foi o menor preço observado do headset HyperX Cloud?",
        "Esse produto caiu de preço desde a última coleta?",
    ]},
    {"categoria": "Comparar lojas", "perguntas": [
        "Onde está mais barato um teclado mecânico agora?",
        "Qual loja tem o mousepad gamer mais barato?",
    ]},
    {"categoria": "Oportunidades", "perguntas": [
        "Quais produtos tiveram as maiores quedas de preço nesta semana?",
        "Tem alguma oportunidade de monitor abaixo de R$ 1.000?",
    ]},
    {"categoria": "Meus alertas", "perguntas": [
        "Algum produto dos meus alertas está perto do preço que eu defini?",
        "Qual dos meus alertas está mais longe do preço desejado?",
    ]},
]


class Turno(BaseModel):
    papel: Literal["usuario", "assistente"]
    texto: str = Field(min_length=1, max_length=4000)


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=3, max_length=1000)
    historico: list[Turno] = Field(default_factory=list, max_length=10)

    @field_validator("pergunta", mode="before")
    @classmethod
    def limpar(cls, value):
        return value.strip() if isinstance(value, str) else value


def get_agent_client():
    try:
        return DeepSeekClient(AgentSettings.load())
    except AgentNotConfigured as exc:
        raise HTTPException(503, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(503, f"Assistente mal configurado: {exc}") from None


def get_agent_limit():
    try:
        return AgentSettings.load().max_per_hour
    except (AgentNotConfigured, ValueError):
        return 30


# Prazo total da resposta: abaixo dos limites do cliente web (120 s), do celular (130 s)
# e do proxy (150 s), para o servidor nunca continuar pagando por uma resposta abandonada.
ANSWER_DEADLINE_SECONDS = 110
# Perguntas simultaneas neste processo. Cada uma usa conexoes do pool so durante as consultas.
MAX_CONCURRENT_QUESTIONS = 4
_busy_users: set[int] = set()
_slots = asyncio.Semaphore(MAX_CONCURRENT_QUESTIONS)


def get_agent_connector():
    """Fabrica de conexoes curtas: o loop com o modelo pode levar minutos e nao deve
    segurar uma conexao do pool o tempo todo."""
    return lambda: database.db_pool.acquire()


router = APIRouter(prefix="/agente", tags=["Assistente"])


async def _charts(connect, requests):
    """Series dos produtos que o modelo consultou, para o cliente desenhar o grafico.
    Falha aqui nunca derruba a resposta em texto."""
    charts = []
    for product_id, days in requests:
        try:
            async with connect() as conn:
                item = await products_repo.product(conn, product_id)
                rows = await observations(conn, days, product_id)
            if not item or not rows:
                continue
            series = await run_in_threadpool(analytical_history, rows)
            charts.append({
                "produto_id": product_id, "nome": rows[-1]["nome"], "loja": item["loja"], "link": item["link"],
                "dias": days,
                "serie": [{k: p[k] for k in ("coletado_em", "preco", "simulado")} for p in series],
                "leitura": price_insight(series),
            })
        except Exception:  # noqa: BLE001 - grafico e acessorio
            continue
    return charts


@router.get("/sugestoes")
async def sugestoes(usuario=Depends(usuario_autenticado)):
    return {"sugestoes": SUGESTOES}


@router.post("/perguntar")
async def perguntar(
    body: Pergunta,
    usuario=Depends(usuario_autenticado),
    connect=Depends(get_agent_connector),
    client=Depends(get_agent_client),
    limit: int = Depends(get_agent_limit),
):
    user_id = usuario["id"]
    # Uma pergunta por vez por usuario: o limite por hora e contado antes da chamada ao
    # modelo e registrado depois dela, entao pedidos paralelos o contornariam.
    if user_id in _busy_users:
        raise HTTPException(429, "Aguarde a resposta da pergunta anterior.")
    if _slots.locked():
        raise HTTPException(503, "Assistente ocupado no momento. Tente novamente em instantes.")
    _busy_users.add(user_id)
    try:
        async with _slots:
            return await _perguntar(body, user_id, connect, client, limit)
    finally:
        _busy_users.discard(user_id)


async def _perguntar(body, user_id, connect, client, limit):
    async with connect() as conn:
        if not await conn.fetchval("SELECT to_regclass('hunter_agent_questions') IS NOT NULL"):
            raise HTTPException(503, "Assistente exige a migracao 010.")
        recent = await conn.fetchval(
            "SELECT count(*) FROM hunter_agent_questions WHERE usuario_id=$1 AND created_at > now() - interval '1 hour'",
            user_id,
        )
    if recent >= limit:
        raise HTTPException(429, f"Limite de {limit} perguntas por hora atingido. Tente mais tarde.")
    started = time.monotonic()
    status, result = "erro", {"ferramentas": [], "uso": {}}
    try:
        async with asyncio.timeout(ANSWER_DEADLINE_SECONDS):
            result = await answer(
                body.pergunta, [t.model_dump() for t in body.historico], connect, user_id, client
            )
        status = "ok"
    except TimeoutError:
        raise HTTPException(504, "O assistente demorou demais para responder. Tente uma pergunta mais simples.") from None
    except LLMError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    finally:
        async with connect() as conn:
            await conn.execute(
                """INSERT INTO hunter_agent_questions(usuario_id,status,modelo,ferramentas,tamanho_pergunta,
                tokens_entrada,tokens_saida,duracao_ms) VALUES($1,$2,$3,$4,$5,$6,$7,$8)""",
                user_id, status, client.model, result["ferramentas"], len(body.pergunta),
                int(result["uso"].get("prompt_tokens", 0)), int(result["uso"].get("completion_tokens", 0)),
                int((time.monotonic() - started) * 1000),
            )
    return {
        "resposta": result["resposta"],
        "ferramentas": sorted(set(result["ferramentas"])),
        "graficos": await _charts(connect, result.get("graficos") or []),
        "modelo": client.model,
        "aviso": "Respostas geradas por IA a partir do histórico observado. Confirme preço, frete e estoque na loja.",
    }
