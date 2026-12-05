from datetime import date

from portier.kontrola import probka
from portier.profil.ocena import kompletnosc, wczytaj_karty


def test_probka_needs_three_comps_and_future_dates():
    rows = []
    for c in "abc":
        rows.append((c, date(2027, 7, 10), 7, 2, 1, "ok", 100.0, "x", None))
    rows.append(("a", date(2027, 7, 11), 7, 2, 1, "ok", 100.0, "x", None))   # tylko 1 obiekt
    rows.append(("a", date(2020, 1, 1), 7, 2, 1, "ok", 100.0, "x", None))    # przeszłość
    out = probka(rows, set("abc"), seed=1, today=date(2026, 12, 6))
    assert len(out) == 3 and {o["przyjazd"] for o in out} == {date(2027, 7, 10)}


def test_karty_and_completeness(tmp_path):
    (tmp_path / "k1.yml").write_text("metraz: 38\nkuchnia: true\nwidok: ''\n", encoding="utf-8")
    k = wczytaj_karty(tmp_path)
    assert k == {"k1": {"metraz": 38, "kuchnia": True}}
    kat = {"cechy": [{"id": "metraz", "auto": False}, {"id": "kuchnia", "auto": False},
                     {"id": "widok", "auto": False}, {"id": "typ", "auto": True}]}
    assert kompletnosc(k["k1"], kat) == 0.67
