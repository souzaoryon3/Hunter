"""Coleta o preco atual de produtos ja cadastrados pela pagina publica de cada produto.

Entrada: JSON [{"loja": ..., "link": ...}] exportado do banco. Saida: relatorio no formato
de collect_peripherals, importavel por import_peripherals_report.py. Nao grava no banco.
Para a loja ao primeiro bloqueio (403/429/desafio), sem insistir.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
from functools import partial
import json
from pathlib import Path
import re
import sys
import tempfile

from scrapling import Selector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scraping import transport  # noqa: E402
from scraping.catalog_store import normalize, product_image, product_jsonld  # noqa: E402
from scraping.peripherals import BROWSER_STORES  # noqa: E402
from scraping.public_sources import STORES, fetch_public_html, store_url  # noqa: E402
from scraping.tech_stores import STORE_URLS as TECH_STORES, public_url  # noqa: E402
from import_peripherals_report import product_identity  # noqa: E402

BLOCKING = ('pagina_http_401', 'pagina_http_403', 'pagina_http_423', 'pagina_http_429',
            'desafio_de_acesso', 'loja_indisponivel', 'redirecionamento_autenticacao')


def amazon_product(page, final, link):
    """Pagina /dp/ da Amazon: titulo e um unico preco do bloco principal; ambiguidade descarta."""
    title = ' '.join((page.css('#productTitle::text').get() or '').split())
    availability = ' '.join(t.strip() for t in page.css('#availability *::text').getall()).lower()
    # Preco a pagar do bloco principal; .a-text-price e o preco riscado ("De:").
    amounts = {a.strip() for a in page.css(
        '#corePriceDisplay_desktop_feature_div .a-price:not(.a-text-price) .a-offscreen::text').getall() if a.strip()}
    if not amounts:
        # Preco a pagar renderizado em partes (inteiro + centavos), sem texto offscreen.
        for block in page.css('#corePriceDisplay_desktop_feature_div .priceToPay'):
            whole = ''.join(block.css('.a-price-whole::text').getall()).strip().strip(',.')
            fraction = (block.css('.a-price-fraction::text').get() or '').strip()
            if re.fullmatch(r'[0-9.]+', whole) and re.fullmatch(r'[0-9]{2}', fraction):
                amounts.add('R$' + whole + ',' + fraction)
    if not title or 'indispon' in availability or len(amounts) != 1:
        return []
    match = re.fullmatch(r'R\$\s*([0-9.]+(?:,[0-9]{2})?)', amounts.pop())
    if not match:
        return []
    return [dict(nome=title, preco=match[1].replace('.', '').replace(',', '.'), link=link,
                 imagem_url=product_image(page.css('#landingImage::attr(src)').get(), final),
                 pagamento='Preco anunciado; confirme vendedor, frete e condicoes',
                 coletado_em=datetime.now(timezone.utc), disponivel=True,
                 fonte_coleta='html_publico', fonte_url=final)]


def candidates(store, html, final, link):
    """Extratores do projeto em ordem de confiabilidade para pagina de produto unico."""
    page = Selector(html, url=final)
    if store in TECH_STORES:
        yield lambda: product_jsonld(page, final, partial(public_url, store), single=True)
    yield lambda: STORES[store][1](html, final)
    if store == 'Amazon Brasil':
        yield lambda: amazon_product(page, final, link)


# Marcacao inesperada numa pagina nao pode descartar as ofertas ja atualizadas da loja.
PARSE_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError)


def page_offers(store, html, final, link):
    """Ofertas da pagina que correspondem ao produto pedido."""
    target = product_identity(store, link)
    found = []
    for extract in candidates(store, html, final, link):
        try:
            for item in extract():
                try:
                    item = normalize(item)
                except PARSE_ERRORS:
                    continue
                if product_identity(store, item['link']) == target:
                    found.append(item)
        except PARSE_ERRORS:
            continue
        if found:
            break
    return found


def refresh_store(store, links, delay, progress):
    use_browser = store in BROWSER_STORES
    session = transport.BrowserSession(
        lambda value: store_url(store, value),
        start_url='https://www.amazon.com.br/' if store == 'Amazon Brasil' else None) if use_browser else None
    offers, statuses, stopped = [], defaultdict(int), None
    try:
        for link in links:
            html, final, status, _meta = fetch_public_html(store, link, delay, browser=use_browser, session=session)
            if status == 'ok':
                try:
                    found = page_offers(store, html, final, link)
                except Exception as exc:  # pagina malformada (ex.: XMLSyntaxError do lxml)
                    status, found = 'erro_parser_' + type(exc).__name__, None
                if found is not None:
                    if not found and 'schema.org/OutOfStock' in html:
                        status = 'indisponivel_na_loja'
                    elif len({str(i['preco']) for i in found}) == 1:
                        offers.append(dict(found[0], link=link, fonte_url=final))
                    else:
                        status = 'produto_nao_reconhecido' if not found else 'preco_ambiguo'
            statuses[status] += 1
            progress(dict(loja=store, link=link, status=status))
            if status in BLOCKING:
                stopped = status
                break
    finally:
        if session is not None:
            session.close()
    return dict(loja=store, meta=len(links), produtos=len(offers), transporte='browser' if use_browser else 'http',
                status=stopped or 'concluido', estados=dict(statuses), ofertas=offers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('produtos')
    parser.add_argument('--store', action='append', choices=tuple(STORES))
    parser.add_argument('--delay', type=int, choices=range(2, 31), default=3)
    args = parser.parse_args()
    groups = defaultdict(list)
    for row in json.loads(Path(args.produtos).read_text(encoding='utf-8-sig')):
        if not args.store or row['loja'] in args.store:
            groups[row['loja']].append(row['link'])
    folder = Path(tempfile.gettempdir()) / 'HunterRuntime'
    folder.mkdir(exist_ok=True)
    label = '-'.join(''.join(c for c in s if c.isalnum()) for s in (args.store or ['todas']))
    path = folder / ('refresh-' + label + '-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    results = []
    for store, links in groups.items():
        print('Atualizando: ' + store + f' ({len(links)} produtos)', flush=True)
        try:
            result = refresh_store(store, links, args.delay,
                                   lambda row: print(json.dumps(row, ensure_ascii=True), flush=True))
        except Exception as exc:
            result = dict(loja=store, produtos=0, status='erro_' + type(exc).__name__, ofertas=[])
        results.append(result)
        path.write_text(json.dumps(results, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
        print(json.dumps({k: v for k, v in result.items() if k != 'ofertas'}, ensure_ascii=True), flush=True)
    print('Relatorio local: ' + str(path), flush=True)


if __name__ == '__main__':
    main()
