# SPDX-License-Identifier: GPL-3.0-only
import unittest
from types import SimpleNamespace
from engine.recipes import Recipe
from engine.craft_plan import build_plan


class CraftPlanTests(unittest.TestCase):
    def setUp(self):
        self.recipe = Recipe(1, 9, 60, 100, 3, True, ((50, 2), (60, 4), (50, 1)))
        self.catalog = SimpleNamespace(untradeable=set())
        self.prices = {(50, "NQ"): 10, (60, "NQ"): 20, (100, "NQ"): 100, (100, "HQ"): 200}

    def test_rounding_aggregation_and_fees(self):
        p = build_plan(self.recipe, self.catalog, self.prices, 4, result_quality="HQ")
        self.assertEqual((p.crafts, p.produced, p.surplus), (2, 6, 2))
        self.assertEqual([(x.item, x.required) for x in p.lines], [(50, 6), (60, 8)])
        self.assertAlmostEqual(p.cash_cost, 231)
        self.assertAlmostEqual(p.buy_fee, 11)
        self.assertAlmostEqual(p.sell_fee, 60)
        self.assertAlmostEqual(p.gross_revenue, 1200)
        self.assertAlmostEqual(p.net_revenue, 1140)
        self.assertAlmostEqual(p.cash_margin, 909)
        self.assertAlmostEqual(p.economic_margin, 909)
        self.assertAlmostEqual(p.buy_finished_cost, 840)

    def test_stock_offsets_only_cash_outlay(self):
        p = build_plan(self.recipe, self.catalog, self.prices, 3, owned={50: 100, 60: 1}, buyer_fee=0, seller_fee=0)
        self.assertEqual([(x.owned, x.to_buy, x.status) for x in p.lines], [(3, 0, "owned"), (1, 3, "priced")])
        self.assertEqual((p.cash_cost, p.material_value, p.cash_margin, p.economic_margin), (60, 110, 240, 190))

    def test_untradeable_and_unpriced_not_zero(self):
        self.catalog.untradeable.add(50)
        p = build_plan(self.recipe, self.catalog, {(100, "NQ"): 100}, 1)
        self.assertEqual([x.status for x in p.lines], ["untradeable", "unpriced"])
        self.assertIsNone(p.cash_cost)
        self.assertIsNone(p.cash_margin)
        self.assertIsNone(p.economic_margin)
        self.assertIsNone(p.buy_fee)
        self.assertEqual(p.known_cash_cost, 0)

    def test_owned_untradeable_and_known_partial_cost(self):
        self.catalog.untradeable.add(50)
        p = build_plan(self.recipe, self.catalog, self.prices, 1, owned={50: 3}, buyer_fee=0, seller_fee=0)
        self.assertEqual(p.cash_cost, 80)
        self.assertEqual(p.cash_margin, 220)
        self.assertIsNone(p.material_value)
        self.assertFalse(p.lines[0].tradeable)
        p = build_plan(self.recipe, self.catalog, self.prices, 1, buyer_fee=0)
        self.assertIsNone(p.cash_cost)
        self.assertEqual(p.known_cash_cost, 80)

    def test_untradeable_result_or_no_hq_quote(self):
        self.catalog.untradeable.add(100)
        p = build_plan(self.recipe, self.catalog, self.prices, 1)
        self.assertEqual(p.result_status, "untradeable")
        self.assertIsNone(p.gross_revenue)
        self.assertIsNone(p.buy_finished_cost)
        self.catalog.untradeable.clear()
        p = build_plan(self.recipe, self.catalog, {(100, "NQ"): 100}, 1, result_quality="HQ")
        self.assertEqual(p.result_status, "unpriced")
        self.assertIsNone(p.gross_revenue)

    def test_bad_values_and_quality(self):
        for qty in (0, -1, 2.4, True):
            with self.assertRaises(ValueError):
                build_plan(self.recipe, self.catalog, self.prices, qty)
        with self.assertRaises(ValueError):
            build_plan(self.recipe, self.catalog, self.prices, 1, owned={50: -1})
        with self.assertRaises(ValueError):
            build_plan(self.recipe, self.catalog, self.prices, 1, seller_fee=1.1)
        with self.assertRaises(ValueError):
            build_plan(Recipe(1, 9, 60, 100, 1, False, ()), self.catalog, self.prices, 1, result_quality="HQ")
        for bad in (0, float("nan"), float("inf"), -1):
            p = build_plan(self.recipe, self.catalog, {(50, "NQ"): bad}, 1)
            self.assertEqual(p.lines[0].status, "unpriced")


if __name__ == "__main__":
    unittest.main()
