"""Pogoda: zapis prognozy z wyprzedzeniem, archiwum przyrostowe, sygnał dla najbliższych nocy."""
import tempfile
import unittest
from datetime import date, timedelta

from portier import warehouse
from portier.sygnaly import miejsce, pogoda

TODAY = date(2027, 6, 1)


def daily(start, n, tmax, precip=0.0, sun_h=10):
    days = [(start + timedelta(days=i)).isoformat() for i in range(n)]
    return {"daily": {"time": days, "temperature_2m_max": [tmax] * n, "temperature_2m_min": [12.0] * n,
                      "precipitation_sum": [precip] * n, "sunshine_duration": [sun_h * 3600] * n,
                      "wind_speed_10m_max": [20.0] * n, "weather_code": [1] * n}}


class Weather(unittest.TestCase):
    def setUp(self):
        self.town = miejsce.load("jastarnia")
        self.calls = []

    def get(self, url, params):
        self.calls.append((url, params))
        if url == pogoda.FORECAST:
            return daily(TODAY, 16, 25.0)
        a, b = date.fromisoformat(params["start_date"]), date.fromisoformat(params["end_date"])
        return daily(a, (b - a).days + 1, 18.0)

    def test_forecast_rows_have_lead_and_hours_of_sun(self):
        rows = pogoda.forecast(self.town, TODAY, self.get)
        self.assertEqual(len(rows), 16)
        self.assertEqual((rows[3]["lead_days"], rows[3]["sunshine_h"]), (3, 10.0))

    def test_history_first_full_then_incremental(self):
        with tempfile.TemporaryDirectory() as d:
            for t, rows, key in [(x[0], x[2], x[3]) for x in pogoda.collect(self.town, d, TODAY, get=self.get)]:
                warehouse.upsert_origin(t, "open_meteo_archiwum" if t == "pogoda_hist" else "open_meteo", rows, key, d)
            self.assertEqual(self.calls[1][1]["start_date"], "2021-01-01")
            self.calls.clear()
            pogoda.collect(self.town, d, TODAY, get=self.get)
            self.assertEqual(self.calls[1][1]["start_date"], (TODAY - timedelta(days=60)).isoformat())

    def test_signal_only_near_term(self):
        rows = pogoda.forecast(self.town, TODAY, self.get)
        nights = [TODAY + timedelta(days=i) for i in range(20)]
        sig = pogoda.signals(self.town, rows, nights, TODAY)
        self.assertEqual(sorted((d - TODAY).days for d in sig), [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(sig[TODAY + timedelta(days=2)][0][2], 0.04)

    def test_bad_weather_lowers(self):
        bad = lambda url, p: daily(TODAY, 16, 13.0, precip=8.0, sun_h=1)
        rows = pogoda.forecast(self.town, TODAY, bad)
        sig = pogoda.signals(self.town, rows, [TODAY + timedelta(days=3)], TODAY)
        self.assertEqual(sig[TODAY + timedelta(days=3)][0][2], -0.04)


if __name__ == "__main__":
    unittest.main()
