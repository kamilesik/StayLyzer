"""Import danych kolektora StayLyzer (data/obs/*.csv) i skanów sezonu (data/monthscan/*.json)."""
import csv
import glob
import json
import os
from datetime import datetime

import yaml


def _num(v, cast=float):
    if v in (None, ""):
        return None
    try:
        return cast(v)
    except (TypeError, ValueError):
        return None


def _n_offers(offers):
    return len([o for o in (offers or "").split("|") if o])


def read_fx(root):
    p = os.path.join(root, "data", "fx.csv")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return {r["date"]: _num(r.get("eur_pln")) for r in csv.DictReader(f)}


def fx_on(fx, day):
    """Kurs NBP z tego dnia albo ostatni wcześniejszy (weekendy i święta nie mają kursu)."""
    if day in fx:
        return fx[day]
    prev = [d for d in fx if d <= day]
    return fx[max(prev)] if prev else None


def daily_rows(root, client_id):
    fx = read_fx(root)
    rows = []
    for path in sorted(glob.glob(os.path.join(root, "data", "obs", "*.csv"))):
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows.append(dict(
                    client_id=client_id, origin="staylyzer_daily",
                    observed_at=datetime.strptime(r["obs_date"], "%Y-%m-%d"),
                    hotel_key=r["hotel_key"], check_in=r["check_in"], nights=int(r["nights"]),
                    adults=int(r["adults"]), rooms=1, status=r["status"],
                    price_eur=_num(r.get("best_eur")), n_offers=_num(r.get("n_offers"), int),
                    offers=r.get("offers") or None, fx_eur_pln=fx_on(fx, r["obs_date"]),
                    err=r.get("err") or None, ref=None))
    return rows


def monthscan_rows(root, client_id):
    fx = read_fx(root)
    rows = []
    for path in sorted(glob.glob(os.path.join(root, "data", "monthscan", "*.json"))):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        fields = d["fields"]
        ts = datetime.strptime(d["scanned"], "%Y-%m-%d")
        for raw in d["rows"]:
            r = dict(zip(fields, raw))
            rows.append(dict(
                client_id=client_id, origin="monthscan", observed_at=ts,
                hotel_key=r["key"], check_in=r["check_in"], nights=int(r["nights"]),
                adults=int(r["adults"]), rooms=int(r.get("rooms") or 1), status=r["status"],
                price_eur=_num(r.get("best_eur")), n_offers=_n_offers(r.get("offers")),
                offers=r.get("offers") or None, fx_eur_pln=fx_on(fx, d["scanned"]), err=r.get("err") or None,
                ref=d["id"]))
    return rows


def property_rows(root, client_id):
    with open(os.path.join(root, "config.yml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    role = {"own": "own", "competitor": "competitor"}
    return [dict(client_id=client_id, hotel_key=p.get("key"), name=p.get("name"),
                 role=role.get(p.get("role"), p.get("role")), source="staylyzer_config")
            for p in cfg.get("properties", []) if p.get("key")]
