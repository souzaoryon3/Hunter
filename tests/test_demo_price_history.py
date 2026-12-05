"""Historico de demonstracao: ancorado nos precos reais, em degraus e com Black Friday coerente."""
import random
import unittest
from datetime import date
from decimal import Decimal

from scripts import demo_price_history as demo

REAL = [(date(2026, 11, 12), Decimal("199.90"), Decimal("235.18")),
        (date(2026, 11, 24), Decimal("189.90"), None),
        (date(2026, 12, 5), Decimal("209.90"), Decimal("246.94"))]


def run(scenario, seed=1, real=REAL):
    original = demo.SCENARIOS
    demo.SCENARIOS = ((scenario, 1.0),)
    try:
        return demo.simulate_product(real, random.Random(seed))
    finally:
        demo.SCENARIOS = original


def by_day(points):
    return {d: p for d, p, _ in points}


class DemoHistoryTests(unittest.TestCase):
    def test_never_overwrites_real_days_and_covers_period(self):
        _, points = run("sem_desconto")
        days = [d for d, _, _ in points]
        self.assertFalse(set(days) & {d for d, _, _ in REAL})
        self.assertEqual(days[0], demo.START)
        self.assertEqual(days[-1], demo.END)
        self.assertEqual(len(days), len(set(days)))

    def test_prices_are_psychological_and_card_follows_real_ratio(self):
        for scenario, _ in demo.SCENARIOS:
            _, points = run(scenario)
            self.assertTrue(all(str(p).endswith(".90") for _, p, _ in points), scenario)
            ratio = float(REAL[-1][2] / REAL[-1][1])
            for _, price, card in points:
                self.assertAlmostEqual(float(card) / float(price), ratio, delta=0.01)

    def test_step_curve_without_daily_noise(self):
        _, points = run("sem_desconto")
        prices = [p for _, p, _ in points]
        changes = sum(a != b for a, b in zip(prices, prices[1:]))
        self.assertLessEqual(changes, 4)
        # Sem desconto: a curva passa pelas ancoras e nao cai na Black Friday.
        prices_by_day = by_day(points)
        self.assertEqual(prices_by_day[date(2026, 11, 23)], Decimal("189.90"))
        self.assertEqual(prices_by_day[demo.BLACK_FRIDAY], Decimal("189.90"))

    def test_real_discount_during_black_week_then_back_to_anchor(self):
        _, points = run("desconto_real", seed=3)
        prices = by_day(points)
        self.assertLess(prices[demo.BLACK_FRIDAY], Decimal("189.90"))
        self.assertGreaterEqual(1 - float(prices[demo.BLACK_FRIDAY]) / 189.90, 0.05)
        # Depois da Black Week: volta ao preco cheio (ancora) ou fica no residuo de "estende a Black".
        after = prices[demo.END]
        self.assertTrue(after in (Decimal("189.90"), Decimal("209.90")) or after >= prices[demo.BLACK_FRIDAY])

    def test_price_makeup_returns_to_october_level(self):
        _, points = run("maquiagem", seed=5)
        prices = by_day(points)
        october = prices[date(2026, 10, 25)]
        self.assertLess(october, Decimal("199.90"))  # outubro mais barato que a 1a coleta real
        promo = prices[demo.CYBER_MONDAY]
        self.assertLess(abs(float(promo) / float(october) - 1), 0.03)
        self.assertLess(promo, Decimal("189.90"))

    def test_big_drop_is_not_attributed_to_black_friday(self):
        real = [(date(2026, 11, 12), Decimal("299.90"), None), (date(2026, 12, 5), Decimal("149.90"), None)]
        _, points = run("sem_desconto", real=real)
        prices = by_day(points)
        self.assertEqual(prices[demo.BLACK_FRIDAY], Decimal("299.90"))
        self.assertEqual(prices[demo.END], Decimal("149.90"))

    def test_deterministic_with_seed(self):
        self.assertEqual(run("desconto_real", seed=9), run("desconto_real", seed=9))

    def test_charm_rounding(self):
        self.assertEqual(demo.charm(437.2, Decimal("0.90")), Decimal("437.90"))
        self.assertEqual(demo.charm(1234.0, Decimal("0.99")), Decimal("1229.90"))
        self.assertEqual(demo.cents_of(Decimal("59.99")), Decimal("0.99"))
        self.assertEqual(demo.cents_of(Decimal("61.37")), Decimal("0.90"))


if __name__ == "__main__":
    unittest.main()
