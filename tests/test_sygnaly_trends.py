"""Google Trends: zapytania z kotwicą, sprowadzenie do jednej skali, r/r i skok, sygnał obserwowany."""
import tempfile
import unittest
from datetime import date, timedelta

from portier import warehouse
from portier.sygnaly import miejsce, popyt, trends

TODAY = date(2027, 3, 1)


class FakeClient:
    """Kotwica ma ten sam przebieg we wszystkich zapytaniach, ale każde zapytanie ma inną skalę
    (jak w prawdziwym Trends: 100 = maksimum w zapytaniu)."""

    def __init__(self, growth=1.2):
        self.growth = growth
        self.calls = []

    def timeseries(self, terms, geo, timeframe):
        self.calls.append((terms, geo, timeframe))
        scale = 1.0 / len(self.calls)          # każde zapytanie w innej skali
        out = []
        if timeframe == trends.WEEKLY:
            days = [TODAY - timedelta(weeks=w) for w in range(260, 0, -1)]
        else:
            days = [TODAY - timedelta(days=i) for i in range(90, 0, -1)]
        for d in days:
            g = self.growth if (TODAY - d).days < 200 else 1.0
            for i, t in enumerate(terms):
                base = 50 if i == 0 else 10 + i
                out.append({"period_start": d, "term": t, "value": round(base * g * scale, 3), "partial": 0})
        return out


class Trends(unittest.TestCase):
    def setUp(self):
        self.town = miejsce.load("jastarnia")

    def test_every_request_has_anchor_and_max_five_terms(self):
        reqs = trends.requests_for(self.town)
        self.assertTrue(all(len(r[4]) <= 5 and len(set(r[4])) == len(r[4]) for r in reqs))
        anchors = {r[2]: r[4][0] for r in reqs}
        self.assertEqual(anchors, {"PL": "Jastarnia", "DE": "polnische Ostsee", "CZ": "Polsko moře"})
        self.assertEqual({r[2] for r in reqs}, {"PL", "DE", "CZ"})
        self.assertEqual(len(trends.requests_for(self.town, proba=True)), 2)

    def test_scaling_puts_requests_on_one_scale(self):
        c = FakeClient()
        (_, _, rows, _), = trends.collect(self.town, None, TODAY, client=c)
        s = trends.scaled(rows)
        p = sorted({p for _, p in s})[-1]
        a = s[("Jastarnia", p)]
        # fraza "noclegi Hel" (druga w zapytaniu nocleg-1, base 12) i "Hel" (druga w miejsce-1, base 12)
        self.assertAlmostEqual(s[("noclegi Hel", p)] / a, 12 / 50, places=3)
        self.assertAlmostEqual(s[("Hel", p)] / a, 12 / 50, places=3)

    def test_yoy_and_observed_signal(self):
        c = FakeClient(growth=1.2)
        (t, o, rows, key), = trends.collect(self.town, None, TODAY, client=c)
        y = trends.yoy(rows, ["Jastarnia noclegi"])
        self.assertAlmostEqual(y["ratio"], 1.2, places=3)
        with tempfile.TemporaryDirectory() as d:
            warehouse.upsert_origin(t, o, rows, key, d)
            con = warehouse.connect(d)
            sig = trends.engine_signals(con, self.town, [TODAY + timedelta(days=i) for i in range(100)], TODAY)
            self.assertEqual(min((x - TODAY).days for x in sig), 28)
            self.assertEqual(sig[TODAY + timedelta(days=40)][0][2], 0.05)   # 0.25 x 20%, limit 5%

    def test_no_data_no_signal(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(trends.engine_signals(warehouse.connect(d), self.town, [TODAY], TODAY), {})

    def test_observed_signal_has_zero_weight_in_engine(self):
        from portier.sygnaly import kalendarz
        c = FakeClient(growth=1.2)
        (t, o, rows, key), = trends.collect(self.town, None, TODAY, client=c)
        with tempfile.TemporaryDirectory() as d:
            warehouse.upsert_origin(t, o, rows, key, d)
            warehouse.write_origin("kalendarz", "openholidays", kalendarz.manual_rows(self.town, TODAY), d)
            dem, _ = popyt.demand(warehouse.connect(d), self.town, [TODAY + timedelta(days=40)], TODAY)
            s = [x for x in dem[(TODAY + timedelta(days=40)).isoformat()] if x[0] == "trends"][0]
            self.assertEqual((s[1], s[2]), ("Zainteresowanie r/r (obserwowany)", 0.0))


if __name__ == "__main__":
    unittest.main()
