#!/usr/bin/env python3
"""Skan sezonu przy wdrożeniu obiektu (strategia cen 2026-12-05, etap 2).

Tworzy zlecenia skanu (scans/requests/nowy-<nazwa>-NN.json, po 31 dni), które workflow „Skan miesiąca”
wykonuje po wypchnięciu na main. Każdy dzień przyjazdu w sezonie (także poniedziałki), 2 i 4 osoby,
minimalny pobyt właściciela i 7 nocy, jeden lokal. Ok. 4 zapytania na dzień i obiekt, czyli ok. 800 na
obiekt w sezonie 200 dni. Pełny skan wszystkich osób i długości dla każdego dnia (ok. 8000 na obiekt) nie
daje nowej wiedzy: strukturę cen (dopłaty za osoby, opłaty i rabaty za długość) mierzy test struktury cen.

Zlecenia z prefiksem nowy- czyta silnik cen (refs LIKE 'nowy-%').

Przykład:
  python -m staylyzer.wdrozenie --nazwa c-nowi --klucze g815488-d15828037,g815488-d12535581 \
      --od 2027-04-15 --do 2027-10-31 --noce 3,7
"""
import argparse
import json
import os
from datetime import date, timedelta

from staylyzer.collector import ROOT, load_config

REQ = os.path.join(ROOT, "scans", "requests")


def chunks(a, b, days=31):
    out = []
    while a <= b:
        e = min(b, a + timedelta(days=days - 1))
        out.append((a, e))
        a = e + timedelta(days=1)
    return out


def requests(nazwa, keys, a, b, noce, osoby, names=None, note=""):
    names = names or {}
    out = []
    for i, (s, e) in enumerate(chunks(a, b), 1):
        out.append({"id": f"nowy-{nazwa}-{i:02d}", "from": s.isoformat(), "to": e.isoformat(),
                    "note": note or "Skan sezonu przy wdrożeniu (strategia cen 2026-12-05)",
                    "specs": [{"key": k, "adults": list(osoby), "nights": list(noce), "rooms": [1]} for k in keys],
                    "names": {k: names[k] for k in keys if k in names}})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m staylyzer.wdrozenie")
    ap.add_argument("--nazwa", required=True, help="część identyfikatora zlecenia, np. c-nowi")
    ap.add_argument("--klucze", required=True, help="klucze obiektów po przecinku")
    ap.add_argument("--od", required=True)
    ap.add_argument("--do", required=True)
    ap.add_argument("--noce", default="3,7", help="minimalny pobyt właściciela i 7 nocy, np. 3,7")
    ap.add_argument("--osoby", default="2,4")
    a = ap.parse_args(argv)
    cfg = load_config()
    names = {p["key"]: p["name"] for p in cfg["properties"] if p.get("key")}
    keys = [k.strip() for k in a.klucze.split(",") if k.strip()]
    noce = sorted({int(x) for x in a.noce.split(",")})
    osoby = sorted({int(x) for x in a.osoby.split(",")})
    reqs = requests(a.nazwa, keys, date.fromisoformat(a.od), date.fromisoformat(a.do), noce, osoby, names)
    os.makedirs(REQ, exist_ok=True)
    total = 0
    for r in reqs:
        p = os.path.join(REQ, r["id"] + ".json")
        if os.path.exists(p):
            raise SystemExit(f"{p} już istnieje")
        json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        days = (date.fromisoformat(r["to"]) - date.fromisoformat(r["from"])).days + 1
        total += days * len(keys) * len(noce) * len(osoby)
    print(f"zapisano {len(reqs)} zleceń, ok. {total} zapytań")


if __name__ == "__main__":
    main()
