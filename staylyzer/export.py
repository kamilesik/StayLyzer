#!/usr/bin/env python3
"""Buduje docs/data.json dla dashboardu na podstawie data/obs/*.csv."""
import csv
import glob
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from .collector import DATA, ROOT, load_config, to_date

OUT = os.path.join(ROOT, "docs", "data.json")


def read_obs():
    for path in sorted(glob.glob(os.path.join(DATA, "obs", "*.csv"))):
        with open(path, encoding="utf-8") as f:
            yield from csv.DictReader(f)


def main():
    cfg = load_config()
    cache = {}
    cp = os.path.join(DATA, "resolved_keys.json")
    if os.path.exists(cp):
        cache = json.load(open(cp, encoding="utf-8"))
    props = []
    for p in cfg["properties"]:
        key = p.get("key") or (cache.get(p.get("search")) or {}).get("key")
        if key:
            props.append(dict(key=key, name=p["name"], role=p.get("role", "competitor")))
    cov = {}
    cvp = os.path.join(DATA, "coverage.json")
    if os.path.exists(cvp):
        cov = json.load(open(cvp, encoding="utf-8"))
    for p in props:
        c = cov.get(p["key"]) or {}
        p["status"] = c.get("status", "unknown")
        p["open_until"] = c.get("open_until")
        p["last_price"] = c.get("last_price")
        p["last_probe"] = c.get("last_probe")
    idx = {p["key"]: i for i, p in enumerate(props)}
    key_dates = {str(to_date(d)) for d in cfg.get("key_dates", [])}

    # ostatnie dwa odczyty z różnych dni dla każdego zadania + historia dla terminów kluczowych
    last, prev, history = {}, {}, {}
    total = 0
    status_n = {"ok": 0, "empty": 0, "error": 0}
    for r in read_obs():
        i = idx.get(r["hotel_key"])
        if i is None:
            continue
        total += 1
        status_n[r["status"]] = status_n.get(r["status"], 0) + 1
        k = (i, r["check_in"], int(r["nights"]), int(r["adults"]))
        cur = (r["obs_date"], r["status"], float(r["best_eur"]) if r["best_eur"] else None,
               int(r["n_offers"] or 0), r["offers"])
        if k in last and last[k][0] != cur[0]:
            prev[k] = last[k]
        last[k] = cur
        if r["check_in"] in key_dates and r["status"] != "error":
            history.setdefault(r["check_in"], {}).setdefault(f"{i}|{k[2]}|{k[3]}", {})[cur[0]] = cur[2]

    latest = [[k[0], k[1], k[2], k[3], v[1], v[2], v[3], v[0], v[4]] for k, v in last.items()]
    latest.sort(key=lambda x: (x[1], x[0], x[2], x[3]))

    events = []
    for k, v in last.items():
        p = prev.get(k)
        if not p:
            continue
        if p[1] == "ok" and v[1] == "ok" and p[2] and abs(v[2] / p[2] - 1) >= 0.10:
            events.append(dict(type="price", prop=k[0], check_in=k[1], nights=k[2], adults=k[3],
                               date=v[0], was=p[2], now=v[2]))
        elif p[1] == "ok" and v[1] == "empty":
            events.append(dict(type="soldout", prop=k[0], check_in=k[1], nights=k[2], adults=k[3],
                               date=v[0], was=p[2], now=None))
        elif p[1] == "empty" and v[1] == "ok":
            events.append(dict(type="reopen", prop=k[0], check_in=k[1], nights=k[2], adults=k[3],
                               date=v[0], was=None, now=v[2]))
    events.sort(key=lambda e: (e["date"], e["check_in"]), reverse=True)

    hist = {ci: {k: sorted(d.items()) for k, d in m.items()} for ci, m in history.items()}

    fx = None
    fp = os.path.join(DATA, "fx.csv")
    if os.path.exists(fp):
        rows = list(csv.reader(open(fp, encoding="utf-8")))[1:]
        if rows:
            fx = dict(date=rows[-1][0], eur_pln=float(rows[-1][1]))
    runs = []
    rp = os.path.join(DATA, "runs.csv")
    if os.path.exists(rp):
        for r in list(csv.DictReader(open(rp, encoding="utf-8")))[-30:]:
            runs.append({k: (int(v) if v.isdigit() else v) for k, v in r.items()})

    out = dict(
        generated=datetime.now(ZoneInfo(cfg.get("timezone", "Europe/Warsaw"))).strftime("%Y-%m-%d %H:%M"),
        currency=cfg.get("currency", "EUR"), fx=fx, properties=props, key_dates=sorted(key_dates),
        fields=["prop", "check_in", "nights", "adults", "status", "best", "n_offers", "obs_date", "offers"],
        latest=latest, history=hist, events=events[:300], runs=runs,
        totals=dict(observations=total, **status_n),
    )
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"docs/data.json: {len(latest)} zadań, {total} obserwacji, {os.path.getsize(OUT) // 1024} KB")


if __name__ == "__main__":
    main()
