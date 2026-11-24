"""Importa relatorios de collect_peripherals/refresh_existing_prices no PostgreSQL.

Ofertas de produtos ja cadastrados viram nova observacao (historico de precos).
Produtos novos: ate --new-per-store por loja, distribuidos entre categorias.
Nunca apaga nem sobrescreve; observacao repetida e ignorada por save_observations.
"""
import argparse
import asyncio
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import asyncpg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config.settings import database_url  # noqa: E402
from scraping.catalog_store import save_observations  # noqa: E402


def product_identity(store, link):
    """Mesmo produto mesmo com slug/tracking diferente na URL."""
    parts = urlsplit(link)
    if store == 'KaBuM!':
        match = re.search(r'/produto/(\d+)', parts.path)
        if match:
            return 'kabum:' + match.group(1)
    if store == 'Amazon Brasil':
        match = re.search(r'/(?:dp|gp/product)/([A-Z0-9]{10})', parts.path)
        if match:
            return 'amazon:' + match.group(1)
    path = parts.path.rstrip('/').lower()
    if store == 'Fast Shop':
        path = re.sub(r'_prd-\d+(?=/p$)', '_prd', path)  # sufixo numerico opcional na URL
    return parts.netloc.lower() + path


def balanced(items, limit):
    """Round-robin por categoria, preservando a ordem do coletor em cada uma."""
    queues = defaultdict(list)
    for item in items:
        queues[item.get('categoria') or ''].append(item)
    chosen = []
    while len(chosen) < limit and any(queues.values()):
        for key in list(queues):
            if queues[key] and len(chosen) < limit:
                chosen.append(queues[key].pop(0))
    return chosen


def load(paths):
    offers = defaultdict(list)
    for path in paths:
        for result in json.loads(Path(path).read_text(encoding='utf-8')):
            for item in result.get('ofertas', []):
                item = dict(item)
                item['coletado_em'] = datetime.fromisoformat(str(item['coletado_em']))
                offers[result['loja']].append(item)
    return offers


async def run(args):
    conn = await asyncpg.connect(database_url())
    try:
        if await conn.fetchval('SELECT current_database()') != args.expect_database:
            raise SystemExit('Banco divergente; nada importado.')
        summary = {}
        for store, items in load(args.reports).items():
            known = {product_identity(store, r['link']): r['link'] for r in await conn.fetch(
                'SELECT link FROM hunter_catalog_products WHERE loja=$1', store)}
            existing, new, seen = [], [], set()
            for item in items:
                key = product_identity(store, item['link'])
                if key in seen:
                    continue
                seen.add(key)
                if key in known:
                    item['link'] = known[key]  # observacao no produto ja cadastrado
                    existing.append(item)
                else:
                    new.append(item)
            chosen = balanced(new, args.new_per_store)
            inserted = 0 if args.dry_run else await save_observations(conn, store, existing + chosen)
            summary[store] = dict(ofertas_no_relatorio=len(items), existentes_reencontrados=len(existing),
                                  novos_disponiveis=len(new), novos_importados=len(chosen),
                                  observacoes_inseridas=inserted, simulacao=args.dry_run)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    finally:
        await conn.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports', nargs='+')
    parser.add_argument('--expect-database', required=True)
    parser.add_argument('--new-per-store', type=int, default=100)
    parser.add_argument('--dry-run', action='store_true')
    asyncio.run(run(parser.parse_args()))
