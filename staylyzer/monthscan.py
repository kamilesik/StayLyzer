#!/usr/bin/env python3
"""Głęboki skan jednego zakresu dat (do 31 dni) dla wybranych obiektów.

Dla każdego dnia przyjazdu pytamy o pobyty o różnej długości, żeby widzieć:
wolne noce, ceny dzień po dniu, minimalny pobyt, rabaty za dłuższy pobyt, wpływ dnia tygodnia.
Zlecenie: plik scans/requests/<id>.json, wynik: data/monthscan/<id>.json
Uruchomienie: python -m staylyzer.monthscan [id ...]  (bez argumentów: wszystkie zlecenia bez wyniku)
"""
import glob
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from staylyzer.collector import ROOT, DATA, Limiter, fetch_rates, load_config, log, to_date

REQ = os.path.join(ROOT, "scans", "requests")
OUT = os.path.join(DATA, "monthscan")
NIGHTS = [1, 2, 3, 4, 5, 7, 10, 14]


def run(req_path, cfg):
    req = json.load(open(req_path, encoding="utf-8"))
    rid = req["id"]
    a, b = to_date(req["from"]), to_date(req["to"])
    if (b - a).days > 30:
        raise SystemExit(f"{rid}: zakres dłuższy niż 31 dni")
    # zlecenie albo ma wspólne adults/nights/rooms dla wszystkich obiektów, albo osobne "specs" na obiekt
    specs = req.get("specs") or [{"key": k, "adults": req.get("adults", [2]), "nights": req.get("nights", NIGHTS),
                                  "rooms": req.get("rooms", [1])} for k in req["objects"]]
    limiter = Limiter(float(cfg.get("rate_limit_sec", 0.35)))
    jobs = []
    d = a
    while d <= b:
        for sp in specs:
            for ad in sp.get("adults", [2]):
                for n in sp.get("nights", NIGHTS):
                    for rm in sp.get("rooms", [1]):
                        # API wymaga: liczba osób >= liczba apartamentów; per_room = tyle osób na apartament
                        a_eff = rm * int(sp["per_room"]) if sp.get("per_room") else ad
                        jobs.append((sp["key"], d, n, a_eff, rm))
        d += timedelta(days=1)
    log(f"{rid}: {len(jobs)} zapytań")

    def one(j):
        r = fetch_rates(cfg, limiter, j[0], j[1], j[2], j[3], j[4])
        return [j[0], str(j[1]), j[2], j[3], r["status"], r["best_eur"], r["offers"], r["err"], j[4]]

    with ThreadPoolExecutor(max_workers=int(cfg.get("workers", 6))) as ex:
        rows = list(ex.map(one, jobs))
    errs = sum(1 for r in rows if r[4] == "error")
    log(f"{rid}: gotowe, błędów {errs} z {len(rows)}")
    from collections import Counter
    for (msg, rm), c in Counter((r[7], r[8]) for r in rows if r[4] == "error").most_common(6):
        log(f"  błąd x{c} (rooms={rm}): {msg}")
    os.makedirs(OUT, exist_ok=True)
    json.dump({"id": rid, "from": req["from"], "to": req["to"], "scanned": str(date.today()),
               "fields": ["key", "check_in", "nights", "adults", "status", "best_eur", "offers", "err", "rooms"],
               "names": req.get("names", {}), "rows": rows},
              open(os.path.join(OUT, rid + ".json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    return errs, len(rows)


def main():
    cfg = load_config()
    want = sys.argv[1:]
    reqs = sorted(glob.glob(os.path.join(REQ, "*.json")))
    done = 0
    for p in reqs:
        rid = os.path.basename(p)[:-5]
        if want and rid not in want:
            continue
        if not want and os.path.exists(os.path.join(OUT, rid + ".json")):
            continue
        errs, n = run(p, cfg)
        done += 1
        if errs >= n:
            raise SystemExit(f"{rid}: wszystkie zapytania nieudane")
    log(f"zlecenia wykonane: {done}")


if __name__ == "__main__":
    main()
