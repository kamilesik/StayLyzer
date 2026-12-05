"""Google Trends: zainteresowanie miejscowością i frazami noclegowymi.

Dostęp: biblioteka pytrends jest zarchiwizowana (kwiecień 2025), oficjalne Google Trends API jest
w zamkniętej wersji alfa. Używamy tych samych adresów co strona trends.google.com, raz w tygodniu,
z przerwami między zapytaniami i ponawianiem po błędzie 429. Gdy dostaniemy dostęp do API alfa,
wymieniamy tylko funkcję fetch().

Normalizacja: Trends podaje indeks 0..100 względem maksimum w danym zapytaniu (do 5 fraz), więc
w każdym zapytaniu jest kotwica (town.trends.anchor). Wartości z różnych zapytań sprowadzamy do
jednej skali mnożnikiem: średnia kotwicy w zapytaniu odniesienia / średnia kotwicy w tym zapytaniu.
Trends to próbka: małe frazy wahają się między pobraniami, więc uśredniamy kolejne pobrania.

Tabela `trends_raw`: surowe pobrania (jedna wartość = fraza x okres x pobranie).
"""
import json
import random
import statistics
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from http.cookiejar import CookieJar

from portier.sygnaly import siec

TABLES = {
    "trends_raw": [
        ("origin", "VARCHAR", "google_trends_web | google_trends_api"),
        ("observed_at", "TIMESTAMP", "kiedy pobrano"),
        ("town", "VARCHAR", ""),
        ("fetch_date", "DATE", "dzień pobrania"),
        ("request_id", "VARCHAR", "grupa/numer zapytania"),
        ("grp", "VARCHAR", "grupa fraz z pliku miejscowości"),
        ("geo", "VARCHAR", "PL, DE, CZ"),
        ("timeframe", "VARCHAR", "today 5-y | today 3-m"),
        ("period_start", "DATE", "początek tygodnia lub dzień"),
        ("term", "VARCHAR", "fraza"),
        ("anchor", "VARCHAR", "fraza kotwica w tym zapytaniu"),
        ("value", "DOUBLE", "indeks 0..100 w obrębie zapytania"),
        ("partial", "INTEGER", "1 = okres jeszcze trwa (niepełne dane)"),
    ],
}

BASE = "https://trends.google.com"
HL, TZ = "pl", "-60"
WEEKLY, DAILY = "today 5-y", "today 3-m"


class Client:
    """Minimalny klient adresów strony Google Trends (ciasteczko + explore + widgetdata)."""

    def __init__(self, pause=(20, 45)):
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        self.pause = pause
        self.warm = False

    def _get(self, path, params):
        txt = siec.get(f"{BASE}{path}", params, headers={"Accept": "application/json, text/plain, */*",
                                                         "Accept-Language": "pl,en;q=0.8"},
                       opener=self.opener, retries=5, backoff=30)
        return json.loads(txt[txt.index("{"):])   # odpowiedź zaczyna się od zabezpieczenia )]}'

    def _sleep(self):
        if self.pause:
            time.sleep(random.uniform(*self.pause))

    def timeseries(self, terms, geo, timeframe):
        if not self.warm:
            try:
                siec.get(f"{BASE}/?geo={geo}", headers={"Accept": "text/html"}, opener=self.opener, retries=2)
            except Exception:  # noqa: BLE001 - pierwsza strona bywa 429, ale ustawia ciasteczko
                pass
            self.warm = True
        req = {"comparisonItem": [{"keyword": t, "geo": geo, "time": timeframe} for t in terms],
               "category": 0, "property": ""}
        ex = self._get("/trends/api/explore", {"hl": HL, "tz": TZ, "req": json.dumps(req, ensure_ascii=False)})
        w = next(w for w in ex["widgets"] if w["id"] == "TIMESERIES")
        self._sleep()
        js = self._get("/trends/api/widgetdata/multiline",
                       {"hl": HL, "tz": TZ, "req": json.dumps(w["request"], ensure_ascii=False), "token": w["token"]})
        out = []
        for p in js["default"]["timelineData"]:
            start = datetime.fromtimestamp(int(p["time"]), timezone.utc).date()
            for t, v, has in zip(terms, p["value"], p.get("hasData", [True] * len(terms))):
                out.append({"period_start": start, "term": t, "value": float(v) if has or v else 0.0,
                            "partial": int(bool(p.get("isPartial")))})
        self._sleep()
        return out


def requests_for(town, proba=False):
    """Lista zapytań: (request_id, grupa, geo, timeframe, frazy) z kotwicą na początku."""
    tr = town["trends"]
    anchor = tr["anchor"]
    out = []
    for g, cfg in tr["groups"].items():
        a = cfg.get("anchor", anchor)   # kraj, w którym kotwica ma za mało wyszukiwań, ma własną
        terms = [t for t in cfg["terms"] if t != a]
        for i in range(0, len(terms), 4):
            out.append((f"{g}-{i // 4 + 1}", g, cfg.get("geo", "PL"), WEEKLY, [a] + terms[i:i + 4]))
    daily = [t for t in tr.get("daily_terms", []) if t != anchor][:4]
    if daily:
        out.append(("dzienne-1", "dzienne", "PL", DAILY, [anchor] + daily))
    if proba:   # próba źródeł: jedno zapytanie tygodniowe i jedno dzienne
        out = [r for r in out if r[1] == "nocleg"][:1] + [r for r in out if r[1] == "dzienne"]
    return out


def collect(town, data, today, proba=False, client=None):
    client = client or Client(pause=(5, 10) if proba else (20, 45))
    now = datetime.now().replace(microsecond=0)
    rows, errors = [], []
    for rid, grp, geo, tf, terms in requests_for(town, proba):
        try:
            for r in client.timeseries(terms, geo, tf):
                rows.append(dict(r, origin="google_trends_web", observed_at=now, town=town["id"], fetch_date=today,
                                 request_id=rid, grp=grp, geo=geo, timeframe=tf, anchor=terms[0]))
        except Exception as e:  # noqa: BLE001 - nieudane zapytanie uzupełni następny tydzień
            errors.append(f"{rid}: {type(e).__name__}: {e}")
    for e in errors:
        print("   trends, nieudane zapytanie:", e, flush=True)
    if not rows and errors:
        raise RuntimeError(f"Google Trends: wszystkie zapytania nieudane ({len(errors)})")
    return [("trends_raw", "google_trends_web", rows, ("fetch_date", "request_id", "term", "period_start"))]


def summary(rows):
    out = []
    for rid in sorted({r["request_id"] for r in rows}):
        rr = [r for r in rows if r["request_id"] == rid]
        per = sorted({r["period_start"] for r in rr})
        means = {}
        for r in rr:
            means.setdefault(r["term"], []).append(r["value"])
        out.append(f"{rid} ({rr[0]['geo']}, {rr[0]['timeframe']}): {len(per)} okresów {per[0]} .. {per[-1]}; średnio "
                   + ", ".join(f"{t} {statistics.mean(v):.1f}" for t, v in means.items()))
    return out


# --- jedna skala ---------------------------------------------------------------------------------

def scaled(rows, timeframe=WEEKLY, geo="PL"):
    """{(term, period_start): wartość na skali kotwicy} uśrednione po pobraniach.

    Mnożnik zapytania = średnia kotwicy w całym zbiorze / średnia kotwicy w tym zapytaniu,
    liczone na okresach wspólnych dla wszystkich zapytań tego samego pobrania."""
    rows = [r for r in rows if r["timeframe"] == timeframe and r["geo"] == geo and not r["partial"]]
    by_req = {}
    for r in rows:
        by_req.setdefault((r["fetch_date"], r["request_id"]), []).append(r)
    anchor_means = {}
    for k, rr in by_req.items():
        a = [r["value"] for r in rr if r["term"] == r["anchor"]]
        anchor_means[k] = statistics.mean(a) if a else 0
    ref = statistics.mean([v for v in anchor_means.values() if v > 0]) if any(anchor_means.values()) else 0
    acc = {}
    for k, rr in by_req.items():
        if not anchor_means[k]:
            continue
        f = ref / anchor_means[k]
        for r in rr:
            acc.setdefault((r["term"], r["period_start"]), []).append(r["value"] * f)
    return {k: statistics.mean(v) for k, v in acc.items()}


def usable_terms(rows, min_nonzero=0.7):
    """Frazy z niezerową wartością w co najmniej 70% tygodni (pozostałe są za małe dla Trends)."""
    cnt = {}
    for r in rows:
        if r["timeframe"] == WEEKLY:
            c = cnt.setdefault((r["geo"], r["term"]), [0, 0])
            c[0] += r["value"] > 0
            c[1] += 1
    return sorted(k for k, (nz, n) in cnt.items() if n and nz / n >= min_nonzero)


def _d(x):
    return x if isinstance(x, date) else date.fromisoformat(str(x)[:10])


def yoy(rows, terms, weeks=4):
    """Suma fraz z ostatnich `weeks` pełnych tygodni wobec tych samych tygodni rok wcześniej."""
    s = scaled(rows)
    if not s:
        return None
    periods = sorted({_d(p) for _, p in s})
    last = periods[-weeks:]
    if len(last) < weeks:
        return None

    def total(days):
        vals = [s.get((t, p)) for t in terms for p in days]
        vals = [v for v in vals if v is not None]
        return sum(vals) if vals else None
    now = total(last)
    prev_days = [min(periods, key=lambda x: abs((x - (p - timedelta(weeks=52))).days)) for p in last]
    before = total(prev_days)
    if not now or not before:
        return None
    return {"ratio": now / before, "weeks": [p.isoformat() for p in last]}


def spike(rows, terms):
    """Skok w danych dziennych: średnia ostatnich 7 dni wobec 28 dni wcześniej."""
    s = scaled(rows, DAILY)
    days = sorted({_d(p) for _, p in s})
    if len(days) < 35:
        return None

    def mean(ds):
        v = [s.get((t, d)) for t in terms for d in ds]
        v = [x for x in v if x is not None]
        return statistics.mean(v) if v else None
    a, b = mean(days[-7:]), mean(days[-35:-7])
    return None if not a or not b else a / b


def engine_signals(con, town, nights, today):
    """Sygnały obserwowane: zainteresowanie r/r (noce za 4-12 tygodni) i skok wyszukiwań (noce za 1-14 dni)."""
    cur = con.execute("SELECT * FROM trends_raw WHERE town = ?", [town["id"]])
    cols = [c[0] for c in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    if not rows:
        return {}
    tr = town["trends"]
    usable = {t for g, t in usable_terms(rows) if g == "PL"}
    nocleg = [t for t in tr["groups"].get("nocleg", {}).get("terms", []) if t in usable] or [tr["anchor"]]
    out = {}
    y = yoy(rows, nocleg)
    if y:
        x = max(-0.05, min(0.05, 0.25 * (y["ratio"] - 1)))
        if abs(x) >= 0.01:
            txt = (f"Wyszukiwania noclegów w okolicy (Google Trends, {len(nocleg)} fraz) w ostatnich 4 tygodniach: "
                   f"{(y['ratio'] - 1) * 100:+.0f}% r/r")
            for d in nights:
                if 28 <= (d - today).days <= 84:
                    out.setdefault(d, []).append(("trends", "Zainteresowanie r/r", round(x, 4), txt))
    sp = spike(rows, tr.get("daily_terms", []) or [tr["anchor"]])
    if sp and sp >= 1.3:
        for d in nights:
            if 1 <= (d - today).days <= 14:
                out.setdefault(d, []).append(("trends", "Skok wyszukiwań", 0.03,
                                              f"Wyszukiwania w ostatnich 7 dniach {(sp - 1) * 100:+.0f}% "
                                              "wobec 4 tygodni wcześniej (Google Trends, dane dzienne)"))
    return out
