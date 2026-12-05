#!/usr/bin/env python3
"""Test struktury cen: jak każdy obiekt liczy cenę (audyt 2026-12-05).

Na kilku terminach sezonu pytamy o różne liczby osób i długości pobytu, żeby ustalić:
dopłatę za osobę i największą liczbę osób w jednostce, opłatę za pobyt (np. sprzątanie),
rabat za długi pobyt, minimalny pobyt i różnicę weekend/tydzień.

Tryby:
  pelny  osoby 1-6 x pobyty 1, 2, 3, 4, 5, 7, 14 nocy (ok. 336 zapytań na obiekt); przy dodaniu obiektu
  lekki  osoby 1-6 przy 3 i 7 nocach + 2 i 4 osoby przy wszystkich długościach (ok. 176 na obiekt); co miesiąc
Wynik: data/monthscan/struktura-<data>-<tryb>.json (format skanu miesiąca, więc trafia do magazynu jak skan).

Uruchomienie: python -m staylyzer.struktura [--tryb pelny|lekki] [--klucze k1,k2] [--rok 2027]
"""
import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from staylyzer.collector import DATA, Limiter, fetch_rates, load_config, log, to_date

OUT = os.path.join(DATA, "monthscan")

# (miesiąc, dzień tygodnia): wtorek = dzień powszedni, piątek = weekend, sobota = przyjazd tygodniowy w szczycie
TERMINY = [(5, 1), (5, 4), (6, 1), (7, 1), (7, 5), (8, 1), (9, 1), (9, 4)]


def unique_id(base, folder=None):
    """Drugi test tego samego dnia (np. tylko nowe obiekty) nie może nadpisać pierwszego: dopisujemy -2, -3..."""
    folder = folder or OUT
    rid, i = base, 1
    while os.path.exists(os.path.join(folder, rid + ".json")):
        i += 1
        rid = f"{base}-{i}"
    return rid


def dates_for(year, terminy=TERMINY, day=12, last_june=24):
    """Pierwszy wskazany dzień tygodnia od `day` dnia miesiąca; czerwiec zawsze przed wakacjami."""
    out = []
    for m, wd in terminy:
        d = date(year, m, day)
        while d.weekday() != wd:
            d += timedelta(days=1)
        if m == 6 and d.day > last_june:
            d -= timedelta(days=7)
        out.append(d)
    return out


def grid(cfg, tryb):
    s = cfg.get("struktura", {})
    guests = s.get("osoby", [1, 2, 3, 4, 5, 6])
    nights = s.get("noce", [1, 2, 3, 4, 5, 7, 14])
    if tryb == "pelny":
        return sorted({(n, g) for n in nights for g in guests})
    return sorted({(n, g) for n in s.get("lekki_noce", [3, 7]) for g in guests} |
                  {(n, g) for n in nights for g in s.get("lekki_osoby", [2, 4])})


def season_year(cfg, today):
    for prof in cfg.get("profiles", {}).values():
        for r in prof.get("ranges", []):
            if "from" in r:
                return to_date(r["from"]).year
    return today.year + 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m staylyzer.struktura")
    ap.add_argument("--tryb", choices=["pelny", "lekki"], default="lekki")
    ap.add_argument("--klucze", help="tylko te obiekty (po przecinku); domyślnie wszystkie z ofertami")
    ap.add_argument("--rok", type=int)
    a = ap.parse_args(argv)
    cfg = load_config()
    today = date.today()
    props = [p for p in cfg["properties"] if p.get("key")]
    if a.klucze:
        want = set(a.klucze.split(","))
        props = [p for p in props if p["key"] in want]
    else:
        try:
            cov = json.load(open(os.path.join(DATA, "coverage.json"), encoding="utf-8"))
        except (OSError, ValueError):
            cov = {}
        props = [p for p in props if p.get("role") == "own" or (cov.get(p["key"]) or {}).get("status") != "dormant"]
    dates = [d for d in dates_for(a.rok or season_year(cfg, today)) if d > today]
    combos = grid(cfg, a.tryb)
    jobs = [(p["key"], d, n, g) for p in props for d in dates for n, g in combos]
    log(f"Test struktury cen ({a.tryb}): {len(props)} obiektów x {len(dates)} terminów x {len(combos)} = {len(jobs)} zapytań")
    limiter = Limiter(float(cfg.get("rate_limit_sec", 0.35)))

    def one(j):
        r = fetch_rates(cfg, limiter, j[0], j[1], j[2], j[3])
        return [j[0], str(j[1]), j[2], j[3], r["status"], r["best_eur"], r["offers"], r["err"], 1]

    with ThreadPoolExecutor(max_workers=int(cfg.get("workers", 6))) as ex:
        rows = list(ex.map(one, jobs))
    rid = unique_id(f"struktura-{today.isoformat()}-{a.tryb}")
    os.makedirs(OUT, exist_ok=True)
    json.dump({"id": rid, "from": str(min(dates)) if dates else None, "to": str(max(dates)) if dates else None,
               "scanned": str(today), "fields": ["key", "check_in", "nights", "adults", "status", "best_eur",
                                                 "offers", "err", "rooms"],
               "names": {p["key"]: p["name"] for p in props}, "skipped": [], "rows": rows},
              open(os.path.join(OUT, rid + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    errs = sum(1 for r in rows if r[4] == "error")
    log(f"{rid}: zapisano {len(rows)} odczytów, błędów {errs}")
    if rows and errs == len(rows):
        raise SystemExit("wszystkie zapytania nieudane")


if __name__ == "__main__":
    main()
