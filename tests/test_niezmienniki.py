"""Niezmienniki silnika cen (stały zestaw testów, poziom 3): własności prawdziwe dla dowolnego rynku.

Sprawdzane na losowych, ale powtarzalnych rynkach (stałe ziarna), żeby wynik testu był zawsze ten sam.
Numeracja jak w planie testów. Niezmienniki 7 i 9 są też w test_stan_na_dzien.py. N10: granice właściciela.
"""
import copy
import json
import re
from datetime import timedelta

import pytest

from portier.pricing import PROFILES, apply_profile
from portier.testy import scenariusze as S
from portier.testy.rynek import losowy

ZIARNA = list(range(1, 9))


def _run(spec, tmp_path, name):
    res, rynek = S.uruchom(spec, tmp_path / name)
    return res, rynek


def _total(n, profil="zrownowazony"):
    return apply_profile(n, profil)[1]


def _noce(res):
    return {n["date"]: n for n in res["nights"]}


@pytest.mark.parametrize("seed", ZIARNA)
def test_n1_zmiana_w_limicie_profilu(seed, tmp_path):
    res, _ = _run(losowy(seed), tmp_path, "a")
    for n in res["nights"]:
        for p, cfg in PROFILES.items():
            new, total, _ = apply_profile(n, p)
            assert abs(total) <= cfg["max_change"] + 1e-9
            assert abs(new - n["current_pln"]) <= n["current_pln"] * cfg["max_change"] + 5   # +zaokrąglenie


@pytest.mark.parametrize("seed", ZIARNA)
def test_n10_granice_wlasciciela(seed, tmp_path):
    """Propozycja nigdy poza min/max właściciela, w każdym profilu (S03)."""
    res, _ = _run(losowy(seed), tmp_path, "a")
    ceny = sorted(n["current_pln"] for n in res["nights"])
    lo, hi = ceny[len(ceny) // 3], ceny[2 * len(ceny) // 3]
    for n in res["nights"]:
        for p in PROFILES:
            new, _, _ = apply_profile(n, p, min_pln=lo, max_pln=hi)
            assert lo <= new <= hi


@pytest.mark.parametrize("seed", ZIARNA)
def test_n2_skala_cen(seed, tmp_path):
    """Wszystkie ceny razy k (np. inna waluta) dają te same sygnały i cenę obecną razy k."""
    spec = losowy(seed)
    res, _ = _run(spec, tmp_path, "a")
    s2 = copy.deepcopy(spec)
    for o in s2["obiekty"].values():
        o["cena"] = o["cena"] * 1.37
        o["oplata"] = o.get("oplata", 0) * 1.37
    res2, _ = _run(s2, tmp_path, "b")
    a, b = _noce(res), _noce(res2)
    assert a.keys() == b.keys()
    for d in a:
        assert b[d]["current_eur"] == pytest.approx(a[d]["current_eur"] * 1.37, rel=2e-3), d
        sa = {(s["key"], s["label"]): s["pct"] for s in a[d]["signals"]}
        sb = {(s["key"], s["label"]): s["pct"] for s in b[d]["signals"]}
        assert sa.keys() == sb.keys(), d
        for k in sa:
            assert sb[k] == pytest.approx(sa[k], abs=2e-3), (d, k)


@pytest.mark.parametrize("seed", ZIARNA)
def test_n3_kolejnosc_obiektow(seed, tmp_path):
    """Kolejność obiektów w danych i w zestawie konkurencji nie zmienia wyniku."""
    spec = losowy(seed)
    res, _ = _run(spec, tmp_path, "a")
    s2 = copy.deepcopy(spec)
    s2["obiekty"] = dict(reversed(list(spec["obiekty"].items())))
    res2, _ = _run(s2, tmp_path, "b")
    assert json.dumps(res["nights"], sort_keys=True) == json.dumps(res2["nights"], sort_keys=True)


def _wzrost(spec, x, typ="cena"):
    """Ta sama zmiana dla wszystkich konkurentów w środkowym tygodniu sezonu."""
    s2 = copy.deepcopy(spec)
    od = S._d(spec["sezon"]["od"]) + timedelta(days=14)
    kk = [k for k, o in spec["obiekty"].items() if k.startswith("k")]
    z = {"typ": typ, "obiekty": kk, "noce": [od.isoformat(), (od + timedelta(days=6)).isoformat()]}
    z.update({"x": x} if typ == "cena" else {"lokale": 0 if x else 1})
    s2["zmiany"] = spec["zmiany"] + [z]
    return s2, od


@pytest.mark.parametrize("seed", ZIARNA)
def test_n4_drozszy_rynek_nie_obniza(seed, tmp_path):
    """Wyższe ceny całej konkurencji (reszta bez zmian) nigdy nie obniżają rekomendacji."""
    spec = losowy(seed)
    res, _ = _run(spec, tmp_path, "a")
    s2, od = _wzrost(spec, 1.12)
    res2, _ = _run(s2, tmp_path, "b")
    a, b = _noce(res), _noce(res2)
    for i in range(7):
        d = (od + timedelta(days=i)).isoformat()
        if d in a and d in b:
            assert _total(b[d]) >= _total(a[d]) - 1e-9, (d, a[d]["signals"], b[d]["signals"])


ZNANY_BLAD_N5 = pytest.mark.xfail(strict=True, reason=(
    "Znany błąd: gdy konkurencja wyprzeda się do zera, znikają jej ceny, więc znika też sygnał rynku "
    "(np. +10%), a zostaje tylko podaż (+8%): pełna wyprzedaż daje niższą rekomendację niż częściowa. "
    "Do poprawy: przy braku wolnych miejsc zachować ostatnią znaną relację cen rynku."))


@pytest.mark.parametrize("seed", [pytest.param(z, marks=ZNANY_BLAD_N5) if z == 2 else z for z in ZIARNA])
def test_n5_mniej_wolnych_nie_obniza(seed, tmp_path):
    """Mniej wolnych lokali u konkurencji nigdy nie obniża rekomendacji na te noce."""
    spec = losowy(seed)
    res, _ = _run(spec, tmp_path, "a")
    s2, od = _wzrost(spec, 1, typ="wolne")
    res2, _ = _run(s2, tmp_path, "b")
    a, b = _noce(res), _noce(res2)
    for i in range(7):
        d = (od + timedelta(days=i)).isoformat()
        if d in a and d in b:
            assert _total(b[d]) >= _total(a[d]) - 1e-9, (d, a[d]["signals"], b[d]["signals"])


@pytest.mark.parametrize("seed", ZIARNA)
def test_n6_inne_portale_i_bledy_bez_wplywu(seed, tmp_path):
    """Oferty innych portali i dodatkowe odczyty z błędem API nie zmieniają wyniku."""
    spec = losowy(seed)
    res, _ = _run(spec, tmp_path, "a")
    s2 = copy.deepcopy(spec)
    kk = [k for k in spec["obiekty"] if k.startswith("k")]
    s2["odczyty"] = ["2026-12-04", "2026-12-05"]
    s2["zmiany"] = spec["zmiany"] + [{"typ": "agoda", "obiekty": kk, "x": 0.5},
                                     {"typ": "blad", "obiekty": kk[:2], "od_odczytu": "2026-12-05"}]
    res2, _ = _run(s2, tmp_path, "b")
    a, b = _noce(res), _noce(res2)
    for d in a:
        assert {(s["key"], s["pct"]) for s in a[d]["signals"]} == {(s["key"], s["pct"]) for s in b[d]["signals"]}, d
        assert a[d]["current_pln"] == b[d]["current_pln"], d


@pytest.mark.parametrize("seed", ZIARNA)
def test_n8_sygnal_rynku_z_co_najmniej_3_obiektow(seed, tmp_path):
    res, _ = _run(losowy(seed), tmp_path, "a")
    for n in res["nights"]:
        for s in n["signals"]:
            assert s["text"], (n["date"], s)
            if s["key"] == "rynek":
                m = re.search(r"n=(\d+)", s["text"])
                assert m and int(m.group(1)) >= 3, (n["date"], s["text"])
