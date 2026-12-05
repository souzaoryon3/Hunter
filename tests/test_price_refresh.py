"""Importacao de relatorios e atualizacao de precos existentes, sem rede nem banco."""
import sys
import unittest
from pathlib import Path

from scrapling import Selector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from import_peripherals_report import balanced, product_identity  # noqa: E402
from refresh_existing_prices import amazon_product  # noqa: E402
from scraping.peripherals import CATEGORIES, KABUM_VARIANTS, extra_urls, matches_category  # noqa: E402
from scraping.public_sources import listing_url  # noqa: E402

AMAZON = '''<html><body><span id="productTitle"> Mouse Gamer Fixture </span>
<div id="availability"><span>Em estoque</span></div>
<div id="corePriceDisplay_desktop_feature_div">
 <span class="a-price priceToPay"><span class="a-offscreen"> </span>
  <span class="a-price-whole">1.249<span class="a-price-decimal">,</span></span><span class="a-price-fraction">90</span></span>
 <span class="a-price a-text-price"><span class="a-offscreen">R$1.499,00</span></span>
</div></body></html>'''


class IdentityTests(unittest.TestCase):
    def test_same_product_with_different_url_forms(self):
        self.assertEqual(product_identity('KaBuM!', 'https://www.kabum.com.br/produto/123/slug-a'),
                         product_identity('KaBuM!', 'https://www.kabum.com.br/produto/123/slug-b'))
        self.assertEqual(product_identity('Amazon Brasil', 'https://www.amazon.com.br/dp/B07Z13MYY7'),
                         product_identity('Amazon Brasil', 'https://www.amazon.com.br/nome/dp/B07Z13MYY7'))
        self.assertEqual(product_identity('Fast Shop', 'https://site.fastshop.com.br/mouse-x_prd-95883/p'),
                         product_identity('Fast Shop', 'https://site.fastshop.com.br/mouse-x_prd/p'))
        self.assertNotEqual(product_identity('Pichau', 'https://www.pichau.com.br/a'),
                            product_identity('Pichau', 'https://www.pichau.com.br/b'))

    def test_balanced_round_robin_by_category(self):
        items = [dict(categoria='mouse', n=i) for i in range(5)] + [dict(categoria='teclado', n=i) for i in range(2)]
        chosen = balanced(items, 4)
        self.assertEqual([c['categoria'] for c in chosen], ['mouse', 'teclado', 'mouse', 'teclado'])
        self.assertEqual(len(balanced(items, 100)), 7)


class AmazonProductPageTests(unittest.TestCase):
    def parse(self, html):
        url = 'https://www.amazon.com.br/dp/B07Z13MYY7'
        return amazon_product(Selector(html, url=url), url, url)

    def test_price_to_pay_ignores_strikethrough(self):
        [item] = self.parse(AMAZON)
        self.assertEqual((item['preco'], item['nome'], item['fonte_coleta']), ('1249.90', 'Mouse Gamer Fixture', 'html_publico'))

    def test_unavailable_or_ambiguous_is_skipped(self):
        self.assertEqual(self.parse(AMAZON.replace('Em estoque', 'Indisponível')), [])
        ambiguous = AMAZON.replace('<span class="a-offscreen"> </span>', '<span class="a-offscreen">R$10,00</span>', 1)
        ambiguous = ambiguous.replace('</div></body>', '<span class="a-price"><span class="a-offscreen">R$11,00</span></span></div></body>')
        self.assertEqual(self.parse(ambiguous), [])


class KabumVariantTests(unittest.TestCase):
    def test_variants_are_valid_listings_and_match_category(self):
        self.assertEqual(set(KABUM_VARIANTS), set(CATEGORIES))
        self.assertEqual(extra_urls('Pichau', 'mouse'), [])
        for category in CATEGORIES:
            for url in extra_urls('KaBuM!', category):
                self.assertEqual(listing_url('KaBuM!', url), url)
                term = url.rsplit('/', 1)[1].replace('-', ' ')
                self.assertTrue(matches_category(term, category), url)


if __name__ == '__main__':
    unittest.main()
