#!/usr/bin/env python3
"""StayLyzer: codzienny kolektor cen konkurencji (Xotelo / dane TripAdvisor).

Uruchomienie lokalne:   python -m staylyzer.collector
Test bez internetu:     STAYLYZER_MOCK=1 python -m staylyzer.collector
Dane zapisujemy w data/obs/RRRR-MM.csv (jeden wiersz = jedno zapytanie).
"""
import csv
import json
import os
import sys
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from urllib import error, parse, request
from zoneinfo import ZoneInfo

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OBS_DIR = os.path.join(DATA, "obs")
OBS_FIELDS = ["obs_date", "hotel_key", "check_in", "nights", "adults", "status",
              "best_eur", "n_offers", "offers", "err"]
MOCK = os.environ.get("STAYLYZER_MOCK") == "1"
UA = "StayLyzer/0.1 (+https://github.com/kamilesik/staylyzer)"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def to_date(v):
    return v if isinstance(v, date) else datetime.strptime(str(v), "%Y-%m-%d").date()


def load_config(path=None):
    with open(path or os.path.join(ROOT, "config.yml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------- HTTP
class Limiter:
    def __init__(self, gap):
        self.gap, self.t, self.lock = gap, 0.0, threading.Lock()

    def wait(self):
        with self.lock:
            now = time.monotonic()
            delay = self.t + self.gap - now
            if delay > 0:
                time.sleep(delay)
            self.t = time.monotonic()


def http_json(url, limiter=None, tries=4):
    last = None
    for i in range(tries):
        if limiter:
            limiter.wait()
        try:
            req = request.Request(url, headers={"User-Agent": UA})
            with request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code not in (429, 500, 502, 503, 504):
                break
        except Exception as e:  # sieć, JSON
            last = f"{type(e).__name__}: {e}"
        time.sleep(2 ** i * 1.5)
    raise RuntimeError(last or "unknown")


# ---------------------------------------------------------------- Xotelo
def mock_rates(key, ci, nights, adults):
    """Sztuczne dane do testów (bez internetu)."""
    h = zlib.crc32(f"{key}|{ci}|{adults}".encode())
    if h % 11 == 0:
        return "empty", None, 0, ""
    if nights == 1 and h % 3 == 0:
        return "empty", None, 0, ""
    d = to_date(ci)
    season = 1.0 + 0.9 * max(0.0, 1 - abs((d - date(d.year, 7, 25)).days) / 45)
    wk = 1.15 if d.weekday() in (4, 5) else 1.0
    base = 60 + (h % 70) + 8 * adults
    los = {1: 1.25, 2: 1.1, 3: 1.0, 7: 0.9, 14: 0.82}.get(nights, 0.8)
    p = round(base * season * wk * los)
    return "ok", p, 2, f"BookingCom={p}|Agoda={p + 3}"


def fetch_rates(cfg, limiter, key, ci, nights, adults):
    if MOCK:
        st, best, n, offers = mock_rates(key, ci, nights, adults)
        return dict(status=st, best_eur=best, n_offers=n, offers=offers, err="")
    co = to_date(ci) + timedelta(days=nights)
    q = parse.urlencode({"hotel_key": key, "chk_in": str(ci), "chk_out": str(co),
                         "currency": cfg.get("currency", "EUR"), "adults": adults, "rooms": 1})
    try:
        j = http_json(f"{cfg['api']}/rates?{q}", limiter)
    except Exception as e:
        return dict(status="error", best_eur=None, n_offers=0, offers="", err=str(e)[:120])
    if j.get("error"):
        return dict(status="error", best_eur=None, n_offers=0, offers="", err=str(j["error"])[:120])
    res = j.get("result") or {}
    rates = res.get("rates") if isinstance(res, dict) else None
    rates = rates if rates is not None else (j.get("rates") or [])
    offers = {}
    for r in rates:
        try:
            v = float(r.get("rate"))
        except (TypeError, ValueError):
            continue
        name = str(r.get("name") or r.get("code") or "?").replace("|", "/").replace("=", "-")
        offers[name] = min(v, offers.get(name, v))
    if not offers:
        return dict(status="empty", best_eur=None, n_offers=0, offers="", err="")
    best = min(offers.values())
    return dict(status="ok", best_eur=round(best, 2), n_offers=len(offers),
                offers="|".join(f"{k}={round(v)}" for k, v in sorted(offers.items())), err="")


def resolve_keys(cfg, limiter):
    """Dla obiektów z polem `search` znajduje hotel_key i zapamiętuje go."""
    cache_path = os.path.join(DATA, "resolved_keys.json")
    cache = {}
    if os.path.exists(cache_path):
        cache = json.load(open(cache_path, encoding="utf-8"))
    changed = False
    for p in cfg["properties"]:
        if p.get("key"):
            continue
        s = p.get("search")
        if s in cache:
            p["key"] = cache[s]["key"]
            continue
        if MOCK:
            p["key"] = "mock-" + str(zlib.crc32(s.encode()))
            continue
        # /search w Xotelo jest tylko przez płatny RapidAPI, więc szukamy na darmowej liście obiektów miejscowości
        loc = next((q["key"].split("-")[0] for q in cfg["properties"] if q.get("key")), None)
        lst = []
        try:
            for off in (0, 100):
                j = http_json(f"{cfg['api']}/list?" + parse.urlencode(
                    {"location_key": loc, "limit": 100, "offset": off, "sort": "best_value"}), limiter)
                lst += ((j.get("result") or {}).get("list")) or []
        except Exception as e:
            log(f"UWAGA: nie udało się pobrać listy obiektów dla '{s}': {e}")
            continue
        words = [w.lower() for w in s.replace(",", " ").split() if len(w) > 2]
        cands = [it for it in lst if it.get("key") and all(w in str(it.get("name", "")).lower() for w in words[:2])]
        cands.sort(key=lambda it: -((it.get("review_summary") or {}).get("count") or 0))
        pick = cands[0] if cands else None
        if not pick:
            log(f"UWAGA: brak dopasowania dla '{s}'.")
            continue
        p["key"] = pick["key"]
        cache[s] = {"key": pick["key"], "name": pick.get("name")}
        changed = True
        log(f"Znaleziono '{s}' -> {pick.get('name')} [{pick['key']}]")
    if changed:
        os.makedirs(DATA, exist_ok=True)
        json.dump(cache, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- plan
def checkin_dates(profile, today):
    out = set()
    for r in profile["ranges"]:
        step = int(r.get("step", 1))
        if "rolling_days" in r:
            a, b = today, today + timedelta(days=int(r["rolling_days"]))
        else:
            a, b = to_date(r["from"]), to_date(r["to"])
        a = max(a, today)
        d = a
        while d <= b:
            out.add(d)
            d += timedelta(days=step)
    return sorted(out)


def interval_for(cfg, ci, today, key_dates):
    dd = (ci - today).days
    if ci in key_dates:
        return 1 if dd <= 60 else 2   # terminy kluczowe: gęsto, żeby widzieć dynamikę cen
    for z in cfg["zones"]:
        if dd <= z["max_days"]:
            return int(z["every"])
    return 7


def build_tasks(cfg, today):
    key_dates = {to_date(d) for d in cfg.get("key_dates", [])}
    horizon = today + timedelta(days=355)
    seen, tasks = set(), []
    props = [p for p in cfg["properties"] if p.get("key")]
    for pname, prof in cfg["profiles"].items():
        dates = checkin_dates(prof, today)
        for ci in dates:
            if ci > horizon:
                continue
            for n, probe in [(n, False) for n in prof.get("nights", [])] + \
                            [(n, True) for n in prof.get("probe_nights", [])]:
                guests = prof["guests"][:1] if probe else prof["guests"]
                for g in guests:
                    for p in props:
                        k = (p["key"], str(ci), n, g["adults"])
                        if k in seen:
                            continue
                        seen.add(k)
                        every = int(cfg.get("probe_every", 7)) if probe else interval_for(cfg, ci, today, key_dates)
                        phase = zlib.crc32("|".join(map(str, k)).encode()) % every
                        if today.toordinal() % every == phase:
                            tasks.append(dict(key=p["key"], ci=ci, nights=n, adults=g["adults"], every=every))
    # kolejność: najbliższe terminy najpierw
    tasks.sort(key=lambda t: (t["ci"], t["key"], t["nights"], t["adults"]))
    return tasks


# ---------------------------------------------------------------- zapis
def month_file(d):
    return os.path.join(OBS_DIR, f"{d:%Y-%m}.csv")


def append_rows(d, rows):
    if not rows:
        return
    os.makedirs(OBS_DIR, exist_ok=True)
    path = month_file(d)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=OBS_FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)


def update_fx(today):
    path = os.path.join(DATA, "fx.csv")
    rows = []
    if os.path.exists(path):
        rows = list(csv.reader(open(path, encoding="utf-8")))[1:]
    try:
        if MOCK:
            return
        j = http_json("https://api.nbp.pl/api/exchangerates/rates/a/eur/?format=json", tries=3)
        r = j["rates"][0]
        day, mid = r["effectiveDate"], r["mid"]
    except Exception as e:
        log("UWAGA: nie pobrano kursu NBP:", e)
        return
    if not rows or rows[-1][0] != day:
        os.makedirs(DATA, exist_ok=True)
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["date", "eur_pln"])
            w.writerow([day, mid])


def main():
    cfg = load_config()
    tz = ZoneInfo(cfg.get("timezone", "Europe/Warsaw"))
    now = datetime.now(tz)
    today = now.date()
    limiter = Limiter(float(cfg.get("rate_limit_sec", 0.35)))
    t0 = time.time()
    log(f"StayLyzer start {now:%Y-%m-%d %H:%M}" + (" [TRYB TESTOWY]" if MOCK else ""))
    update_fx(today)
    resolve_keys(cfg, limiter)
    tasks = build_tasks(cfg, today)
    cap = int(cfg.get("max_queries_per_run", 4000))
    if len(tasks) > cap:
        log(f"Zadań {len(tasks)} > limit {cap}, tną nadmiar (najdalsze terminy).")
        tasks = tasks[:cap]
    log(f"Do wykonania: {len(tasks)} zapytań.")
    budget = float(cfg.get("time_budget_min", 100)) * 60
    counts = {"ok": 0, "empty": 0, "error": 0}
    buf = []
    stop = threading.Event()

    def work(t):
        if stop.is_set() or time.time() - t0 > budget:
            return None
        r = fetch_rates(cfg, limiter, t["key"], t["ci"], t["nights"], t["adults"])
        r.update(obs_date=str(today), hotel_key=t["key"], check_in=str(t["ci"]),
                 nights=t["nights"], adults=t["adults"])
        return r

    done = 0
    with ThreadPoolExecutor(max_workers=int(cfg.get("workers", 2))) as ex:
        for r in ex.map(work, tasks):
            if r is None:
                continue
            done += 1
            counts[r["status"]] += 1
            buf.append(r)
            if len(buf) >= 200:
                append_rows(today, buf)
                buf = []
                log(f"  {done}/{len(tasks)}  ok={counts['ok']} brak={counts['empty']} błąd={counts['error']}")
            # ochrona przed zasypywaniem niedziałającego API
            if done == 60 and counts["error"] >= 54:
                stop.set()
                log("API prawie nie odpowiada (90% błędów w pierwszych 60). Przerywam.")
    append_rows(today, buf)

    sec = round(time.time() - t0)
    os.makedirs(DATA, exist_ok=True)
    rp = os.path.join(DATA, "runs.csv")
    new = not os.path.exists(rp)
    with open(rp, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "queries", "ok", "empty", "error", "seconds"])
        w.writerow([today, done, counts["ok"], counts["empty"], counts["error"], sec])
    log(f"Koniec: {done} zapytań w {sec}s. ok={counts['ok']} brak oferty={counts['empty']} błąd={counts['error']}")
    if done and counts["error"] / done > 0.5 and not MOCK:
        sys.exit(1)  # niech GitHub wyśle powiadomienie o nieudanym przebiegu


if __name__ == "__main__":
    main()
