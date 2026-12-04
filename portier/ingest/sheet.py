"""Import starego arkusza Google „mikroKlimat - Monitoring konkurencji” (Apps Script + Xotelo).

Wejście: plik .xlsx pobrany z Arkuszy (Plik > Pobierz > Microsoft Excel) albo folder
z plikami CSV nazwanymi jak zakładki (Ceny_dzienne.csv, Wolne_pokoje.csv, ...).
Ten plik zawiera dane prywatne właściciela, więc trzymamy go w folderze danych
(PORTIER_DATA/raw), nigdy w publicznym repozytorium.

Co wiemy z kodu xotelo_monitor.gs:
- Ceny_dzienne: zapytanie 4 osoby / 1 jednostka, jeden wiersz na portal (TAK) albo jeden wiersz NIE.
- Wolne_pokoje: sonda jednostek, liczba_osob = 4 x liczba_pokoi, jeden wiersz na zapytanie.
- Ceny_LOS: 4 osoby / 1 jednostka, różne długości pobytu od kotwicy, jeden wiersz na portal.
- Oblozenie_rynek: 2 osoby / 1 jednostka, wszystkie obiekty w promieniu, tylko TAK/NIE.
"""
import csv
import glob
import os
from collections import OrderedDict
from datetime import date, datetime

TABS = ["Hotele", "Ceny_dzienne", "Wolne_pokoje", "Ceny_LOS", "Oblozenie_rynek",
        "Radius_konkurenci", "Pogoda", "Kalendarz_miesieczny"]


# ---------------------------------------------------------------- wczytanie
def load_tabs(path):
    if os.path.isdir(path):
        out = {}
        for p in glob.glob(os.path.join(path, "*.csv")):
            name = os.path.splitext(os.path.basename(p))[0]
            with open(p, encoding="utf-8-sig") as f:
                out[name] = list(csv.DictReader(f))
        return out
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    out = {}
    for ws in wb.worksheets:
        if ws.title not in TABS:
            continue
        it = ws.iter_rows(values_only=True)
        head = [str(h).strip() if h is not None else "" for h in next(it, [])]
        out[ws.title] = [dict(zip(head, r)) for r in it if any(v not in (None, "") for v in r)]
    return out


# ---------------------------------------------------------------- konwersje
def num(v, cast=float):
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return cast(v)
    try:
        return cast(float(str(v).strip().replace("\xa0", "").replace(" ", "").replace(",", ".")))
    except ValueError:
        return None


def ts(v):
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day)
    s = str(v or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def day(v):
    t = ts(v)
    return t.date() if t else None


def avail(v):
    s = str(v or "").strip().upper()
    return "ok" if s in ("TAK", "DOSTEPNY") else "empty" if s in ("NIE", "NIEDOSTEPNY") else None


# ---------------------------------------------------------------- zakładki
def _grouped_prices(rows, client_id, origin, adults, nights_col=None, ref_col=None):
    """Zakładki z jednym wierszem na portal: łączymy w jedno zapytanie (najlepsza cena)."""
    groups = OrderedDict()
    for r in rows:
        t, ci, co = ts(r.get("data_pobrania")), day(r.get("check_in")), day(r.get("check_out"))
        st = avail(r.get("dostepnosc"))
        if not (t and ci and co and st and r.get("hotel_key")):
            continue  # wiersze przykładowe, nagłówki pośrednie
        k = (t, str(r["hotel_key"]), ci, co, str(r.get(ref_col) or ""))
        g = groups.setdefault(k, {"st": "empty", "offers": {}, "fx": num(r.get("kurs_eur_pln")),
                                  "nights": num(r.get(nights_col), int) if nights_col else None})
        price = num(r.get("cena_eur_noc"))
        if st == "ok":
            g["st"] = "ok"
            if price is not None:
                name = str(r.get("zrodlo_OTA") or "?").replace("|", "/").replace("=", "-")
                g["offers"][name] = min(price, g["offers"].get(name, price))
    out = []
    for (t, key, ci, co, ref), g in groups.items():
        offers = g["offers"]
        out.append(dict(client_id=client_id, origin=origin, observed_at=t, hotel_key=key,
                        check_in=ci, nights=g["nights"] or (co - ci).days, adults=adults, rooms=1,
                        status=g["st"], price_eur=min(offers.values()) if offers else None,
                        n_offers=len(offers),
                        offers="|".join(f"{n}={p:g}" for n, p in sorted(offers.items())) or None,
                        fx_eur_pln=g["fx"], err=None, ref=ref or None))
    return out


def rate_rows(tabs, client_id):
    rows = []
    rows += _grouped_prices(tabs.get("Ceny_dzienne", []), client_id, "sheet_ceny_dzienne", 4,
                            ref_col="okno_id")
    rows += _grouped_prices(tabs.get("Ceny_LOS", []), client_id, "sheet_ceny_los", 4,
                            nights_col="los_nocy", ref_col="kotwica_id")
    for r in tabs.get("Wolne_pokoje", []):
        t, ci, co, st = ts(r.get("data_pobrania")), day(r.get("check_in")), day(r.get("check_out")), \
            avail(r.get("dostepnosc"))
        if not (t and ci and co and st):
            continue
        p = num(r.get("cena_eur_pokoj_noc"))
        rows.append(dict(client_id=client_id, origin="sheet_wolne_pokoje", observed_at=t,
                         hotel_key=str(r["hotel_key"]), check_in=ci, nights=(co - ci).days,
                         adults=num(r.get("liczba_osob"), int), rooms=num(r.get("liczba_pokoi"), int),
                         status=st, price_eur=p, n_offers=None, offers=None,
                         fx_eur_pln=num(r.get("kurs_eur_pln")), err=None, ref=r.get("okno_id") or None))
    for r in tabs.get("Oblozenie_rynek", []):
        t, ci, co, st = ts(r.get("data_pobrania")), day(r.get("check_in")), day(r.get("check_out")), \
            avail(r.get("dostepnosc"))
        if not (t and ci and co and st):
            continue
        rows.append(dict(client_id=client_id, origin="sheet_oblozenie_rynek", observed_at=t,
                         hotel_key=str(r["hotel_key"]), check_in=ci, nights=(co - ci).days, adults=2,
                         rooms=1, status=st, price_eur=None, n_offers=None, offers=None,
                         fx_eur_pln=None, err=None, ref=r.get("okno_id") or None))
    return rows


def property_rows(tabs, client_id):
    out = []
    for r in tabs.get("Hotele", []):
        if not r.get("hotel_key"):
            continue
        role = {"wlasny": "own", "konkurent": "competitor"}.get(str(r.get("rola") or "").strip(), "competitor")
        out.append(dict(client_id=client_id, hotel_key=str(r["hotel_key"]), name=r.get("nazwa"), role=role,
                        capacity_units=num(r.get("pojemnosc_deklarowana"), int), source="sheet_hotele"))
    seen = set()
    for r in tabs.get("Radius_konkurenci", []):
        k = str(r.get("hotel_key") or "")
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(dict(client_id=client_id, hotel_key=k, name=r.get("nazwa"), role="market",
                        distance_km=num(r.get("dystans_km")), rating=num(r.get("ocena")),
                        n_reviews=num(r.get("liczba_opinii"), int), kind=r.get("typ_obiektu"),
                        source="sheet_radius"))
    return out


def weather_rows(tabs, client_id):
    out = []
    for r in tabs.get("Pogoda", []):
        t, d = ts(r.get("data_pobrania")), day(r.get("data_prognozy"))
        if not (t and d):
            continue
        out.append(dict(client_id=client_id, origin="sheet_pogoda", observed_at=t, forecast_date=d,
                        lead_days=num(r.get("dni_do_prognozy"), int), temp_max_c=num(r.get("temp_max_c")),
                        temp_min_c=num(r.get("temp_min_c")),
                        precip_mm=num(r.get("opady_mm", r.get("opadny_nm"))),
                        wind_max_kmh=num(r.get("wiatr_max_kmh")), wmo_code=num(r.get("kod_wmo"), int),
                        description=r.get("opis_pogody")))
    return out


def demand_rows(tabs, client_id):
    out = []
    for r in tabs.get("Kalendarz_miesieczny", []):
        t, d = ts(r.get("data_pobrania")), day(r.get("data_dnia"))
        if not (t and d):
            continue
        out.append(dict(client_id=client_id, origin="sheet_kalendarz", observed_at=t,
                        hotel_key=str(r.get("hotel_key")), method=r.get("metoda"), day=d,
                        label=r.get("klasyfikacja_lub_dostepnosc"), price_eur=num(r.get("cena_eur"))))
    return out
