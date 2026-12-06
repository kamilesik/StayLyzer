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


def aktywne(cfg):
    """Obiekty, dla których zbieramy ceny: z kluczem i bez `aktywny: false` (wyłączone na stronie Monitoring)."""
    return [p for p in cfg["properties"] if p.get("key") and p.get("aktywny", True) is not False]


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
    if zlib.crc32(key.encode()) % 4 == 0:   # co czwarty obiekt nie ma ofert (test omijania)
        return "empty", None, 0, ""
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
    return "ok", p, 2, f"Booking.com={p}|Agoda={p + 3}"


def fetch_rates(cfg, limiter, key, ci, nights, adults, rooms=1):
    if MOCK:
        st, best, n, offers = mock_rates(key, ci, nights, adults)
        return dict(status=st, best_eur=best, n_offers=n, offers=offers, err="")
    co = to_date(ci) + timedelta(days=nights)
    q = parse.urlencode({"hotel_key": key, "chk_in": str(ci), "chk_out": str(co),
                         "currency": cfg.get("currency", "EUR"), "adults": adults, "rooms": rooms})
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
    txt = "|".join(f"{k}={round(v)}" for k, v in sorted(offers.items()))
    # cena = cena z jednego portalu (domyślnie Booking.com); inne portale tylko zapisujemy w polu offers.
    # Agoda podaje np. ceny za osobę, więc minimum ze wszystkich portali mieszało różne rzeczy (audyt 2026-12-05).
    portal = cfg.get("portal", "Booking.com")
    if portal and portal != "*":
        best = offers.get(portal)
        if best is None:
            return dict(status="empty", best_eur=None, n_offers=len(offers), offers=txt, err="")
    elif not offers:
        return dict(status="empty", best_eur=None, n_offers=0, offers="", err="")
    else:
        best = min(offers.values())
    return dict(status="ok", best_eur=round(best, 2), n_offers=len(offers), offers=txt, err="")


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


# ---------------------------------------------------------------- zasięg cen (sonda)
COV_PATH = os.path.join(DATA, "coverage.json")


def load_cov():
    if os.path.exists(COV_PATH):
        try:
            return json.load(open(COV_PATH, encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_cov(cov):
    os.makedirs(DATA, exist_ok=True)
    json.dump(cov, open(COV_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)


def probe_dates(cfg, today, n):
    """n terminów rozłożonych na cały sezon, zawsze wtorek/środa/czwartek (rzadziej wyprzedane)."""
    alld = sorted({d for prof in cfg["profiles"].values() for d in checkin_dates(prof, today)
                   if d <= today + timedelta(days=355)})
    if not alld:
        return []
    want = 1 + today.toordinal() % 3
    pool = [d for d in alld if d.weekday() == want] or alld
    out = []
    for i in range(n):
        base = alld[round(i * (len(alld) - 1) / max(1, n - 1))]
        cand = min(pool, key=lambda d: (abs((d - base).days), d))
        if cand not in out:
            out.append(cand)
    return out


def due_for_probe(cfg, st, today):
    if not st or not st.get("last_probe"):
        return True
    every = int(cfg.get("dormant_probe_every", 2)) if st.get("status") == "dormant" \
        else int(cfg.get("active_probe_every", 7))
    return (today - to_date(st["last_probe"])).days >= every


def mark_open(st, today, max_ci):
    if st.get("status") != "active":
        st["since"] = str(today)
    st["status"] = "active"
    st["empty_probes"] = 0
    st["last_price"] = str(today)
    st["open_until"] = max(x for x in (st.get("open_until"), str(max_ci)) if x)


def probe_round(cfg, limiter, cov, props, today, workers):
    """Pierwszy krok przebiegu: sprawdza, czy obiekt ma w ogóle jakieś oferty na sezon.
    Obiekt bez ofert dostaje status 'dormant' i jest omijany przy pełnym skanowaniu."""
    dates = probe_dates(cfg, today, int(cfg.get("probe_samples", 6)))
    # sonda pyta o pobyt kilkunocny (domyślnie 3): 1 noc często nie spełnia minimalnego pobytu
    nights = int(cfg.get("probe_stay_nights", 3))
    ads = []
    for pr in cfg["profiles"].values():
        for st in profile_stays(pr):
            for a in st["adults"]:
                if a not in ads:
                    ads.append(a)
    due = [p for p in props if due_for_probe(cfg, cov.get(p["key"]), today)]
    if not due or not dates:
        return [], set()
    jobs = [(p["key"], ci, a) for p in due for ci in dates for a in ads]
    log(f"Sonda zasięgu: {len(due)} obiektów × {len(dates)} terminów × {len(ads)} (osoby) = {len(jobs)} zapytań.")

    def one(j):
        r = fetch_rates(cfg, limiter, j[0], j[1], nights, j[2])
        r.update(obs_date=str(today), hotel_key=j[0], check_in=str(j[1]), nights=nights, adults=j[2])
        return r

    with ThreadPoolExecutor(max_workers=workers) as ex:
        rows = list(ex.map(one, jobs))
    by = {}
    for r in rows:
        by.setdefault(r["hotel_key"], []).append(r)
    for p in due:
        rs = by.get(p["key"], [])
        if not rs or sum(r["status"] == "error" for r in rs) > len(rs) / 2:
            log(f"  {p['name']}: sonda nieudana (błędy API), status bez zmian.")
            continue
        st = cov.get(p["key"]) or {"status": "unknown", "empty_probes": 0, "open_until": None,
                                   "last_price": None, "since": str(today)}
        st["last_probe"] = str(today)
        oks = [r for r in rs if r["status"] == "ok"]
        if oks:
            mark_open(st, today, max(r["check_in"] for r in oks))
        else:
            st["empty_probes"] = st.get("empty_probes", 0) + 1
            if p.get("role") == "own":
                st["status"] = "active"          # własnego obiektu nigdy nie pomijamy
            elif st["status"] in ("unknown", "dormant") or st["empty_probes"] >= 2:
                if st["status"] != "dormant":
                    st["since"] = str(today)
                st["status"] = "dormant"
        cov[p["key"]] = st
        log(f"  {p['name']}: {'oferty są' if oks else 'brak ofert'} -> {st['status']}"
            + (f", otwarte do {st['open_until']}" if st.get("open_until") else ""))
    probed = {(r["hotel_key"], r["check_in"], r["nights"], r["adults"]) for r in rows}
    return rows, probed


# ---------------------------------------------------------------- plan
def profile_stays(prof):
    """Lista pobytów profilu: [{nights, adults: [..], weekdays: [..] | None, every: int | None, probe: bool}].
    Nowy format: `stays`. Stary format (`nights` x `guests` + `probe_nights`) zamieniamy na ten sam kształt."""
    if prof.get("stays"):
        return [dict(nights=int(s["nights"]), adults=list(s.get("adults", [2])), weekdays=s.get("weekdays"),
                     every=s.get("every"), probe=bool(s.get("probe"))) for s in prof["stays"]]
    ads = [g["adults"] for g in prof.get("guests", [{"adults": 2}])]
    out = [dict(nights=n, adults=ads, weekdays=None, every=None, probe=False) for n in prof.get("nights", [])]
    out += [dict(nights=n, adults=ads[:1], weekdays=None, every=None, probe=True) for n in prof.get("probe_nights", [])]
    return out


def own_short_stays(cfg, today, days=21):
    """Pobyty własnego obiektu krótsze niż jego minimalny pobyt: (przyjazd, noce), dla których w ostatnich
    `days` dniach był brak oferty, a dłuższy pobyt od tego samego dnia miał ofertę. Pytamy o nie tylko raz
    w tygodniu (żeby zauważyć skrócenie minimalnego pobytu), zamiast przy każdym odświeżeniu."""
    own = {p["key"] for p in cfg.get("properties", []) if p.get("role") == "own" and p.get("key")}
    if not own:
        return set()
    since = str(today - timedelta(days=days))
    empty, ok = set(), {}
    for d in {today, today.replace(day=1) - timedelta(days=1)}:
        path = month_file(d)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["hotel_key"] not in own or r["obs_date"] < since or r["adults"] != "2":
                    continue
                k = (r["check_in"], int(r["nights"]))
                if r["status"] == "empty":
                    empty.add(k)
                elif r["status"] == "ok":
                    ok[r["check_in"]] = max(ok.get(r["check_in"], 0), int(r["nights"]))
    return {(ci, n) for ci, n in empty if ok.get(ci, 0) > n}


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
    every = 7
    for z in cfg["zones"]:
        if dd <= z["max_days"]:
            every = int(z["every"])
            break
    # okres rezerwacji szczytu (np. od stycznia): wybrane miesiące odświeżamy gęściej (zalecenie 23)
    f = cfg.get("focus") or {}
    if f and today >= to_date(f["from"]) and ci.month in f.get("months", []):
        every = min(every, int(f.get("every", every)))
    return every


def build_tasks(cfg, today, cov=None, probed=None):
    key_dates = {to_date(d) for d in cfg.get("key_dates", [])}
    horizon = today + timedelta(days=355)
    seen, tasks = set(), []
    props = aktywne(cfg)
    cov = cov or {}
    probed = probed or set()
    margin = timedelta(days=int(cfg.get("open_margin_days", 21)))

    def allowed(p, ci):
        st = cov.get(p["key"])
        if not st or p.get("role") == "own":
            return True
        if st.get("status") == "dormant":
            return False                       # obiekt bez ofert: omijamy, sprawdza go sonda
        ou = st.get("open_until")
        if not ou:
            return True
        # poza znanym zasięgiem skanujemy tylko terminy kluczowe (brak oferty na szczycie to informacja)
        return ci <= to_date(ou) + margin or ci in key_dates

    own_keys = {p["key"] for p in props if p.get("role") == "own"}
    short = own_short_stays(cfg, today) if cfg.get("own_skip_below_min_stay", True) else set()
    for pname, prof in cfg["profiles"].items():
        dates = checkin_dates(prof, today)
        for ci in dates:
            if ci > horizon:
                continue
            for st in profile_stays(prof):
                if st["weekdays"] is not None and ci.weekday() not in st["weekdays"]:
                    continue
                n = st["nights"]
                for a in st["adults"]:
                    for p in props:
                        k = (p["key"], str(ci), n, a)
                        if k in seen:
                            continue
                        seen.add(k)
                        if not allowed(p, ci) or k in probed:
                            continue
                        if st["probe"]:
                            every = int(cfg.get("probe_every", 7))
                        elif st["every"]:
                            every = int(st["every"])
                        else:
                            every = interval_for(cfg, ci, today, key_dates)
                        if p["key"] in own_keys and (str(ci), n) in short:
                            every = max(every, 7)   # własny pobyt poniżej minimalnego: raz w tygodniu
                        phase = zlib.crc32("|".join(map(str, k)).encode()) % every
                        if today.toordinal() % every == phase:
                            tasks.append(dict(key=p["key"], ci=ci, nights=n, adults=a, every=every))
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


def already_done(today):
    """Zapytania (bez błędu) zapisane już dziś: (klucz, przyjazd, noce, osoby) jako tekst."""
    path = month_file(today)
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        return {(r["hotel_key"], r["check_in"], r["nights"], r["adults"]) for r in csv.DictReader(f)
                if r.get("obs_date") == str(today) and r.get("status") != "error"}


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
    workers = int(cfg.get("workers", 2))
    props = aktywne(cfg)
    cov = load_cov()
    prows, probed = probe_round(cfg, limiter, cov, props, today, workers)
    append_rows(today, prows)
    save_cov(cov)
    dorm = [p["name"] for p in props if (cov.get(p["key"]) or {}).get("status") == "dormant"]
    log(f"Zasięg: aktywnych {len([p for p in props if p['name'] not in dorm])}, pomijanych (bez ofert) {len(dorm)}"
        + (": " + ", ".join(dorm) if dorm else "") + ".")
    tasks = build_tasks(cfg, today, cov, probed)
    # drugi przebieg tego samego dnia (cron + zapasowe zadanie) nie powtarza zapytań zrobionych już dziś
    done_today = already_done(today)
    if done_today:
        before = len(tasks)
        tasks = [t for t in tasks if (t["key"], str(t["ci"]), str(t["nights"]), str(t["adults"])) not in done_today]
        log(f"Dziś zrobiono już {before - len(tasks)} z tych zapytań, pomijam je.")
    cap = int(cfg.get("max_queries_per_run", 4000))
    if len(tasks) > cap:
        log(f"Zadań {len(tasks)} > limit {cap}, tną nadmiar (najdalsze terminy).")
        tasks = tasks[:cap]
    log(f"Do wykonania: {len(tasks)} zapytań.")
    budget = float(cfg.get("time_budget_min", 100)) * 60
    counts = {"ok": 0, "empty": 0, "error": 0}
    for r in prows:
        counts[r["status"]] += 1
    scan_ok = {}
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
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(work, tasks):
            if r is None:
                continue
            done += 1
            counts[r["status"]] += 1
            if r["status"] == "ok":
                scan_ok[r["hotel_key"]] = max(scan_ok.get(r["hotel_key"], ""), r["check_in"])
            buf.append(r)
            if len(buf) >= 200:
                append_rows(today, buf)
                buf = []
                log(f"  {done}/{len(tasks)}  ok={counts['ok']} brak={counts['empty']} błąd={counts['error']}")
            # ochrona przed zasypywaniem niedziałającego API
            if done == 60 and counts["error"] - sum(r["status"] == "error" for r in prows) >= 54:
                stop.set()
                log("API prawie nie odpowiada (90% błędów w pierwszych 60). Przerywam.")
    append_rows(today, buf)
    for k, mx in scan_ok.items():
        mark_open(cov.setdefault(k, {"status": "unknown", "last_probe": str(today)}), today, mx)
    save_cov(cov)
    done += len(prows)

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
