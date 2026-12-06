"""Scenariusze rynkowe: plik YAML = sztuczny rynek (portier.testy.rynek) + oczekiwany wynik silnika.

Nowy przypadek dodaje się jako plik tests/scenariusze/Snn-nazwa.yml, bez pisania kodu. Pola scenariusza
poza opisem rynku:

    id: S02
    nazwa: Rynek drożeje
    opis: ...                              # co sprawdzamy i dlaczego
    fx: 4.0                                # kurs EUR/PLN (domyślnie 4.0)
    szczyt: [2027-06-26, 2027-08-29]       # domyślnie PEAK z silnika
    wydarzenia: [[2027-06-10, 2027-06-11, 0.15, Długi weekend]]   # domyślnie brak (izolacja)
    popyt: {2027-06-10: [[pogoda, Ładna pogoda, 0.03, tekst]]}    # zamiast wydarzeń, jak sygnały popytu
    ograniczenia: {min_pln: 600, max_pln: 900}   # granice ceny właściciela (min/max_price_pln klienta)
    znany_blad: "opis"                     # scenariusz wykazuje znany błąd: test oczekuje porażki (xfail)
    oczekiwane:
      - sygnal: {klucz: rynek, noce: [od, do], jest: true, kierunek: "+", pct: [0.09, 0.10], tekst: "n=3"}
      - brak_sygnalow: {noce: [od, do], klucze: [rynek, podaz]}    # bez kluczy = żadnego sygnału
      - rekomendacja: {noce: [od, do], profil: zrownowazony, kierunek: "-", zmiana_max: 0.2, cena_min_pln: 500}
      - alert: {noce: [od, do], profil: zrownowazony, jest: false}
      - cena_konkurenta: {obiekt: a, noce: [od, do], tolerancja: 0.03}   # wobec ceny „jak przy tygodniu”
      - cena_wlasna: {noce: [od, do], tolerancja: 0.03}
      - pole: {noce: [od, do], nazwa: current_src, wartosc: brak_oferty}
      - pole: {noce: [od, do], nazwa: tip, zawiera: "rozważ 3 noce"}

Wspólne pola warunku: noce (zakres) albo daty (lista), dni_tygodnia (0 = poniedziałek).
"""
from datetime import date
from pathlib import Path

import yaml

from portier.pricing import PROFILES, apply_profile, build
from portier.testy.rynek import Rynek, _d

FX = 4.0


def wczytaj(path):
    spec = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    spec.setdefault("id", Path(path).stem)
    return spec


def uruchom(spec, data, **kw):
    """Buduje rynek w folderze data i liczy silnik na dzień ostatniego odczytu. Zwraca (wynik, rynek)."""
    r = Rynek(spec)
    con = r.zapisz(data)
    ev = [tuple(str(x) if i < 2 else x for i, x in enumerate(e)) for e in spec.get("wydarzenia", [])]
    demand = None
    if spec.get("popyt"):
        demand = {str(k): [tuple(s) for s in v] for k, v in spec["popyt"].items()}
    peak = tuple(_d(x) for x in spec["szczyt"]) if spec.get("szczyt") else None
    res = build(con, r.wlasciciel, r.konkurenci(), r.hotele(), (r.od, r.do), spec.get("fx", FX),
                today=r.stan_na, as_of=r.stan_na, events=ev, demand=demand, peak_range=peak, **kw)
    # granice ceny właściciela (jak min_price_pln / max_price_pln w pliku klienta)
    g = spec.get("ograniczenia") or {}
    res["limits"] = {"min_pln": g.get("min_pln"), "max_pln": g.get("max_pln")}
    return res, r


def _noce(res, w):
    out = []
    for n in res["nights"]:
        d = date.fromisoformat(n["date"])
        if "noce" in w and not (_d(w["noce"][0]) <= d <= _d(w["noce"][1])):
            continue
        if "daty" in w and d not in {_d(x) for x in w["daty"]}:
            continue
        if "dni_tygodnia" in w and d.weekday() not in w["dni_tygodnia"]:
            continue
        out.append(n)
    return out


def _kier(x, k):
    return {"+": x > 0, "-": x < 0, "0": x == 0}[k]


def _sprawdz_jeden(typ, w, res, rynek, fx):
    """Zwraca listę błędów (pusta = warunek spełniony)."""
    ns = _noce(res, w)
    if not ns:
        return [f"{typ}: brak nocy spełniających warunek {w}"]
    bl = []
    for n in ns:
        d = n["date"]
        sig = n["signals"]
        if typ == "sygnal":
            ss = [s for s in sig if s["key"] == w["klucz"]] if "klucz" in w else \
                 [s for s in sig if s["key"] in w["klucze"]]
            if not w.get("jest", True):
                if ss:
                    bl.append(f"{d}: nieoczekiwany sygnał {[s['label'] for s in ss]}")
                continue
            if not ss:
                bl.append(f"{d}: brak sygnału {w.get('klucz', w.get('klucze'))} (są: {[s['key'] for s in sig]})")
                continue
            s = ss[0]
            if "kierunek" in w and not _kier(s["pct"], w["kierunek"]):
                bl.append(f"{d}: sygnał {s['label']} {s['pct']:+.3f}, oczekiwany kierunek {w['kierunek']}")
            if "pct" in w and not (w["pct"][0] - 1e-9 <= s["pct"] <= w["pct"][1] + 1e-9):
                bl.append(f"{d}: sygnał {s['label']} {s['pct']:+.3f} poza zakresem {w['pct']}")
            if "tekst" in w and w["tekst"] not in s["text"]:
                bl.append(f"{d}: tekst „{s['text']}” nie zawiera „{w['tekst']}”")
        elif typ == "brak_sygnalow":
            ss = [s for s in sig if "klucze" not in w or s["key"] in w["klucze"]]
            if ss:
                bl.append(f"{d}: nieoczekiwane sygnały {[(s['key'], s['label'], s['pct']) for s in ss]}")
        elif typ in ("rekomendacja", "alert"):
            prof = w.get("profil", "zrownowazony")
            lim = res.get("limits") or {}
            new, total, alert = apply_profile(n, prof, min_pln=lim.get("min_pln"), max_pln=lim.get("max_pln"))
            if typ == "alert":
                if alert != w.get("jest", False):
                    bl.append(f"{d}: alert={alert}, oczekiwano {w.get('jest', False)} ({n['current_pln']} → {new})")
                continue
            if "kierunek" in w and not _kier(new - n["current_pln"], w["kierunek"]):
                bl.append(f"{d}: {n['current_pln']} → {new} zł, oczekiwany kierunek {w['kierunek']}")
            mx = w.get("zmiana_max", PROFILES[prof]["max_change"])
            if abs(total) > mx + 1e-9:
                bl.append(f"{d}: zmiana {total:+.3f} ponad limit {mx}")
            if "cena_min_pln" in w and new < w["cena_min_pln"]:
                bl.append(f"{d}: rekomendacja {new} zł poniżej ceny minimalnej {w['cena_min_pln']} zł")
            if "cena_max_pln" in w and new > w["cena_max_pln"]:
                bl.append(f"{d}: rekomendacja {new} zł powyżej ceny maksymalnej {w['cena_max_pln']} zł")
        elif typ == "cena_konkurenta":
            k = w["obiekt"]
            got = n["market"].get(k)
            true = rynek.cena_jak_tydzien(k, date.fromisoformat(d)) * fx
            if got is None:
                bl.append(f"{d}: brak ceny {k} w wyniku")
            elif abs(got / true - 1) > w.get("tolerancja", 0.03):
                bl.append(f"{d}: cena {k} {got} zł, prawda {true:.0f} zł ({got / true - 1:+.1%})")
        elif typ == "cena_wlasna":
            k = rynek.wlasciciel
            true = rynek.cena_jak_tydzien(k, date.fromisoformat(d))
            got = n["current_eur"]
            if abs(got / true - 1) > w.get("tolerancja", 0.03):
                bl.append(f"{d}: cena własna {got:.1f} EUR, prawda {true:.1f} EUR ({got / true - 1:+.1%})")
        elif typ == "pole":
            v = n.get(w["nazwa"])
            if "wartosc" in w and v != w["wartosc"]:
                bl.append(f"{d}: {w['nazwa']}={v!r}, oczekiwano {w['wartosc']!r}")
            if "zawiera" in w and (v is None or w["zawiera"] not in str(v)):
                bl.append(f"{d}: {w['nazwa']}={v!r} nie zawiera „{w['zawiera']}”")
        else:
            return [f"nieznany typ warunku: {typ}"]
    return bl


def sprawdz(spec, res, rynek):
    """Sprawdza wszystkie warunki scenariusza. Zwraca listę opisów błędów (pusta = scenariusz zaliczony)."""
    fx = spec.get("fx", FX)
    bledy = []
    for i, war in enumerate(spec.get("oczekiwane", []), 1):
        (typ, w), = war.items()
        for b in _sprawdz_jeden(typ, w, res, rynek, fx)[:8]:
            bledy.append(f"[{spec['id']} warunek {i}: {typ}] {b}")
    return bledy


def uruchom_katalog(katalog, md=None):
    """Uruchamia wszystkie scenariusze z folderu (np. prywatne scenariusze klienta). Zwraca kod wyjścia:
    0 = wszystkie zgodne z oczekiwaniem (także znane błędy, które nadal występują), 1 = niezgodność."""
    import tempfile
    L, kod = ["## Scenariusze", "", "| Nr | Nazwa | Wynik |", "| --- | --- | --- |"], 0
    szczegoly = []
    for p in sorted(Path(katalog).glob("*.yml")):
        spec = wczytaj(p)
        res, r = uruchom(spec, tempfile.mkdtemp(prefix="scen-"))
        bl = sprawdz(spec, res, r)
        if spec.get("znany_blad"):
            wynik = "znany błąd (nadal występuje)" if bl else "**przechodzi mimo znanego błędu: usuń znany_blad**"
            kod = max(kod, 0 if bl else 1)
        else:
            wynik = "zgodny" if not bl else f"**NIEZGODNY** ({len(bl)})"
            kod = max(kod, 1 if bl else 0)
            szczegoly += bl[:10]
        L.append(f"| {spec['id']} | {spec.get('nazwa', '')} | {wynik} |")
    txt = "\n".join(L + [""] + [f"- {b}" for b in szczegoly]) + "\n"
    if md:
        Path(md).write_text(txt, encoding="utf-8")
    print(txt)
    return kod


if __name__ == "__main__":
    import argparse
    import sys
    ap = argparse.ArgumentParser(prog="python -m portier.testy.scenariusze")
    ap.add_argument("katalog", help="folder z plikami scenariuszy *.yml")
    ap.add_argument("--md", help="zapisz raport (Markdown)")
    a = ap.parse_args()
    sys.exit(uruchom_katalog(a.katalog, a.md))
