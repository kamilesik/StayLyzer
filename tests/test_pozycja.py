from datetime import date, timedelta

from portier.pozycja import pozycja, weighted_median


def r(hk, ci, L, ad, p):
    return (hk, ci, L, ad, 1, "ok" if p else "empty", p, "x", None)


def test_weighted_median():
    assert weighted_median([(1, 1), (2, 1), (3, 1)]) == 2
    assert weighted_median([(1, 1), (2, 1)]) == 1.5
    assert weighted_median([(1, 0.2), (2, 0.2), (10, 1.0)]) == 10


def season_rows(own_june=150.0, own_july=110.0):
    rows = []
    for m, own_p in ((6, own_june), (7, own_july)):
        for day in range(1, 15):
            d = date(2027, m, day)
            rows.append(r("own", d, 7, 2, own_p))
            rows.append(r("own", d, 7, 4, own_p))
            rows.append(r("own", d, 3, 2, None))   # brak oferty krótszej niż 7 nocy
            for i, c in enumerate(("a", "b", "c")):
                rows.append(r(c, d, 7, 2, 90.0 + i * 10))       # mediana 100
                rows.append(r(c, d, 7, 4, 100.0 + i * 10))      # mediana 110
                rows.append(r(c, d, 3, 2, 120.0))
    return rows


def test_uses_owner_min_stay_and_both_group_sizes():
    out = pozycja(season_rows(), "own", ["a", "b", "c"], months=[6, 7])
    jun = out["miesiace"][0]
    assert jun["noce"] == 7 and jun["min_pobyt"] == 7
    assert jun["os2"]["pozycja"] == 0.5 and jun["os2"]["obiekty"] == 3
    assert round(jun["os4"]["pozycja"], 3) == round(150 / 110 - 1, 3)


def test_flags_month_far_from_season_and_needs_three_comps():
    out = pozycja(season_rows(), "own", ["a", "b", "c"], months=[6, 7])
    assert any(h.startswith("Czerwiec") for h, _ in out["zalecenia"])
    few = pozycja(season_rows(), "own", ["a", "b"], months=[6, 7])
    assert all("os2" not in m for m in few["miesiace"])


def test_cross_month_stays_skipped():
    rows = [r("own", date(2027, 6, 28), 7, 2, 100.0)] + [r(c, date(2027, 6, 28), 7, 2, 100.0) for c in "abc"]
    out = pozycja(rows, "own", list("abc"), months=[6])
    assert "os2" not in out["miesiace"][0]
