"""Historico de precos SIMULADO para demonstracao, ancorado nos precos reais coletados.

Todas as linhas usam fonte_coleta = 'simulacao-apresentacao' e so aparecem no catalogo e nas
analises com HUNTER_DEMO_HISTORY=1. Remocao (como dono do banco, nao pelo papel da API):
  DELETE FROM hunter_price_observations WHERE fonte_coleta = 'simulacao-apresentacao';

Modelo, calibrado com o proprio historico real e com o comportamento observado no varejo
brasileiro na Black Friday 2026 (27/11):
- Preco em degraus: fica parado por dias e muda pouco e de uma vez (nas coletas reais o preco
  mudou em ~20% das comparacoes, mediana de ~6% por mudanca), nunca oscila todo dia.
- Precos psicologicos: terminam como o preco real do produto (,90 / ,99).
- Ancoras: cada observacao real e mantida e a curva passa exatamente por ela; a mudanca entre
  duas ancoras acontece num dia sorteado do intervalo.
- Black Friday: Black Week (23/11), sexta 27/11 e Cyber Monday (30/11). Cenarios:
  desconto_real (desconto de 5% a 30%, mediana ~10%), maquiagem (preco sobe no inicio de
  novembro e a "promocao" volta ao preco de outubro, o padrao alertado pelos Procons),
  sem_desconto (preco nao muda, como ocorreu com muitos eletronicos) e relampago
  (oferta de um dia com 25% a 40%).
Pix: o campo preco e o preco a vista; preco_cartao segue a razao cartao/Pix real do produto.

Uso (dentro do container api): python scripts/demo_price_history.py [--dry-run] [--seed N]
"""
import argparse
import asyncio
import random
import sys
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_mining.repository import DEMO_SOURCE  # noqa: E402

BRT = timezone(timedelta(hours=-3))
START = date(2026, 10, 24)
END = date(2026, 12, 4)
BLACK_FRIDAY = date(2026, 11, 27)
BLACK_WEEK = BLACK_FRIDAY - timedelta(days=4)      # segunda 23/11
CYBER_MONDAY = BLACK_FRIDAY + timedelta(days=3)    # 30/11
BIG_DROP = 0.35
SCENARIOS = (("desconto_real", 0.40), ("maquiagem", 0.20), ("sem_desconto", 0.32), ("relampago", 0.08))


def pick(rng, options):
    x, acc = rng.random(), 0.0
    for name, weight in options:
        acc += weight
        if x < acc:
            return name
    return options[-1][0]


def charm(value, cents):
    """Preco psicologico: mesmo final de centavos do produto (,90/,99); acima de R$ 1.000 em X9,90."""
    value = max(1.0, value)
    if value >= 1000:
        return Decimal(int(value // 10) * 10 - 1) + Decimal("0.90")
    return Decimal(int(value)) + cents


def cents_of(price):
    tail = Decimal(price).quantize(Decimal("0.01")) % 1
    return tail if tail in (Decimal("0.90"), Decimal("0.99")) else Decimal("0.90")


def discount(rng):
    tier = rng.random()
    if tier < 0.70:
        return rng.uniform(0.05, 0.12)
    if tier < 0.95:
        return rng.uniform(0.12, 0.22)
    return rng.uniform(0.22, 0.30)


def regular_prices(days, anchors, rng, scenario):
    """Preco 'cheio' por dia: constante, passa por todas as ancoras, muda em degraus."""
    first_day, first_price = anchors[0]
    level = {}
    # Antes da primeira coleta real.
    pre = first_price
    raise_day = None
    if scenario == "maquiagem":
        # Outubro mais barato; a alta acontece no inicio de novembro, antes da primeira ancora.
        latest = min(first_day - timedelta(days=1), date(2026, 11, 12))
        earliest = date(2026, 11, 1)
        if latest >= earliest:
            raise_day = earliest + timedelta(days=rng.randint(0, (latest - earliest).days))
            pre = first_price / (1 + rng.uniform(0.08, 0.20))
    elif rng.random() < 0.35:
        pre = first_price * (1 + rng.choice((-1, 1)) * rng.uniform(0.03, 0.08))
    pre_change = raise_day or (START + timedelta(days=rng.randint(5, max(5, (first_day - START).days - 1))))
    for day in days:
        if day < first_day:
            level[day] = pre if day < pre_change else first_price
    # Entre ancoras: um degrau num dia sorteado (apos a Black Friday quando o preco sobe).
    for (a_day, a_price), (b_day, b_price) in zip(anchors, anchors[1:]):
        gap = [d for d in days if a_day < d < b_day]
        if not gap:
            continue
        if b_price < a_price * (1 - BIG_DROP):
            # Queda grande so vista na coleta seguinte: nao sabemos quando ocorreu, entao nao
            # atribuimos a Black Friday; o degrau fica na vespera da coleta que a revelou.
            options = [gap[-1]]
        elif b_price > a_price and any(d > CYBER_MONDAY for d in gap):
            options = [d for d in gap if d > CYBER_MONDAY]
        elif b_price < a_price and any(BLACK_WEEK <= d <= BLACK_FRIDAY for d in gap):
            options = [d for d in gap if BLACK_WEEK <= d <= BLACK_FRIDAY]
        else:
            options = gap
        step = rng.choice(options)
        for d in gap:
            level[d] = a_price if d < step else b_price
    last_day, last_price = anchors[-1]
    for day in days:
        if day > last_day:
            level[day] = last_price
    return level, pre


def promo_factor(day, scenario, rng_state):
    """Multiplicador sobre o preco cheio durante a Black Friday (1 fora dela)."""
    if scenario == "desconto_real":
        start, end, off, tail_end, tail_off = rng_state
        if start <= day <= end:
            deeper = 0.02 if day in (BLACK_FRIDAY, CYBER_MONDAY) else 0.0
            return 1 - off - deeper
        if end < day <= tail_end:
            return 1 - tail_off
        return 1.0
    if scenario == "relampago":
        flash_day, off = rng_state
        return 1 - off if day == flash_day else 1.0
    return 1.0


def simulate_product(real, rng):
    """real: lista de (date, preco, preco_cartao) ordenada. Devolve (cenario, [(date, preco, cartao)])."""
    anchors = [(d, float(p)) for d, p, _ in real]
    real_days = {d for d, _, _ in real}
    days = [START + timedelta(days=i) for i in range((END - START).days + 1)]
    sim_days = [d for d in days if d not in real_days]
    scenario = pick(rng, SCENARIOS)
    level, pre = regular_prices(days, anchors, rng, scenario)
    cents = cents_of(real[-1][1])
    card = next((float(c) / float(p) for _, p, c in reversed(real) if c and p), None)
    if scenario == "desconto_real":
        start = rng.choice((BLACK_WEEK, BLACK_FRIDAY - timedelta(days=1), BLACK_FRIDAY))
        end = rng.choice((CYBER_MONDAY, CYBER_MONDAY, CYBER_MONDAY + timedelta(days=1)))
        off = discount(rng)
        extend = rng.random() < 0.3
        state = (start, end, off, end + timedelta(days=rng.randint(2, 4)) if extend else end, off * 0.5)
    elif scenario == "maquiagem":
        # "Desconto" que so devolve o preco de outubro (variacao de poucos reais, fixa no periodo).
        state = (rng.choice((BLACK_WEEK, BLACK_FRIDAY)), CYBER_MONDAY, pre * rng.uniform(0.99, 1.01))
    elif scenario == "relampago":
        state = (rng.choice((BLACK_FRIDAY, BLACK_FRIDAY, CYBER_MONDAY)), rng.uniform(0.25, 0.40))
    else:
        state = None
    points = []
    for day in sim_days:
        regular = level[day]
        if scenario == "maquiagem" and state[0] <= day <= state[1]:
            value = min(regular, state[2])
        else:
            value = regular * (promo_factor(day, scenario, state) if state is not None else 1.0)
        price = charm(value, cents)
        card_price = charm(float(price) * card, cents) if card else None
        points.append((day, price, card_price))
    return scenario, points


def stamp(day, rng):
    return datetime.combine(day, time(rng.randint(8, 21), rng.randint(0, 59), rng.randint(0, 59)), BRT)


async def main(args):
    import asyncpg
    from config.settings import database_url

    conn = await asyncpg.connect(database_url())
    try:
        only = [args.produto] if args.produto else None
        existing = await conn.fetchval("""SELECT count(*) FROM hunter_price_observations
            WHERE fonte_coleta=$1 AND ($2::int[] IS NULL OR produto_id = ANY($2))""", DEMO_SOURCE, only)
        if existing:
            sys.exit(f"Ja existem {existing} observacoes simuladas; remova-as antes (ver docstring). Nada feito.")
        rows = await conn.fetch("""
            SELECT o.produto_id, o.preco, o.preco_cartao, o.coletado_em, o.nome, o.imagem_url, o.pagamento,
                   o.frete_gratis, o.frete_observacao, p.link
              FROM hunter_price_observations o JOIN hunter_catalog_products p ON p.id = o.produto_id
             WHERE o.preco IS NOT NULL AND o.preco > 0 AND ($1::int[] IS NULL OR o.produto_id = ANY($1))
             ORDER BY o.produto_id, o.coletado_em, o.id""", only)
        products = {}
        for r in rows:
            products.setdefault(r["produto_id"], []).append(r)
        rng = random.Random(args.seed)
        batch, summary = [], {}
        for pid in sorted(products):
            obs = products[pid]
            per_day = {}
            for r in obs:  # uma ancora por dia (a ultima coleta do dia)
                per_day[r["coletado_em"].astimezone(BRT).date()] = r
            real = [(d, r["preco"], r["preco_cartao"]) for d, r in sorted(per_day.items())]
            scenario, points = simulate_product(real, rng)
            summary[scenario] = summary.get(scenario, 0) + 1
            meta = obs[-1]
            for day, price, card in points:
                batch.append((pid, meta["nome"], meta["imagem_url"], price, card, meta["pagamento"],
                              meta["frete_gratis"], meta["frete_observacao"], True, stamp(day, rng),
                              DEMO_SOURCE, meta["link"]))
        print(f"produtos: {len(products)}, observacoes simuladas: {len(batch)}, cenarios: {summary}")
        if args.dry_run:
            return
        async with conn.transaction():
            await conn.executemany("""
                INSERT INTO hunter_price_observations (produto_id, nome, imagem_url, preco, preco_cartao, pagamento,
                    frete_gratis, frete_observacao, disponivel, coletado_em, fonte_coleta, fonte_url)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
                ON CONFLICT (produto_id, coletado_em, fonte_coleta) DO NOTHING""", batch)
        print("inserido:", len(batch))
    finally:
        await conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--seed", type=int, default=20261127)
    parser.add_argument("--produto", type=int, help="gera so para este produto (sem simuladas dele)")
    asyncio.run(main(parser.parse_args()))
