"""Offline regression tests for bounded market opportunity screening."""
import time
import unittest
from urllib.parse import parse_qs, urlsplit
from urllib.error import HTTPError

from engine.recipes import Recipe
from engine.opportunities import OpportunityScanner, WEEK, _weeks, _cost


NOW = 2_000_000_000


class Catalog:
    by_job = {9: [
        Recipe(1, 9, 60, 10, 2, True, ((20, 3),)),
        Recipe(2, 9, 86, 11, 1, True, ((20, 1),)),
        Recipe(3, 9, 50, 12, 1, True, ((21, 1),)),
        Recipe(4, 9, 50, 13, 1, False, ((20, 1),)),
        Recipe(5, 9, 50, 14, 1, True, ((20, 1),)),
    ]}
    untradeable = {14}


def aggregate(item):
    def quality(price, velocity, ask):
        return {"averageSalePrice": {"world": {"price": price}},
                "dailySaleVelocity": {"world": {"quantity": velocity}},
                "minListing": {"world": {"price": ask}},
                "medianListing": {"world": {"price": ask}}}
    pairs = {10: (50, 20), 11: (200, 80), 12: (80, 80), 13: (20, 20), 14: (500, 300), 20: (7, 5)}
    if item not in pairs:
        return {"itemId": item, "nq": {}, "hq": {}}
    price, vel = pairs[item]
    return {"itemId": item, "nq": quality(price, vel, price+1), "hq": quality(price*2, vel, price*2+1)}


class FakeMarket:
    def __init__(self):
        self.paths = []

    def __call__(self, path):
        self.paths.append(path)
        location = urlsplit(path)
        if path.startswith("aggregated/"):
            return {"results": [aggregate(int(i)) for i in location.path.split("/")[-1].split(",")]}
        item = int(location.path.split("/")[-1])
        end = int(parse_qs(location.query)["entriesUntil"][0])
        if item == 13:
            # One large sale does not qualify as five transactions.
            return {"entries": [{"timestamp": end-60, "quantity": 99, "pricePerUnit": 20}]}
        assert item == 10, path
        return {"entries": [
            {"timestamp": end-60-i, "quantity": 1 if i != 0 else 3,
             "pricePerUnit": 50 if not hq else 100, "hq": hq}
            for hq in (False, True) for i in range(6 if hq or end == NOW else 3)
        ]}


def finish(scanner):
    for _ in range(1000):
        status = scanner.poll()
        if status.done:
            return status
        time.sleep(.002)
    raise AssertionError("Worker did not finish")


class Tests(unittest.TestCase):
    def test_quality_two_weeks_and_output_amount_cost(self):
        fetch = FakeMarket()
        scanner = OpportunityScanner(fetch, now=lambda: NOW, pause=0)
        self.assertTrue(scanner.start("Moogle", 9, 85, Catalog()))
        result = finish(scanner)
        self.assertEqual(result.phase, "done")
        self.assertEqual(result.eligible, 3)  # too-high and untradeable excluded
        self.assertEqual(result.shortlisted, 2)  # missing material cost excluded
        self.assertEqual(result.checked, 2)
        self.assertGreater(result.failed, 0)
        self.assertEqual(len(result.rows), 1)  # NQ too sporadic, HQ survives
        row = result.rows[0]
        self.assertEqual((row.item, row.quality, row.quantity), (10, "HQ", 2))
        self.assertEqual((row.sales_week, row.previous_week, row.units_week), (6, 6, 8))
        self.assertEqual((row.cost, row.revenue, row.margin), (24., 200., 176.))
        self.assertTrue(all("/Moogle/" in p for p in fetch.paths))
        self.assertEqual(sum(p.startswith("history/") for p in fetch.paths), 4)

    def test_capped_history_is_observed_not_extrapolated(self):
        entries = [
            {"timestamp": NOW-i*60, "quantity": 999, "pricePerUnit": 11, "hq": False}
            for i in range(100)
        ]
        self.assertEqual(_weeks(entries, NOW-WEEK, NOW, "NQ"), (100, 99900, 11.))
        self.assertEqual(_weeks(entries, NOW-WEEK, NOW, "HQ"), (0, 0, None))
        def fetch(path):
            if path.startswith("aggregated/"):
                return {"results": [aggregate(int(i)) for i in path.split("/")[-1].split(",")]}
            end = int(parse_qs(urlsplit(path).query)["entriesUntil"][0])
            return {"entries": [dict(row, timestamp=end-i*60, pricePerUnit=50) for i, row in enumerate(entries)]}
        scanner = OpportunityScanner(fetch, now=lambda: NOW, pause=0, verify_limit=1)
        self.assertTrue(scanner.start("Moogle", 9, 85, Catalog(), quality="NQ"))
        result = finish(scanner)
        self.assertEqual(result.checked, 1)
        self.assertTrue(result.rows[0].partial)
        self.assertEqual(result.rows[0].sales_week, 100)
        self.assertEqual(result.rows[0].previous_week, 100)

    def test_unknown_cost_not_free(self):
        self.assertIsNone(_cost(Catalog.by_job[9][0], {}))

    def test_rate_limit_stops(self):
        paths = []
        def fetch(path):
            paths.append(path)
            raise HTTPError(path, 429, "rate", {}, None)
        scanner = OpportunityScanner(fetch, pause=0)
        self.assertTrue(scanner.start("Moogle", 9, 85, Catalog()))
        result = finish(scanner)
        self.assertTrue(result.done)
        self.assertEqual(result.message, "rate_limited")
        self.assertEqual(len(paths), 1)

    def test_gatherer_no_hq_and_no_material_cost(self):
        class GatherCatalog:
            by_job = {16: [Recipe(60, 16, 20, 10, 1, False, ())]}
            untradeable = set()
        scanner = OpportunityScanner(FakeMarket(), now=lambda: NOW, pause=0)
        self.assertTrue(scanner.start("Moogle", 16, 50, GatherCatalog(), min_sales=3))
        result = finish(scanner)
        self.assertEqual(len(result.rows), 1)
        self.assertEqual((result.rows[0].cost, result.rows[0].quality), (0., "NQ"))

    def test_cancellation(self):
        scanner = OpportunityScanner(FakeMarket(), now=lambda: NOW, pause=0.1)
        scanner.start("Moogle", 9, 85, Catalog())
        scanner.cancel()
        self.assertEqual(finish(scanner).phase, "cancelled")


if __name__ == "__main__":
    unittest.main()
