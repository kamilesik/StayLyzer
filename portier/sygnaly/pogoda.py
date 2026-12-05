"""Pogoda: codzienna prognoza na 16 dni i archiwum dzienne (Open-Meteo).

Tabela `pogoda`: każda prognoza zapisana osobno (snapshot = dzień pobrania, lead_days = ile dni
naprzód), żeby później sprawdzić trafność prognozy na 3, 7 i 14 dni i nie mieszać jej z pogodą,
która faktycznie była. Tabela `pogoda_hist`: pogoda, która była (archiwum, opóźnienie ok. 5 dni).

Licencja: bezpłatny plan Open-Meteo jest tylko do użytku niekomercyjnego (pilotaż). Przed sprzedażą
SmartPortier: płatny plan albo inne źródło (np. MET Norway); źródło wybiera pole weather.source.
"""
from datetime import date, datetime, timedelta

from portier.sygnaly import siec

FORECAST = "https://api.open-meteo.com/v1/forecast"
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
DAILY = "temperature_2m_max,temperature_2m_min,precipitation_sum,sunshine_duration,wind_speed_10m_max,weather_code"

_COLS = [
    ("temp_max_c", "DOUBLE", ""),
    ("temp_min_c", "DOUBLE", ""),
    ("precip_mm", "DOUBLE", ""),
    ("sunshine_h", "DOUBLE", "godziny słońca"),
    ("wind_max_kmh", "DOUBLE", ""),
    ("wmo_code", "INTEGER", "kod pogody WMO"),
]
TABLES = {
    "pogoda": [
        ("origin", "VARCHAR", "open_meteo"),
        ("observed_at", "TIMESTAMP", "kiedy pobrano"),
        ("town", "VARCHAR", "id miejscowości"),
        ("snapshot", "DATE", "dzień pobrania prognozy"),
        ("forecast_date", "DATE", "dzień, którego dotyczy prognoza"),
        ("lead_days", "INTEGER", "ile dni naprzód"),
    ] + _COLS,
    "pogoda_hist": [
        ("origin", "VARCHAR", "open_meteo_archiwum"),
        ("observed_at", "TIMESTAMP", "kiedy pobrano"),
        ("town", "VARCHAR", ""),
        ("day", "DATE", ""),
    ] + _COLS,
}


def _rows(js):
    d = js["daily"]
    out = []
    for i, t in enumerate(d["time"]):
        def v(k):
            x = d.get(k, [None] * len(d["time"]))[i]
            return x
        sun = v("sunshine_duration")
        code = v("weather_code")
        out.append({"day": date.fromisoformat(t), "temp_max_c": v("temperature_2m_max"),
                    "temp_min_c": v("temperature_2m_min"), "precip_mm": v("precipitation_sum"),
                    "sunshine_h": None if sun is None else round(sun / 3600, 2),
                    "wind_max_kmh": v("wind_speed_10m_max"), "wmo_code": None if code is None else int(code)})
    return out


def forecast(town, today, get=siec.get_json):
    js = get(FORECAST, {"latitude": town["lat"], "longitude": town["lon"], "daily": DAILY,
                        "timezone": town.get("timezone", "Europe/Warsaw"), "forecast_days": 16})
    now = datetime.now().replace(microsecond=0)
    out = []
    for r in _rows(js):
        day = r.pop("day")
        out.append(dict(r, origin="open_meteo", observed_at=now, town=town["id"], snapshot=today,
                        forecast_date=day, lead_days=(day - today).days))
    return out


def history(town, start, end, get=siec.get_json):
    if start > end:
        return []
    js = get(ARCHIVE, {"latitude": town["lat"], "longitude": town["lon"], "daily": DAILY,
                       "timezone": town.get("timezone", "Europe/Warsaw"),
                       "start_date": start.isoformat(), "end_date": end.isoformat()})
    now = datetime.now().replace(microsecond=0)
    return [dict(r, origin="open_meteo_archiwum", observed_at=now, town=town["id"])
            for r in _rows(js) if r["temp_max_c"] is not None]


def collect(town, data, today, proba=False, get=siec.get_json):
    from portier import warehouse
    out = [("pogoda", "open_meteo", forecast(town, today, get), ("town", "snapshot", "forecast_date"))]
    w = town.get("weather", {})
    first = w.get("history_from", date(today.year - 5, 1, 1))
    first = first if isinstance(first, date) else date.fromisoformat(str(first))
    have = [] if proba else [r["day"] for r in warehouse.read_origin("pogoda_hist", "open_meteo_archiwum", data)
                             if r["town"] == town["id"]]
    # pierwszy raz: całe archiwum; potem tylko ostatnie 60 dni (archiwum poprawia ostatnie dni)
    start = first if not have else max(first, today - timedelta(days=60))
    if proba:
        start = today - timedelta(days=14)
    out.append(("pogoda_hist", "open_meteo_archiwum", history(town, start, today - timedelta(days=1), get),
                ("town", "day")))
    return out


def summary(rows):
    if not rows:
        return ["brak danych"]
    days = sorted(rows, key=lambda r: r.get("forecast_date") or r.get("day"))
    a, b = days[0], days[-1]
    k = "forecast_date" if "forecast_date" in a else "day"
    return [f"{len(rows)} dni, {a[k]} .. {b[k]}; pierwszy: maks. {a['temp_max_c']}°C, opady {a['precip_mm']} mm, "
            f"słońce {a['sunshine_h']} h, wiatr {a['wind_max_kmh']} km/h"]


# --- sygnał dla silnika -------------------------------------------------------------------------

def classify(r, cfg):
    """+1 dzień plażowy, -1 dzień brzydki, 0 zwykły."""
    b, z = cfg.get("beach", {}), cfg.get("bad", {})
    t, p, s = r.get("temp_max_c"), r.get("precip_mm"), r.get("sunshine_h")
    if t is None:
        return 0
    if t >= b.get("temp_max_min_c", 22) and (p or 0) <= b.get("precip_max_mm", 2) \
            and (s or 0) >= b.get("sunshine_min_h", 6):
        return 1
    if t < z.get("temp_max_below_c", 16) or (p or 0) >= z.get("precip_min_mm", 5):
        return -1
    return 0


def signals(town, rows, nights, today):
    """Sygnał pogody dla nocy za 1..max_lead_days dni z najnowszej prognozy: średnia klasy dnia
    przyjazdu i dnia następnego (+ dopłata za dzień plażowy, - za brzydki)."""
    cfg = town.get("weather", {})
    max_lead = cfg.get("max_lead_days", 7)
    latest = {}
    for r in rows:
        if r["town"] != town["id"]:
            continue
        fd = r["forecast_date"]
        if fd not in latest or r["snapshot"] > latest[fd]["snapshot"]:
            latest[fd] = r
    out = {}
    for d in nights:
        lead = (d - today).days
        if not 1 <= lead <= max_lead or d not in latest or (d + timedelta(days=1)) not in latest:
            continue
        a, b = latest[d], latest[d + timedelta(days=1)]
        score = (classify(a, cfg) + classify(b, cfg)) / 2
        if score > 0:
            x = cfg.get("beach", {}).get("pct", 0.04) * score
            label = "Prognoza: pogoda plażowa"
        elif score < 0:
            x = cfg.get("bad", {}).get("pct", -0.04) * -score
            label = "Prognoza: chłodno lub deszczowo"
        else:
            continue
        if abs(x) >= 0.01:
            txt = (f"Prognoza z {a['snapshot']} na {d.isoformat()} i dzień później: maks. {a['temp_max_c']:.0f}° "
                   f"i {b['temp_max_c']:.0f}°C, opady {a['precip_mm'] or 0:.0f} i {b['precip_mm'] or 0:.0f} mm "
                   f"({lead} dni przed przyjazdem)")
            out[d] = [("pogoda", label, round(x, 4), txt)]
    return out
