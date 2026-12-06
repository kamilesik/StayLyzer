"""GUS, Bank Danych Lokalnych (BDL): ruch turystyczny w regionie (miesięcznie) i w gminie (rocznie).

Dane są sprzed miesięcy, więc nie zmieniają codziennych cen. Służą jako tło rynku i do sprawdzenia,
czy Google Trends wyprzedza noclegi (portier.sygnaly.sprawdz).

API: https://bdl.stat.gov.pl/api/v1, bez klucza (limit 100 zapytań na 15 minut); klucz z rejestracji
w zmiennej BDL_API_KEY podnosi limity. Zmienne wyszukujemy po tematach turystyki (K18), więc ten sam
kod działa dla każdej gminy z pliku miejscowości.

Tabela `gus`: jedna wartość = jednostka x zmienna x rok (x miesiąc dla danych miesięcznych).
"""
import os
import re
import statistics
import time
from datetime import datetime

from portier.sygnaly import siec

API = "https://bdl.stat.gov.pl/api/v1"
TOURISM = "K18"
MONTHLY_SUBJECT = "P2882"    # Wykorzystanie turystycznych obiektów noclegowych według miesięcy (regiony)
KEYWORDS = ("nocleg", "korzystaj", "obiekt", "miejsc", "wykorzyst", "pokoj", "turyś", "turys")
LEVELS = {"region": 3, "powiat": 5, "gmina": 6}   # poziomy jednostek BDL
SUBJECT_KEEP = ("obiekty noclegowe", "wykorzystani", "turyści", "hotele")
SUBJECT_SKIP = ("niepełnospraw", "gastronom", "konferenc", "sportowo")
MONTHS = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec", "sierpień", "wrzesień",
          "październik", "listopad", "grudzień"]

TABLES = {
    "gus": [
        ("origin", "VARCHAR", "bdl"),
        ("observed_at", "TIMESTAMP", "kiedy pobrano"),
        ("town", "VARCHAR", "id miejscowości, dla której pobrano"),
        ("scope", "VARCHAR", "region | powiat | gmina"),
        ("unit_id", "VARCHAR", "identyfikator jednostki BDL"),
        ("unit_name", "VARCHAR", ""),
        ("subject_id", "VARCHAR", "podgrupa BDL (P...)"),
        ("var_id", "VARCHAR", "zmienna BDL"),
        ("var_name", "VARCHAR", "opis zmiennej (wymiary n1 / n2 / n3)"),
        ("measure", "VARCHAR", "jednostka miary"),
        ("year", "INTEGER", ""),
        ("month_no", "INTEGER", "miesiąc 1..12 dla danych miesięcznych"),
        ("value", "DOUBLE", ""),
    ],
}


class Bdl:
    def __init__(self, get=siec.get_json, pause=0.8):
        self.get, self.pause = get, pause
        key = os.environ.get("BDL_API_KEY")
        self.headers = {"X-ClientId": key} if key else {}
        self.calls = 0

    def __call__(self, path, **params):
        params = dict(params, format="json", lang="pl")
        out, page = [], 0
        while True:
            js = self.get(f"{API}{path}", dict(params, **{"page": page, "page-size": 100}), headers=self.headers)
            self.calls += 1
            if self.pause:
                time.sleep(self.pause)
            res = js.get("results", [])
            if isinstance(res, dict):
                return res
            out += res
            total = js.get("totalRecords", len(out))
            if len(out) >= total or not res:
                return out
            page += 1


def month_of(name):
    low = (name or "").lower()
    for i, m in enumerate(MONTHS):
        if re.search(rf"\b{m}\b", low):
            return i + 1
    return None


def var_label(v):
    return " / ".join(str(v.get(k)) for k in ("n1", "n2", "n3", "n4", "n5") if v.get(k))


def find_unit(bdl, name, level):
    """Jednostka, której ostatnie słowo nazwy to dokładnie `name` (POMORSKIE, a nie ZACHODNIOPOMORSKIE)."""
    res = bdl("/units/search", name=name, level=level)
    exact = [u for u in res if u["name"].split()[-1].lower() == name.split()[-1].lower()]
    return (exact or res or [None])[0]


def tourism_subjects(bdl):
    """Podgrupy (P...) w temacie turystyki K18: [(id, nazwa, poziomy)]."""
    out = []
    for g in bdl("/subjects", **{"parent-id": TOURISM}):
        for p in bdl("/subjects", **{"parent-id": g["id"]}):
            out.append((p["id"], p.get("name", ""), p.get("levels", [])))
    return out


def variables(bdl, subject_id):
    return [v for v in bdl("/variables", **{"subject-id": subject_id})
            if any(k in var_label(v).lower() for k in KEYWORDS)]


def data_by_unit(bdl, unit_id, var_ids):
    rows = []
    for i in range(0, len(var_ids), 40):
        chunk = var_ids[i:i + 40]
        res = bdl(f"/data/by-unit/{unit_id}", **{"var-id": chunk})
        rows += res if isinstance(res, list) else res.get("results", [])
    return rows


def collect(town, data, today, proba=False, get=siec.get_json, pause=0.8):
    bdl = Bdl(get, pause=0 if proba else pause)
    g = town.get("gus", {})
    now = datetime.now().replace(microsecond=0)
    units = {}
    region_name = g.get("region", {}).get("name", "")
    for lvl in (3, 2):   # region NUTS 2 (od 2018 r. poziom 3), awaryjnie województwo
        u = find_unit(bdl, region_name.upper(), lvl)
        if u:
            units["region"] = u
            break
    if g.get("gmina"):
        u = find_unit(bdl, g["gmina"]["name"], 6)
        if u:
            units["gmina"] = u
    if g.get("powiat"):
        u = find_unit(bdl, g["powiat"]["name"], 5)
        if u:
            units["powiat"] = u
    annual = [s for s in tourism_subjects(bdl) if s[0] != MONTHLY_SUBJECT
              and any(k in s[1].lower() for k in SUBJECT_KEEP) and not any(k in s[1].lower() for k in SUBJECT_SKIP)]
    if proba:
        print("   gus, podgrupy turystyki: " + "; ".join(f"{i} {n} {lv}" for i, n, lv in annual), flush=True)
        annual = [s for s in annual if 6 in s[2]][:2]
    subjects = [(MONTHLY_SUBJECT, "miesięczne", [])] + annual
    rows = []
    for sid, sname, levels in subjects:
        vs = variables(bdl, sid)
        if proba:
            print(f"   gus, {sid} {sname}: {len(vs)} zmiennych, np. " + "; ".join(var_label(v) for v in vs[:3]), flush=True)
            vs = vs[:5]
        if not vs:
            continue
        meta = {str(v["id"]): v for v in vs}
        scopes = ["region"] if sid == MONTHLY_SUBJECT else [sc for sc, lv in LEVELS.items() if lv in levels]
        for scope in scopes:
            u = units.get(scope)
            if not u:
                continue
            for r in data_by_unit(bdl, u["id"], list(meta)):
                v = meta.get(str(r.get("id")))
                if not v:
                    continue
                label = var_label(v)
                for x in r.get("values", []):
                    if x.get("val") is None:
                        continue
                    rows.append({"origin": "bdl", "observed_at": now, "town": town["id"], "scope": scope,
                                 "unit_id": u["id"], "unit_name": u["name"], "subject_id": sid,
                                 "var_id": str(v["id"]), "var_name": label, "measure": v.get("measureUnitName", ""),
                                 "year": int(x["year"]),
                                 "month_no": month_of(label) if sid == MONTHLY_SUBJECT else None, "value": float(x["val"])})
    print(f"   gus: {bdl.calls} zapytań do BDL; jednostki: "
          + ", ".join(f"{k}={u['name']} ({u['id']})" for k, u in units.items()), flush=True)
    if not rows:
        raise RuntimeError("BDL: brak danych (sprawdź nazwy jednostek w pliku miejscowości)")
    return [("gus", "bdl", rows, None)]


def summary(rows):
    out = []
    by = {}
    for r in rows:
        by.setdefault((r["scope"], r["unit_name"], r["subject_id"]), []).append(r)
    for (sc, un, sid), rr in sorted(by.items()):
        yrs = sorted({r["year"] for r in rr})
        out.append(f"{sc} {un} {sid}: {len({r['var_id'] for r in rr})} zmiennych, lata {yrs[0]}..{yrs[-1]}, "
                   f"{sum(1 for r in rr if r['month_no'])} wartości miesięcznych; np. {rr[0]['var_name']} "
                   f"{rr[0]['year']}: {rr[0]['value']}")
    return out


# --- noclegi miesięcznie i sygnał ---------------------------------------------------------------

def monthly_nights(rows):
    """{(rok, miesiąc): noclegi udzielone ogółem w regionie} z danych miesięcznych."""
    # tylko podgrupa miesięczna: w danych rocznych nazwy też mają miesiące („lipiec”, „styczeń-grudzień”)
    cand = [r for r in rows if r["scope"] == "region" and r["subject_id"] == MONTHLY_SUBJECT and r["month_no"]
            and "nocleg" in r["var_name"].lower()
            and "zagranic" not in r["var_name"].lower()]
    if not cand:
        return {}
    # zmienna z największą sumą = ogółem (pozostałe to podziały, np. typy obiektów)
    tot = {}
    for r in cand:
        base = re.sub(r"\b(" + "|".join(MONTHS) + r")\b", "", r["var_name"].lower())
        tot.setdefault(base, []).append(r)
    best = max(tot.values(), key=lambda rr: sum(r["value"] for r in rr))
    return {(r["year"], r["month_no"]): r["value"] for r in best}


def engine_signals(con, town, nights, today):
    """Sygnał obserwowany: noclegi w regionie r/r w trzech ostatnich miesiącach z danymi
    (dla nocy w najbliższych 60 dniach, do ±3%)."""
    cur = con.execute("SELECT * FROM gus WHERE town = ?", [town["id"]])
    cols = [c[0] for c in cur.description]
    m = monthly_nights([dict(zip(cols, r)) for r in cur.fetchall()])
    if not m:
        return {}
    last = sorted(m)[-3:]
    ratios = [m[(y, mo)] / m[(y - 1, mo)] for y, mo in last if m.get((y - 1, mo))]
    if not ratios:
        return {}
    r = statistics.mean(ratios)
    x = max(-0.03, min(0.03, 0.25 * (r - 1)))
    if abs(x) < 0.01:
        return {}
    y, mo = last[-1]
    txt = (f"Noclegi w regionie wg GUS: {(r - 1) * 100:+.0f}% r/r w trzech ostatnich miesiącach "
           f"(dane do {MONTHS[mo - 1]} {y})")
    return {d: [("gus", "Rynek wg GUS", round(x, 4), txt)] for d in nights if 0 <= (d - today).days <= 60}
