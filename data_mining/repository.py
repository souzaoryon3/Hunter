"""Leitura parametrizada e limitada; sem DDL/DML ou dados legados sem data."""
import os

REAL_SOURCES = ('html_publico', 'http_publico', 'html_publico_jsonld', 'captura_publica',
                'api_oficial_mercadolivre', 'scrapling_browser_card', 'scrapling_public_card')
MAX_ROWS = 60000
# Historico simulado para demonstracao: so entra na analise com HUNTER_DEMO_HISTORY=1 (desligado por padrao).
DEMO_SOURCE = 'simulacao-apresentacao'


def demo_history_enabled():
    return os.environ.get('HUNTER_DEMO_HISTORY') == '1'


def analysis_sources():
    return list(REAL_SOURCES) + ([DEMO_SOURCE] if demo_history_enabled() else [])


async def observations(conn, days=90, product_id=None):
    retail=" AND p.channel='retail'" if await conn.fetchval("SELECT to_regclass('hunter_catalog_shops') IS NOT NULL") else ''
    rows = await conn.fetch('''SELECT o.id,o.produto_id,p.loja,o.nome,o.preco,o.disponivel,
        o.coletado_em,o.fonte_coleta FROM hunter_price_observations o
        JOIN hunter_catalog_products p ON p.id=o.produto_id
        WHERE o.fonte_coleta=ANY($1::text[])
          AND o.coletado_em >= now()-$2 * interval '1 day' AND o.coletado_em <= now()
          AND ($3::bigint IS NULL OR o.produto_id=$3)
        '''+retail+''' ORDER BY o.coletado_em,o.id LIMIT $4''',analysis_sources(),days,product_id,MAX_ROWS+1)
    if len(rows)>MAX_ROWS:
        raise ValueError('Há mais de 60.000 observações. Reduza o período ou selecione um produto.')
    return [dict(row) for row in rows]
