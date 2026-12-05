"""Sprawdzenie: czy Google Trends wyprzedza noclegi wg GUS (krok 8 planu).

  python -m portier sprawdz --miejsce jastarnia [--data DIR]

Porównuje miesięczną sumę wyszukiwań noclegowych (Trends, PL, jedna skala) z noclegami
udzielonymi w regionie (GUS, miesięcznie) z przesunięciem 0, 1 i 2 miesiące. Liczymy korelację
zmian r/r (usuwa sezonowość, którą oba szeregi mają oczywistą) i podajemy liczbę miesięcy (n).
Wniosek: sygnał Trends ma sens, gdy korelacja zmian r/r przy przesunięciu >= 1 miesiąc jest
wyraźna (r >= 0,5 przy n >= 24). Decyzję o włączeniu podejmuje właściciel.
"""
import statistics

from portier import warehouse
from portier.sygnaly import gus, miejsce, trends


def _rows(con, table, town):
    cur = con.execute(f"SELECT * FROM {table} WHERE town = ?", [town])
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def monthly_trends(rows, terms):
    s = trends.scaled(rows)
    acc = {}
    for (t, p), v in s.items():
        if t in terms:
            d = trends._d(p)
            acc.setdefault((d.year, d.month), []).append(v)
    return {k: statistics.mean(v) for k, v in acc.items() if len(v) >= 2}


def yoy_series(m):
    return {(y, mo): v / m[(y - 1, mo)] - 1 for (y, mo), v in m.items() if m.get((y - 1, mo))}


def shift(ym, k):
    y, m = ym
    m += k
    while m > 12:
        y, m = y + 1, m - 12
    return y, m


def corr(a, b):
    if len(a) < 3 or statistics.pstdev(a) == 0 or statistics.pstdev(b) == 0:
        return None
    return statistics.correlation(a, b)


def check(con, town):
    tr = _rows(con, "trends_raw", town["id"])
    gs = _rows(con, "gus", town["id"])
    if not tr or not gs:
        return None, ["Brak danych: potrzebne pobrania Trends (5 lat) i GUS (miesięcznie)."]
    usable = {t for g, t in trends.usable_terms(tr) if g == "PL"}
    terms = [t for t in town["trends"]["groups"]["nocleg"]["terms"] if t in usable] or [town["trends"]["anchor"]]
    t_yoy = yoy_series(monthly_trends(tr, set(terms)))
    g_yoy = yoy_series(gus.monthly_nights(gs))
    out, best = [f"Frazy Trends: {', '.join(terms)}"], None
    for lag in (0, 1, 2):
        pairs = [(t_yoy[k], g_yoy[shift(k, lag)]) for k in t_yoy if shift(k, lag) in g_yoy]
        r = corr([p[0] for p in pairs], [p[1] for p in pairs])
        out.append(f"Trends wyprzedza GUS o {lag} mies.: korelacja zmian r/r "
                   f"{'brak' if r is None else f'{r:.2f}'} (n={len(pairs)} miesięcy)")
        if r is not None and lag >= 1 and len(pairs) >= 24 and (best is None or r > best[1]):
            best = (lag, r, len(pairs))
    if best and best[1] >= 0.5:
        out.append(f"Wniosek: wyraźny związek (r={best[1]:.2f}, wyprzedzenie {best[0]} mies.). "
                   "Można rozważyć włączenie sygnału Trends z małą wagą.")
    else:
        out.append("Wniosek: brak wyraźnego związku na razie; sygnał Trends zostaje obserwowany.")
    return best, out


def main(town_name, data=None):
    town = miejsce.load(town_name)
    _, lines = check(warehouse.connect(data), town)
    print("\n".join(lines))
