"""Kalendarz dni wolnych: święta i ferie szkolne (OpenHolidays API) + długie weekendy + wydarzenia.

Tabela `kalendarz`: jeden wiersz na kraj, dzień i rodzaj (public | school | long_weekend), z udziałem
ludności kraju, która ma ten dzień wolny (0..1). Ferie zależne od regionu (land, województwo) ważymy
liczbą mieszkańców regionu.

Sygnał dla nocy d (pobyt z d na d+1):
- długi weekend: noce od dnia przed pierwszym wolnym dniem do dnia przed ostatnim
  (majówka 1–3 maja 2027 -> noce 30.04–2.05), dopłata z pliku miejscowości x udział gości z kraju;
- ferie i wakacje: dopłata x (udział wolnych dnia d+1 - średni udział w tym miesiącu), tylko dodatnia,
  czyli wyróżnia dni wolniejsze niż typowy dzień tego samego miesiąca (koniec czerwca, początek września);
- wydarzenia lokalne z pliku miejscowości.
"""
import statistics
from datetime import date, datetime, timedelta

from portier.sygnaly import siec

API = "https://openholidaysapi.org"

TABLES = {
    "kalendarz": [
        ("origin", "VARCHAR", "openholidays | reczne | wyliczone"),
        ("observed_at", "TIMESTAMP", "kiedy pobrano"),
        ("country", "VARCHAR", "PL, DE, CZ"),
        ("day", "DATE", "dzień"),
        ("kind", "VARCHAR", "public | school | long_weekend"),
        ("name", "VARCHAR", "nazwa święta lub ferii"),
        ("share", "DOUBLE", "udział mieszkańców kraju, którzy mają ten dzień wolny (0..1)"),
        ("regions", "VARCHAR", "kody regionów, gdy nie cały kraj"),
    ],
}

# Ludność regionów w mln (GUS i Destatis, 2023, w przybliżeniu): wagi ferii zależnych od regionu.
POPULATION = {
    "DE": {"BW": 11.28, "BY": 13.37, "BE": 3.76, "BB": 2.57, "HB": 0.68, "HH": 1.89, "HE": 6.39, "MV": 1.63,
           "NI": 8.14, "NW": 18.14, "RP": 4.16, "SL": 0.99, "SN": 4.09, "ST": 2.19, "SH": 2.95, "TH": 2.13},
    "PL": {"DS": 2.87, "KP": 1.99, "LU": 2.03, "LB": 0.97, "LD": 2.38, "MA": 3.43, "MZ": 5.51, "OP": 0.95,
           "PK": 2.08, "PD": 1.15, "PM": 2.36, "SL": 4.35, "SK": 1.18, "WN": 1.37, "WP": 3.49, "ZP": 1.64},
}
PL_NUM = {"02": "DS", "04": "KP", "06": "LU", "08": "LB", "10": "LD", "12": "MA", "14": "MZ", "16": "OP",
          "18": "PK", "20": "PD", "22": "PM", "24": "SL", "26": "SK", "28": "WN", "30": "WP", "32": "ZP"}


LANG = {"CZ": "CS"}   # kod języka dla kraju, gdy inny niż kod kraju


def _name(item, lang):
    lang = LANG.get(lang, lang)
    names = item.get("name") or []
    for n in names:
        if n.get("language", "").upper() == lang:
            return n.get("text")
    return names[0].get("text") if names else ""


def _region(code):
    """'DE-BE' -> 'BE', 'PL-22' -> 'PM', 'PL-PM' -> 'PM'."""
    c = (code or "").split("-", 1)[-1].upper()
    return PL_NUM.get(c, c)


def region_share(country, regions):
    pop = POPULATION.get(country)
    regions = {_region(r) for r in regions}
    if not pop:
        return None  # nieznane wagi: udział liczymy później z liczby regionów, jeśli trzeba
    known = [r for r in regions if r in pop]
    return min(1.0, sum(pop[r] for r in known) / sum(pop.values())) if known else 0.0


def _days(a, b):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)


def parse(items, country, kind, now):
    """Odpowiedź OpenHolidays -> wiersze dzienne (przed złączeniem regionów)."""
    out = []
    for it in items:
        a, b = date.fromisoformat(it["startDate"]), date.fromisoformat(it["endDate"])
        nationwide = it.get("nationwide", not it.get("subdivisions"))
        regions = [s.get("code") or s.get("shortName") for s in it.get("subdivisions") or []]
        share = 1.0 if nationwide else region_share(country, regions)
        if share is None:
            share = 0.0
        for d in _days(a, b):
            out.append({"origin": "openholidays", "observed_at": now, "country": country, "day": d, "kind": kind,
                        "name": _name(it, country), "share": share,
                        "regions": "" if nationwide else ",".join(sorted(_region(r) for r in regions))})
    return out


def combine(rows):
    """Jeden wiersz na (kraj, dzień, rodzaj): udziały różnych regionów sumujemy (bez powtórzeń regionów)."""
    acc = {}
    for r in rows:
        k = (r["country"], r["day"], r["kind"])
        a = acc.setdefault(k, dict(r, names=set(), regs=set(), nation=False))
        a["names"].add(r["name"])
        if r["regions"]:
            a["regs"].update(r["regions"].split(","))
        else:
            a["nation"] = True
        a["origin"] = r["origin"] if a["origin"] == r["origin"] else "openholidays+reczne"
    out = []
    for (c, d, kind), a in acc.items():
        share = 1.0 if a["nation"] else (region_share(c, a["regs"]) or 0.0)
        out.append({"origin": a["origin"], "observed_at": a["observed_at"], "country": c, "day": d, "kind": kind,
                    "name": " / ".join(sorted(n for n in a["names"] if n)), "share": round(share, 4),
                    "regions": "" if a["nation"] else ",".join(sorted(a["regs"]))})
    return sorted(out, key=lambda r: (r["country"], r["day"], r["kind"]))


def long_weekends(public_rows, country, now):
    """Długie weekendy z ogólnokrajowych świąt: ciągi dni wolnych (weekend + święto) długości >= 3,
    z jednym dniem pomostowym między świętem a weekendem (czwartek ze świętem -> piątek wolny)."""
    hol = {r["day"]: r["name"] for r in public_rows if r["country"] == country and r["share"] >= 1.0}
    if not hol:
        return []
    start, end = min(hol) - timedelta(days=7), max(hol) + timedelta(days=7)
    free = {d for d in _days(start, end) if d.weekday() >= 5 or d in hol}
    for d in _days(start, end):  # dzień pomostowy: pojedynczy dzień roboczy między dwoma wolnymi
        if d not in free and (d - timedelta(days=1)) in free and (d + timedelta(days=1)) in free \
                and ((d - timedelta(days=1)) in hol or (d + timedelta(days=1)) in hol):
            free.add(d)
    out, run = [], []
    for d in _days(start, end + timedelta(days=1)):
        if d in free:
            run.append(d)
            continue
        if len(run) >= 3 and any(x in hol for x in run):
            name = next(hol[x] for x in run if x in hol)
            out += [{"origin": "wyliczone", "observed_at": now, "country": country, "day": x, "kind": "long_weekend",
                     "name": name, "share": 1.0, "regions": ""} for x in run]
        run = []
    return out


def manual_rows(town, now):
    out = []
    for m in town.get("calendar", {}).get("manual_school_holidays", []) or []:
        a, b = (x if isinstance(x, date) else date.fromisoformat(str(x)) for x in (m["from"], m["to"]))
        out += [{"origin": "reczne", "observed_at": now, "country": m["country"], "day": d, "kind": "school",
                 "name": m.get("name", ""), "share": 1.0, "regions": ""} for d in _days(a, b)]
    return out


def fetch(country, kind, year_from, year_to, get=siec.get_json):
    path = "PublicHolidays" if kind == "public" else "SchoolHolidays"
    items = []
    for y in range(year_from, year_to + 1):   # API przyjmuje najwyżej 3 lata naraz; bierzemy po roku
        items += get(f"{API}/{path}", {"countryIsoCode": country, "languageIsoCode": LANG.get(country, country),
                                       "validFrom": f"{y}-01-01", "validTo": f"{y}-12-31"},
                     headers={"Accept": "text/json"})
    return items


def collect(town, data, today, proba=False, get=siec.get_json):
    now = datetime.now().replace(microsecond=0)
    rows = []
    for c in town.get("calendar", {}).get("countries", [town["country"]]):
        pub = parse(fetch(c, "public", today.year, today.year + 2, get), c, "public", now)
        sch = parse(fetch(c, "school", today.year, today.year + 2, get), c, "school", now)
        pub = combine(pub)
        rows += pub + sch + long_weekends(pub, c, now)
    rows = combine(rows + manual_rows(town, now))
    return [("kalendarz", "openholidays", rows, None)]


def summary(rows):
    """Krótki opis do próby (--proba): liczby wierszy i okresy w przyszłym roku."""
    out, seen = [], {}
    for r in rows:
        seen.setdefault((r["country"], r["kind"]), []).append(r)
    for (c, kind), rr in sorted(seen.items()):
        out.append(f"{c} {kind}: {len(rr)} dni, {min(r['day'] for r in rr)} .. {max(r['day'] for r in rr)}")
    y = date.today().year + 1
    for c, kind in [("PL", "long_weekend"), ("PL", "school"), ("DE", "school"), ("CZ", "school")]:
        per, prev = [], None
        for r in sorted((r for r in seen.get((c, kind), []) if r["day"].year == y), key=lambda r: r["day"]):
            if prev and (r["day"] - prev["day"]).days == 1 and r["name"] == prev["name"]:
                per[-1][1] = r["day"]
            else:
                per.append([r["day"], r["day"], r["name"], r["share"]])
            prev = r
        out.append(f"{c} {kind} {y}: " + "; ".join(f"{a:%d.%m}-{b:%d.%m} {n} ({s:.0%})" for a, b, n, s in per[:25]))
    return out


# --- sygnał dla silnika -------------------------------------------------------------------------

def _d(x):
    return x if isinstance(x, date) else date.fromisoformat(str(x)[:10])


def signals(town, rows, nights):
    """{noc: [(klucz, etykieta, pct, uzasadnienie)]} dla listy nocy (date)."""
    cal = town.get("calendar", {})
    guests = town.get("guests", {})
    lw_pct = cal.get("long_weekend_pct", 0.10)
    named = cal.get("long_weekend_named", {}) or {}
    sh_pct = cal.get("school_holiday_pct", 0.08)
    by = {}
    for r in rows:
        by.setdefault((r["country"], r["kind"]), {})[_d(r["day"])] = r
    out = {d: [] for d in nights}

    # długie weekendy
    for c, w in guests.items():
        lw = by.get((c, "long_weekend"), {})
        if not w or not lw:
            continue
        for d in nights:
            nxt = d + timedelta(days=1)
            if nxt in lw:   # noc d należy do długiego weekendu, gdy dzień po niej jest dniem ciągu
                name = lw[nxt]["name"]
                rule = next((v for k, v in named.items() if k.lower() in name.lower()), lw_pct)
                pct = rule.get("pct", lw_pct) if isinstance(rule, dict) else rule
                name = rule.get("name", name) if isinstance(rule, dict) else name
                x = pct * w
                if abs(x) >= 0.01:
                    who = "" if w >= 0.999 else f" (goście z {c}: {w * 100:.0f}%)"
                    out[d].append(("dni_wolne", f"Długi weekend: {name}", round(x, 4),
                                   f"{name}: ciąg dni wolnych w {c}, więcej rezerwacji krótkich pobytów{who}"))

    # ferie i wakacje względem typowego dnia w miesiącu
    for c, w in guests.items():
        sch = by.get((c, "school"), {})
        if not w or not sch:
            continue
        share = {d: sch[d + timedelta(days=1)]["share"] if (d + timedelta(days=1)) in sch else 0.0 for d in nights}
        month_mean = {}
        for d, v in share.items():
            month_mean.setdefault(d.month, []).append(v)
        month_mean = {m: statistics.mean(v) for m, v in month_mean.items()}
        for d in nights:
            diff = share[d] - month_mean[d.month]
            x = sh_pct * w * diff
            if x >= 0.01:
                name = sch[d + timedelta(days=1)]["name"] or "ferie szkolne"
                out[d].append(("dni_wolne", name, round(x, 4),
                               f"{name}: wolne ma {share[d] * 100:.0f}% uczniów ({c}), "
                               f"w tym miesiącu średnio {month_mean[d.month] * 100:.0f}%"))

    # wydarzenia lokalne
    for ev in town.get("events", []) or []:
        a, b = _d(ev["from"]), _d(ev["to"])
        for d in nights:
            if a <= d <= b:
                note = f" ({ev['note']})" if ev.get("note") else ""
                out[d].append(("wydarzenie", ev["name"], ev["pct"], f"{ev['name']}: wyższy popyt na noclegi{note}"))
    return {d: v for d, v in out.items() if v}


def events_list(town, sig):
    """Okresy wydarzeń i długich weekendów do cennika: [(od, do, pct, nazwa)] (format jak EVENTS_2027)."""
    days = sorted(d for d, v in sig.items() if any(s[0] in ("wydarzenie",) or s[1].startswith("Długi weekend")
                                                   for s in v))
    out = []
    for d in days:
        s = next(s for s in sig[d] if s[0] == "wydarzenie" or s[1].startswith("Długi weekend"))
        name = s[1].replace("Długi weekend: ", "")
        if out and out[-1][3] == name and (d - date.fromisoformat(out[-1][1])).days == 1:
            out[-1] = (out[-1][0], d.isoformat(), out[-1][2], name)
        else:
            out.append((d.isoformat(), d.isoformat(), s[2], name))
    return out
