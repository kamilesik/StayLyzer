"""Testy wspólnej części sygnałów popytu: plik miejscowości i dopisywanie do magazynu."""
import tempfile
import unittest
from datetime import date, datetime

from portier import warehouse
from portier.sygnaly import miejsce


class Town(unittest.TestCase):
    def test_jastarnia_loads_and_guest_shares_sum_to_one(self):
        t = miejsce.load("jastarnia")
        self.assertEqual(t["id"], "jastarnia")
        self.assertAlmostEqual(sum(t["guests"].values()), 1.0)
        self.assertEqual(t["guests"]["PL"], 1.0)
        self.assertIn("jastarnia", miejsce.available())

    def test_trends_groups_fit_requests(self):
        t = miejsce.load("jastarnia")
        terms = [x for g in t["trends"]["groups"].values() for x in g["terms"]]
        self.assertEqual(len(terms) + 1, 34)            # 33 frazy + kotwica
        self.assertEqual(len(terms), len(set(terms)))


class Upsert(unittest.TestCase):
    def test_upsert_replaces_same_key_and_keeps_rest(self):
        with tempfile.TemporaryDirectory() as d:
            row = dict(client_id="", origin="t", observed_at=datetime(2026, 12, 1), forecast_date=date(2026, 12, 2),
                       lead_days=1, temp_max_c=5.0)
            warehouse.upsert_origin("weather", "t", [row], ("observed_at", "forecast_date"), d)
            row2 = dict(row, temp_max_c=7.0)
            row3 = dict(row, forecast_date=date(2026, 12, 3), lead_days=2)
            n = warehouse.upsert_origin("weather", "t", [row2, row3], ("observed_at", "forecast_date"), d)
            self.assertEqual(n, 2)
            got = sorted(warehouse.read_origin("weather", "t", d), key=lambda r: r["forecast_date"])
            self.assertEqual([r["temp_max_c"] for r in got], [7.0, 5.0])


if __name__ == "__main__":
    unittest.main()


class RetryAfter(unittest.TestCase):
    def test_gus_header_with_unit(self):
        from portier.sygnaly import siec
        self.assertEqual(siec.retry_after("21996 sek", 5), 21996.0)
        self.assertEqual(siec.retry_after("30", 5), 30.0)
        self.assertEqual(siec.retry_after(None, 5), 5)
        self.assertEqual(siec.retry_after("Wed, 21 Oct 2026 07:28:00 GMT", 5), 5)
