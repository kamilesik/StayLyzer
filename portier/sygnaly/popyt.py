"""Złożenie sygnałów popytu z magazynu dla silnika cen.

demand(con, town, nights, today, toggles) -> ({noc ISO: [(klucz, etykieta, pct, uzasadnienie)]}, wydarzenia)
gdzie wydarzenia = [(od, do, pct, nazwa)] dla cennika i wykresu. Gdy w magazynie nie ma kalendarza,
zwraca (None, None) i silnik zostaje przy liście EVENTS_2027.

toggles: słownik z clients/<id>.yml (pricing.signals): events (kalendarz i wydarzenia), weather.
Sygnały obserwowane (Google Trends, GUS) dostają pct 0: są w raporcie, nie zmieniają ceny,
dopóki nie włączymy ich w konfiguracji klienta (observed=false).
"""
from portier.sygnaly import kalendarz, pogoda

OBSERVED = {"trends", "gus"}


def _rows(con, table, where="", params=None):
    cur = con.execute(f"SELECT * FROM {table} {where}", params or [])
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def demand(con, town, nights, today, toggles=None):
    toggles = toggles or {}
    cal = _rows(con, "kalendarz")
    if not cal:
        return None, None
    out = {}

    def add(sig):
        for d, ss in sig.items():
            out.setdefault(d.isoformat(), []).extend(ss)

    cal_sig = kalendarz.signals(town, cal, nights)
    if toggles.get("events", True):
        add(cal_sig)
    if toggles.get("weather", True):
        add(pogoda.signals(town, _rows(con, "pogoda", "WHERE town = ?", [town["id"]]), nights, today))
    for mod_name in ("trends", "gus"):
        try:
            mod = __import__(f"portier.sygnaly.{mod_name}", fromlist=["signals"])
        except ModuleNotFoundError:
            continue
        if not toggles.get(mod_name, True) or not hasattr(mod, "engine_signals"):
            continue
        observed = toggles.get(f"{mod_name}_observed", True)
        for d, ss in mod.engine_signals(con, town, nights, today).items():
            out.setdefault(d.isoformat(), []).extend(
                (k, l + (" (obserwowany)" if observed else ""), 0.0 if observed else p, t) for k, l, p, t in ss)
    return out, kalendarz.events_list(town, cal_sig)
