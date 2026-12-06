"""Silnik rekomendacji cen v1 (etap 1, tylko dane rynkowe z Xotelo).

Dla każdej nocy sezonu liczy cenę proponowaną = cena obecna x (1 + suma sygnałów x siła),
z ograniczeniem największej zmiany i zaokrągleniem. Każdy sygnał ma wartość w % i zdanie
uzasadnienia, więc raport może pokazać „dlaczego”.

Ważne założenia (wypisane też w raporcie):
- Cena obecna = cena mikroKlimatu na Booking.com dla 2 osób, za noc. Booking podaje cenę całego
  pobytu, więc cenę każdej nocy odtwarzamy z pobytów 7-nocnych (najmniejsze kwadraty z lekkim
  wygładzeniem). Dla nocy bez żadnej oferty bierzemy medianę miesiąca.
- „Brak oferty” nie znaczy „zajęte”. Sondę wolnych jednostek (1..8 naraz) czytamy jako sygnał
  pomocniczy, nie jako pewne obłożenie.
- Silnik nie zna jeszcze kalendarza wspólnika (wszystkich 9 apartamentów). Gdy dostaniemy iCal,
  sygnał „własne tempo” przejdzie na prawdziwe obłożenie.
"""
import statistics
from datetime import date, timedelta

import numpy as np

NORM_MIN_NOCY = 7   # min. wspólnych nocy w miesiącu do normy konkurenta w sygnale rynku
# Próg sygnału rynku. Ceny nocy odtwarzane z pobytów (nightly model) mają szum do ok. 5% przy brzegach
# miesiąca i obok weekendów, co daje fałszywe sygnały do ±2,6% (scenariusz S23). Próg 3% leży nad szumem.
PROG_RYNKU = 0.03
# Zamknięcie sprzedaży: tyle kolejnych dni przyjazdu znika u jednego obiektu w tym samym odczycie
# (rezerwacje znikają pojedynczo; dwa tygodnie naraz to zamknięcie albo zmiana kanału, scenariusz S10).
ZAMKNIECIE_NOCY = 14

PROFILES = {
    "lagodny": {"label": "Łagodny", "strength": 0.5, "max_change": 0.10, "alert_pct": 0.10, "alert_pln": 50},
    "zrownowazony": {"label": "Zrównoważony", "strength": 1.0, "max_change": 0.20, "alert_pct": 0.08, "alert_pln": 40},
    "agresywny": {"label": "Agresywny", "strength": 1.5, "max_change": 0.30, "alert_pct": 0.05, "alert_pln": 30},
}

# Kalendarz popytu 2027 (noce, których dotyczy dopłata). Źródła w dokumencie planu.
EVENTS_2027 = [
    ("2027-04-30", "2027-05-02", 0.15, "Majówka"),
    ("2027-05-26", "2027-05-29", 0.10, "Boże Ciało, długi weekend"),
    ("2027-06-25", "2027-06-26", 0.05, "Koniec roku szkolnego"),
    ("2027-07-30", "2027-07-31", 0.08, "Salt Wave Festival (termin 2027 do potwierdzenia)"),
    ("2027-08-13", "2027-08-14", 0.05, "Długi weekend sierpniowy"),
    ("2027-09-03", "2027-09-04", 0.05, "Pierwszy weekend września"),
]

SHOULDER = {4, 5, 6, 9, 10}           # miesiące, w których zależy nam na zapełnianiu luk
PEAK = (date(2027, 6, 26), date(2027, 8, 29))


def daterange(a, b):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)


BOOKING_RE = r"Booking\.com=([0-9.]+)"


def _as_of_end(as_of):
    """Koniec dnia „stan na” (włącznie) jako tekst znacznika czasu dla DuckDB albo None."""
    if as_of is None:
        return None
    d = as_of.date() if hasattr(as_of, "date") and callable(as_of.date) else as_of
    return (d + timedelta(days=1)).isoformat()


def source_sql(refs_like, daily=True, origins=None, as_of=None):
    """Warunek SQL wyboru odczytów: skąd (skany sezonu z filtrem refs_like i kolektor dzienny albo podana lista
    źródeł origins, np. dane arkusza w teście wstecznym) i do kiedy (as_of = stan na dzień, włącznie).
    Z as_of silnik widzi tylko to, co było znane tego dnia, więc nie podgląda przyszłości."""
    if origins:
        src = "origin IN (" + ", ".join("'" + o.replace("'", "''") + "'" for o in origins) + ")"
    else:
        src = f"(origin = 'monthscan' AND ({refs_like}))" + (" OR origin = 'staylyzer_daily'" if daily else "")
    end = _as_of_end(as_of)
    return f"({src})" + (f" AND observed_at < TIMESTAMP '{end}'" if end else "")


def latest(con, refs_like, daily=True, max_age_days=14, as_of=None, origins=None, first=False, ok_only=False):
    """Najnowsza obserwacja każdego zapytania: skany sezonu (monthscan, filtr refs_like) oraz,
    gdy daily=True, codzienny kolektor StayLyzer. Dzięki temu propozycja odświeża się codziennie.

    Zasady (audyt 2026-12-05):
    - cena = cena z Booking.com (pole offers), inne portale pomijamy; zapytanie z ofertą tylko na innym
      portalu liczymy jako brak oferty na Booking.com (Agoda podaje np. ceny za osobę);
    - odczyty z błędem API pomijamy (błąd to nie brak oferty);
    - odczyty starsze niż max_age_days od najnowszego odczytu w danych pomijamy;
    - dwa odczyty z tej samej chwili: wygrywa ten z ofertą (deterministycznie).
    as_of (data): stan na dzień, odczyty późniejsze są niewidoczne (test wsteczny).
    origins: lista źródeł zamiast skanów sezonu i kolektora (np. ['sheet_ceny_dzienne']).
    first=True: zamiast najnowszego PIERWSZY odczyt każdego zapytania, bez limitu wieku (stan wyjściowy,
    punkt odniesienia podaży).
    ok_only=True: ostatni odczyt Z OFERTĄ Booking.com każdego zapytania, bez limitu wieku (ostatnia znana
    cena nocy, która się wyprzedała).
    """
    src = source_sql(refs_like, daily, origins, as_of)
    if first or ok_only:
        max_age_days = None
    okf = f" AND status = 'ok' AND regexp_matches(coalesce(offers, ''), '{BOOKING_RE}')" if ok_only else ""
    age = "" if max_age_days is None else f"""
          AND observed_at >= (SELECT max(observed_at) FROM rate_obs WHERE {src}) - INTERVAL {int(max_age_days)} DAY"""
    return con.execute(f"""
        WITH b AS (
          SELECT hotel_key, check_in, nights, adults, rooms, status, ref, observed_at,
                 TRY_CAST(regexp_extract(coalesce(offers, ''), '{BOOKING_RE}', 1) AS DOUBLE) AS bk
          FROM rate_obs
          WHERE {src}
            AND status IN ('ok', 'empty'){okf}{age})
        SELECT hotel_key, check_in, nights, adults, rooms,
               CASE WHEN status = 'ok' AND bk IS NOT NULL THEN 'ok' ELSE 'empty' END AS status,
               CASE WHEN status = 'ok' THEN bk END AS price_eur, ref, observed_at
        FROM b
        QUALIFY row_number() OVER (PARTITION BY hotel_key, check_in, nights, adults, rooms
                                   ORDER BY observed_at {'ASC' if first else 'DESC'},
                                            (status = 'ok' AND bk IS NOT NULL) DESC,
                                            ref DESC NULLS LAST) = 1""").fetchall()


def ever_offered(con, refs_like, daily=True, as_of=None, origins=None):
    """Pary (obiekt, dzień przyjazdu), dla których Booking.com kiedykolwiek miał ofertę (dowolny pobyt).
    Potrzebne, żeby odróżnić „oferta zniknęła” (możliwa rezerwacja) od „sprzedaż nigdy nie była otwarta”."""
    src = source_sql(refs_like, daily, origins, as_of)
    return {(hk, ci) for hk, ci in con.execute(f"""
        SELECT DISTINCT hotel_key, check_in FROM rate_obs
        WHERE {src} AND status = 'ok'
          AND regexp_matches(coalesce(offers, ''), '{BOOKING_RE}')""").fetchall()}


def disappearances(con, refs_like, daily=True, as_of=None, origins=None):
    """{(obiekt, dzień przyjazdu): dzień odczytu, w którym oferta Booking.com zniknęła} dla dni, które miały
    ofertę (2 osoby, 1 jednostka, dowolny pobyt), a w późniejszym odczycie już jej nie mają.
    Służy do odróżnienia rezerwacji (noce znikają pojedynczo, w różne dni) od zamknięcia sprzedaży
    (wiele kolejnych dni przyjazdu znika w jednym odczycie)."""
    src = source_sql(refs_like, daily, origins, as_of)
    return {(hk, ci): gone for hk, ci, gone in con.execute(f"""
        WITH b AS (
          SELECT hotel_key, check_in, observed_at,
                 status = 'ok' AND regexp_matches(coalesce(offers, ''), '{BOOKING_RE}') AS ok
          FROM rate_obs
          WHERE {src} AND status IN ('ok', 'empty') AND adults = 2 AND rooms = 1),
        t AS (
          SELECT hotel_key, check_in, max(observed_at) FILTER (WHERE ok) AS last_ok,
                 max(observed_at) AS last_seen
          FROM b GROUP BY 1, 2)
        SELECT t.hotel_key, t.check_in, min(b.observed_at)::DATE
        FROM t JOIN b USING (hotel_key, check_in)
        WHERE t.last_ok IS NOT NULL AND b.observed_at > t.last_ok
        GROUP BY 1, 2""").fetchall()}


def closures(gone, min_days=None):
    """Dni przyjazdu uznane za zamknięcie sprzedaży: co najmniej min_days kolejnych dni przyjazdu jednego
    obiektu, których oferta zniknęła w tym samym dniu odczytu. Zwraca zbiór (obiekt, dzień przyjazdu)."""
    min_days = min_days or ZAMKNIECIE_NOCY
    groups = {}
    for (hk, ci), day in gone.items():
        groups.setdefault((hk, day), []).append(ci)
    out = set()
    for (hk, _), cis in groups.items():
        cis.sort()
        run = [cis[0]]
        for c in cis[1:] + [None]:
            if c is not None and (c - run[-1]).days == 1:
                run.append(c)
                continue
            if len(run) >= min_days:
                out.update((hk, x) for x in run)
            run = [c] if c is not None else []
    return out


def _stay_rows(stays, idx, same_month):
    rows, rhs, cross, Ls = [], [], [], []
    for st in stays:
        L = st["L"]
        for d, p in st["p"].items():
            if p is None:
                continue
            c = (d + timedelta(days=L - 1)).month != d.month
            if same_month and c:
                continue  # pobyt przez przełom miesięcy: liczony osobno (zasady analizy, pkt 3)
            cols = [idx[d + timedelta(days=k)] for k in range(L) if d + timedelta(days=k) in idx]
            if len(cols) < L:
                continue
            rows.append(cols)
            rhs.append(L * p)
            cross.append(c)
            Ls.append(L)
    return rows, rhs, cross, Ls


def _solve(rows, rhs, nights_list, lam, Lmed, breaks=()):
    """Najmniejsze kwadraty: suma cen nocy = cena pobytu, z wygładzeniem, które zachowuje rytm tygodnia:
    silniej łączy tę samą noc tygodnia (d i d+7), słabo sąsiednie noce; nigdy przez przełom miesiąca."""
    n = len(nights_list)
    A = np.zeros((len(rows), n))
    for i, cols in enumerate(rows):
        A[i, cols] = 1.0
    pen = []
    for gap, w in ((7, 1.0), (1, 0.2)):
        for i in range(n - gap):
            if nights_list[i].month != nights_list[i + gap].month or \
                    any(nights_list[i] < b <= nights_list[i + gap] for b in breaks):
                continue   # nie wygładzamy przez przełom miesiąca ani przez początek/koniec wakacji
            r = np.zeros(n)
            r[i], r[i + gap] = -w, w
            pen.append(r)
    P = np.array(pen) if pen else np.zeros((0, n))
    M = np.vstack([A, np.sqrt(lam) * Lmed * P])
    b = np.concatenate([np.array(rhs, dtype=float), np.zeros(len(P))])
    sol, *_ = np.linalg.lstsq(M, b, rcond=None)
    return sol


def los_factors(stays, ref=7, min_n=5):
    """Cena za noc przy pobycie L nocy względem pobytu referencyjnego (domyślnie 7 nocy), ten sam dzień
    przyjazdu, pobyty w jednym miesiącu. Zwraca (ref, {L: {miesiąc: r, 0: r_sezonu}}).
    Opłata za pobyt (np. sprzątanie) daje r rosnące przy krótkich pobytach (ok. 1 + opłata/L),
    rabat za długi pobyt daje schodek (np. Białe Piaski: od 5 nocy taniej)."""
    by = {st["L"]: {d: p for d, p in st["p"].items() if p and (d + timedelta(days=st["L"] - 1)).month == d.month}
          for st in stays}
    if ref not in by or len(by[ref]) < min_n:
        cand = [L for L in by if len(by[L]) >= min_n]
        if not cand:
            return None, {}
        ref = max(cand, key=lambda L: (len(by[L]), L))
    out = {}
    for L, ps in by.items():
        if L == ref:
            continue
        pairs = [(d, p / by[ref][d]) for d, p in ps.items() if d in by[ref]]
        if len(pairs) < min_n:
            continue
        f = {0: statistics.median(r for _, r in pairs)}
        mon = {}
        for d, r in pairs:
            mon.setdefault(d.month, []).append(r)
        f.update({m: statistics.median(v) for m, v in mon.items() if len(v) >= min_n})
        out[L] = f
    return ref, out


def market_pace(con, keys, refs_like, daily=True, as_of=None, origins=None):
    """Tempo sprzedaży rynku z historii odczytów (zalecenie 15): pobyt, który miał ofertę na Booking.com,
    a w następnym odczycie jej nie ma, przy czym sąsiedni dzień przyjazdu nadal jest w sprzedaży = prawdopodobna
    rezerwacja. To sygnał obserwowany (nie zmienia ceny), dopóki nie zbierzemy kilku tygodni historii.
    Zwraca {miesiąc przyjazdu: {"znikniete": n, "pary": m}}."""
    if not keys:
        return {}
    src = source_sql(refs_like, daily, origins, as_of)
    ks = ", ".join(f"'{k}'" for k in keys)
    rows = con.execute(f"""
        WITH b AS (
          -- dwa odczyty z tej samej chwili (np. dwa przebiegi kolektora) łączymy w jeden: wygrywa oferta,
          -- tak jak w latest(); inaczej kolejność remisów w lead() zmieniała wynik między uruchomieniami
          SELECT hotel_key, check_in, nights, adults, observed_at,
                 bool_or(status = 'ok' AND regexp_matches(coalesce(offers, ''), '{BOOKING_RE}')) AS ok
          FROM rate_obs WHERE {src} AND rooms = 1
            AND status IN ('ok', 'empty') AND hotel_key IN ({ks})
          GROUP BY hotel_key, check_in, nights, adults, observed_at),
        s AS (SELECT *, lead(ok) OVER (PARTITION BY hotel_key, check_in, nights, adults ORDER BY observed_at) AS nxt,
                        lead(observed_at) OVER (PARTITION BY hotel_key, check_in, nights, adults ORDER BY observed_at) AS t2
              FROM b),
        g AS (SELECT s.*, EXISTS (SELECT 1 FROM b n WHERE n.hotel_key = s.hotel_key AND n.nights = s.nights
                                   AND n.adults = s.adults AND n.ok AND n.observed_at = s.t2
                                   AND abs(date_diff('day', n.check_in, s.check_in)) BETWEEN 1 AND 3) AS nb
              FROM s WHERE ok AND nxt IS NOT NULL)
        SELECT month(check_in) AS m, count(*) FILTER (WHERE NOT nxt AND nb) AS gone, count(*) AS pairs
        FROM g GROUP BY 1 ORDER BY 1""").fetchall()
    return {m: {"znikniete": g, "pary": p} for m, g, p in rows}


def nightly_model(stays, nights_list, lam=0.15, same_month=True, test_cross=True, breaks=()):
    """Ceny poszczególnych nocy z cen pobytów (audyt 2026-12-05, zalecenia 1, 2 i 14).

    stays = {"L": długość, "p": {dzień_przyjazdu: cena_za_noc}} albo lista takich słowników.
    1. Dla każdej długości L liczymy współczynnik r(L) = cena za noc przy L nocach / przy 7 nocach (ten sam
       przyjazd, osobno dla miesiąca). To łapie opłatę za pobyt i rabaty za długość.
    2. Każdy pobyt sprowadzamy do ceny „jak przy pobycie tygodniowym” (p / r(L)) i rozkładamy na noce:
       suma cen nocy = cena pobytu (najmniejsze kwadraty, wygładzenie zachowujące rytm tygodnia).
       Pobyty 1-2-nocne pokazują wtedy różnicę weekend/tydzień, której pobyty 7-nocne nie widzą.
    3. Pobyty przez przełom miesięcy dołączamy tylko, gdy model bez nich przewiduje je z błędem (mediana)
       poniżej 3% (u mikroKlimatu nie, bo Booking liczy je inaczej).
    Zwraca {"nights": {noc: cena}, "ref": L, "los": {L: {miesiąc: r}}, "cross_month": bool}.
    """
    out = {"nights": {}, "ref": None, "los": {}, "cross_month": False}
    if not stays:
        return out
    if isinstance(stays, dict):
        stays = [stays]
    ref, los = los_factors(stays)
    out["ref"], out["los"] = ref, los

    def adj(st):
        f = los.get(st["L"])
        if st["L"] == ref or not f:
            return st if (st["L"] == ref or not los) else None   # długość bez współczynnika pomijamy
        return {"L": st["L"], "p": {d: (p / f.get(d.month, f[0]) if p else p) for d, p in st["p"].items()}}

    stays = [x for x in (adj(st) for st in stays) if x]
    idx = {d: i for i, d in enumerate(nights_list)}
    rows, rhs, _, Ls = _stay_rows(stays, idx, same_month)
    if not rows:
        return out
    Lmed = statistics.median(Ls)
    sol = _solve(rows, rhs, nights_list, lam, Lmed, breaks)
    covered = {c for cols in rows for c in cols}
    if same_month and test_cross:
        xr, xb, xc, xL = _stay_rows(stays, idx, False)
        cross = [(cols, b) for cols, b, c in zip(xr, xb, xc) if c]
        err = [abs(sum(sol[i] for i in cols) / b - 1) for cols, b in cross if all(i in covered for i in cols)]
        if len(err) >= 5 and statistics.median(err) < 0.03:
            rows, rhs = xr, xb
            covered = {c for cols in rows for c in cols}
            sol = _solve(rows, rhs, nights_list, lam, statistics.median(xL), breaks)
            out["cross_month"] = True
    out["nights"] = {nights_list[i]: float(sol[i]) for i in sorted(covered)}
    return out


def nightly_from_stays(stays, nights_list, lam=0.15, same_month=True):
    """Ceny nocy „jak przy pobycie tygodniowym”, zgodnie z nightly_model. Zwraca {noc: cena}."""
    return nightly_model(stays, nights_list, lam, same_month)["nights"]


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def wmedian(pairs):
    """Mediana ważona z par (wartość, waga); pary z wagą 0 pomijamy."""
    pairs = sorted((v, w) for v, w in pairs if w > 0)
    if not pairs:
        return None
    half, acc = sum(w for _, w in pairs) / 2, 0.0
    for i, (v, w) in enumerate(pairs):
        acc += w
        if acc > half:
            return v
        if acc == half:
            return (v + pairs[i + 1][0]) / 2
    return pairs[-1][0]


def wmean(pairs):
    pairs = [(v, w) for v, w in pairs if w > 0]
    sw = sum(w for _, w in pairs)
    return sum(v * w for v, w in pairs) / sw if sw else None


def build(con, own, competitors, benchmarks, season, fx, refs_like="ref LIKE 'nowy-%'", today=None, demand=None,
          weights=None, max_age_days=14, as_of=None, origins=None, peak_range=None, events=None,
          probe_nights=7):
    """demand: opcjonalnie {noc ISO: [(klucz, etykieta, pct, uzasadnienie)]} z portier.sygnaly.popyt
    (kalendarz dni wolnych, wydarzenia, pogoda). Gdy podany, zastępuje listę EVENTS_2027.
    weights: {klucz: waga 0..1} z profilu konkurencji (portier.profil). Waga mówi, jak mocno obiekt liczy się
    w medianie rynku i w podaży. Bez wag każdy obiekt liczy się tak samo (jak przed profilem).
    Obiekt spoza słownika wag (np. świeżo dodany do monitoringu) dostaje 0,5.
    Hotele (benchmarks) są tylko punktem odniesienia: nie liczą się w medianie rynku ani w podaży.
    as_of: stan na dzień (test wsteczny): silnik widzi tylko odczyty do tego dnia, a „dziś” = as_of.
    origins: źródła odczytów zamiast skanów sezonu i kolektora (np. dane arkusza).
    peak_range: (od, do) szczytu, gdy kalendarz sygnałów go nie podaje (domyślnie PEAK 2027).
    events: lista wydarzeń [(od, do, pct, nazwa)] zamiast EVENTS_2027, gdy demand nie jest podany.
    probe_nights: długość pobytu sondy wolnych lokali (kolektor: 7; arkusz z 2026: 3)."""
    today = today or as_of or date.today()
    peak_range = peak_range or PEAK
    events = EVENTS_2027 if events is None else events

    def wt(hk):
        return 1.0 if weights is None else float(weights.get(hk, 0.5))

    a, b = season
    nights = list(daterange(a, b))
    rows = latest(con, refs_like, max_age_days=max_age_days, as_of=as_of, origins=origins)
    offered = ever_offered(con, refs_like, as_of=as_of, origins=origins)
    gone = disappearances(con, refs_like, as_of=as_of, origins=origins)
    closed_sales = closures(gone)
    if not rows:
        raise SystemExit("Brak danych skanu sezonu dla wybranych zleceń.")
    by = {}
    for hk, ci, L, ad, rm, st, p, ref, ts in rows:
        by.setdefault(hk, []).append((ci, L, ad, rm, st, p))
    scanned = max(r[8] for r in rows).date()
    by_first = {}   # pierwszy odczyt każdego zapytania: stan wyjściowy podaży (S22)
    for hk, ci, L, ad, rm, st, p, ref, ts in latest(con, refs_like, as_of=as_of, origins=origins, first=True):
        by_first.setdefault(hk, []).append((ci, L, ad, rm, st, p))

    def stays(hk, L=7, adults=2):
        return {"L": L, "p": {ci: (p if st == "ok" else None) for ci, LL, ad, rm, st, p in by.get(hk, [])
                               if LL == L and ad == adults and rm == 1}}

    def offers_any(hk, ci, adults=2, src=None):
        return any(st == "ok" for c, L, ad, rm, st, p in (src or by).get(hk, []) if c == ci and ad == adults and rm == 1)

    def seen(hk, ci, src=None):
        """Czy mamy świeży odczyt (w limicie wieku) dla dnia przyjazdu ci."""
        return any(c == ci for c, L, ad, rm, st, p in (src or by).get(hk, []))

    def min_stay(hk, ci):
        ls = sorted(L for c, L, ad, rm, st, p in by.get(hk, []) if c == ci and ad == 2 and rm == 1 and st == "ok")
        return ls[0] if ls else None

    def free_units(hk, ci, L=probe_nights, src=None):
        ok = [rm for c, LL, ad, rm, st, p in (src or by).get(hk, []) if c == ci and LL == L and st == "ok"
              and (rm > 1 or ad == 2)]
        probed = any(c == ci and LL == L and rm > 1 for c, LL, ad, rm, st, p in (src or by).get(hk, []))
        return (max(ok) if ok else 0) if probed else None

    # ceny nocy
    def all_stays(hk, adults=2):
        Ls = sorted({L for ci, L, ad, rm, st, p in by.get(hk, []) if ad == adults and rm == 1})
        return [stays(hk, L, adults) for L in Ls]

    # szczyt = wakacje szkolne z kalendarza sygnałów (gdy jest), inaczej stały zakres PEAK
    peak = {d for d in nights if any("Wakacje letnie" in x[1] for x in (demand or {}).get(d.isoformat(), []))}
    if not peak:
        peak = {d for d in nights if peak_range[0] <= d <= peak_range[1]}
    breaks = set()
    if peak:
        breaks = {min(peak), max(peak) + timedelta(days=1)}

    # wszystkie długości pobytu (także 1-2 noce), sprowadzone do ceny „jak przy tygodniu” (nightly_model)
    models = {hk: nightly_model(all_stays(hk), nights, breaks=breaks) for hk in [own] + competitors + benchmarks}
    own_n = models[own]["nights"]
    comp_n = {hk: models[hk]["nights"] for hk in competitors + benchmarks}
    # 4 osoby: porównanie apartamentów rodzinnych (zalecenie 9); cena mikroKlimatu nie zależy od liczby osób
    comp_n4 = {hk: nightly_model(all_stays(hk, 4), nights, breaks=breaks)["nights"] for hk in competitors}
    # ostatnie znane ceny konkurentów (ostatni odczyt z ofertą): dla nocy wyprzedanych od tamtej pory (N5)
    by_last = {}
    for hk_, ci, L, ad, rm, st, p, ref, ts in latest(con, refs_like, as_of=as_of, origins=origins, ok_only=True):
        if hk_ in competitors and ad == 2 and rm == 1:
            by_last.setdefault(hk_, []).append((ci, L, ad, rm, st, p))
    comp_last = {}
    for hk in competitors:
        Ls = sorted({L for ci, L, ad, rm, st, p in by_last.get(hk, [])})
        sts = [{"L": L, "p": {ci: p for ci, LL, ad, rm, st, p in by_last[hk] if LL == L}} for L in Ls]
        comp_last[hk] = nightly_model(sts, nights, breaks=breaks)["nights"] if sts else {}

    def weekend_premium(series):
        """Mediana piątku i soboty / mediana pozostałych nocy, osobno dla miesiąca (min. 3 + 3 noce)."""
        out = {}
        for m in {d.month for d in series}:
            wk = [v for d, v in series.items() if d.month == m and d.weekday() in (4, 5) and v]
            wd = [v for d, v in series.items() if d.month == m and d.weekday() not in (4, 5) and v]
            if len(wk) >= 3 and len(wd) >= 3:
                out[m] = statistics.median(wk) / statistics.median(wd)
        return out

    wkp = {hk: weekend_premium(comp_n[hk]) for hk in competitors}
    own_wkp = weekend_premium(own_n)
    active = [hk for hk in competitors if len(comp_n[hk]) >= 20]          # rynek: tylko konkurencja
    bench_active = [hk for hk in benchmarks if len(comp_n[hk]) >= 20]     # hotele: punkt odniesienia

    def season_median(series):
        vals = [v for v in series.values() if v]
        return statistics.median(vals) if vals else None

    # norma konkurenta i Twoja liczona na WSPÓLNYCH nocach TEGO SAMEGO MIESIĄCA (zasada wspólnych dni,
    # przełom miesięcy osobno). Norma z całego sezonu dawała stały sygnał w miesiącu, w którym cennik
    # właściciela zmienia się inaczej niż rynek (scenariusz S24). Konkurent potrzebuje min. 20 wspólnych
    # nocy w sezonie i NORM_MIN_NOCY w danym miesiącu, inaczej w tym miesiącu nie bierze udziału.
    def month_norms(series_map, keys):
        out = {}
        for hk in keys:
            common = [d for d in series_map[hk] if d in own_n and series_map[hk][d] and own_n[d]]
            if len(common) < 20:
                continue
            by_m = {}
            for d in common:
                by_m.setdefault(d.month, []).append(d)
            for m, ds in by_m.items():
                if len(ds) >= NORM_MIN_NOCY:
                    out[(hk, m)] = (statistics.median(series_map[hk][d] for d in ds),
                                    statistics.median(own_n[d] for d in ds), len(ds))
        return out

    norm = month_norms(comp_n, active)

    def month_medians(series):
        mm = {}
        for d, v in series.items():
            if v:
                mm.setdefault(d.month, []).append(v)
        return {m: statistics.median(v) for m, v in mm.items()}

    bench_mmed = {hk: month_medians(comp_n[hk]) for hk in bench_active}

    norm4 = month_norms(comp_n4, competitors)

    def jump_outlier(series, others, d):
        """Skok ceny jednego obiektu o ponad 30% względem jego sąsiednich nocy, gdy reszta rynku stoi:
        najpewniej zmiana najtańszej wolnej jednostki (inny typ pokoju), nie zmiana ceny (zalecenie 21)."""
        def jump(sr):
            nb = [sr[d + timedelta(days=k)] for k in (-3, -2, -1, 1, 2, 3) if sr.get(d + timedelta(days=k))]
            return sr[d] / statistics.median(nb) if sr.get(d) and len(nb) >= 3 else None
        j = jump(series)
        if j is None or abs(j - 1) <= 0.3:
            return False
        oj = [x for x in (jump(o) for o in others) if x]
        return len(oj) >= 2 and abs(statistics.median(oj) - 1) <= 0.1
    own_month = {}
    for d, v in own_n.items():
        own_month.setdefault(d.month, []).append(v)
    own_month = {m: statistics.median(v) for m, v in own_month.items()}
    own_med = season_median(own_n)

    # podaż: wolne jednostki u konkurentów z sondą (bez dużych, gdzie sonda kończy się na 8+)
    # tylko obiekty, które mają jakiekolwiek oferty (obiekt bez sprzedaży zaniżałby podaż)
    probe_comps = [hk for hk in competitors if hk in active and any(free_units(hk, d) is not None for d in nights[:40])]

    def known(hk, d, src=None):
        """Czy brak oferty obiektu na dzień d może znaczyć rezerwację. Nie, gdy: obiekt nigdy nie sprzedawał
        tego dnia (sprzedaż nieotwarta, S09), zdjął wiele dni naraz (zamknięcie, S10) albo nie ma świeżego
        odczytu tego dnia. Taki obiekt pomijamy w podaży na ten dzień: nie wiemy, czy ma wolne.
        Dla pierwszego odczytu (src=by_first) dodatkowo: obiekt sprzedawał wtedy sąsiednie dni (sprzedaż
        była już otwarta), inaczej brak oferty w pierwszym odczycie to sprzedaż jeszcze nieotwarta."""
        if not ((hk, d) in offered and (hk, d) not in closed_sales and seen(hk, d, src)):
            return False
        if src is by_first:
            return any(offers_any(hk, d + timedelta(days=k), src=src) for k in range(-3, 4))
        return True

    def sold_out(hk, d):
        """Noc konkurenta najpewniej sprzedana: oferta była, zniknęła (nie zamknięcie sprzedaży), odczyt świeży."""
        return (hk, d) in gone and (hk, d) not in closed_sales and seen(hk, d) and not offers_any(hk, d)

    def supply_of(src):
        out = {}
        for d in nights:
            vals = []
            for hk in probe_comps:
                f = free_units(hk, d, src=src)
                # zero wolnych w pobycie sondy liczy się tylko, gdy każda noc tego pobytu jest „znana”
                if f is not None and (f > 0 or all(known(hk, d + timedelta(days=k), src)
                                                   for k in range(probe_nights))):
                    vals.append((min(f, 8) / 8, wt(hk)))
            avail = [(1.0 if offers_any(hk, d, src=src) else 0.0, wt(hk)) for hk in active
                     if offers_any(hk, d, src=src) or known(hk, d, src)]
            if sum(1 for _, w in avail if w > 0) < 3:   # za mało obiektów z wagą: wszyscy po równo
                vals = [(v, 1.0) for v, _ in vals]
                avail = [(v, 1.0) for v, _ in avail]
            mv, ma = wmean(vals), wmean(avail)
            if mv is not None or ma is not None:
                out[d] = 0.5 * (mv if mv is not None else ma) + 0.5 * (ma if ma is not None else mv)
        return out

    supply = supply_of(by)
    # Punkt odniesienia: typowa podaż tego samego miesiąca (sezonowość jest już w cenniku), ale z PIERWSZEGO
    # odczytu każdego terminu, nie z dzisiejszego. Gdy wyprzeda się ponad połowa miesiąca, dzisiejsza mediana
    # sama spada i sygnał się odwracał (S22). Przy jednym odczycie oba są równe (zachowanie jak dawniej).
    supply_month = month_medians(supply_of(by_first))

    # okres sprzedaży mikroKlimatu na Booking.com (poza nim: obiekt zamknięty albo sprzedaż nieotwarta)
    open_nights = sorted(own_n)
    open_a, open_b = (open_nights[0], open_nights[-1]) if open_nights else (None, None)

    fallback = set()

    def market_median(d):
        # z wagami profilu; gdy sprzedaje mniej niż 3 obiekty z wagą > 0, wracamy do wszystkich po równo
        vals = [(comp_n[hk][d], wt(hk)) for hk in active if comp_n[hk].get(d) and wt(hk) > 0]
        if len(vals) >= 3:
            return wmedian(vals)
        vals = [(comp_n[hk][d], 1.0) for hk in active if comp_n[hk].get(d)]
        if len(vals) >= 3 and weights is not None:
            fallback.add(d)
        return wmedian(vals) if len(vals) >= 3 else None

    # relacja mikroKlimatu do rynku dzień po dniu, osobno dla każdego miesiąca (zmienia się w sezonie)
    rel_m = {}
    for d in open_nights:
        mm = market_median(d)
        if mm:
            rel_m.setdefault(d.month, []).append(own_n[d] / mm)
    own_rel_m = {m: statistics.median(v) for m, v in rel_m.items() if len(v) >= 3}
    rel_all = [x for v in rel_m.values() for x in v]
    own_rel = statistics.median(rel_all) if rel_all else None

    def rel_for(d):
        if not own_rel_m:
            return None
        m = min(own_rel_m, key=lambda k: (abs(k - d.month), k))
        return own_rel_m[m]

    out = []
    for d in nights:
        sig = []
        closed = open_a is None or not (open_a <= d <= open_b)
        cur = own_n.get(d)
        cur_src = "booking"
        if closed:
            mm, rl = market_median(d), rel_for(d)
            if not (mm and rl):
                continue
            cur, cur_src = rl * mm, "otwarcie"
        elif cur is None:
            # w okresie sprzedaży, ale żaden pobyt nie obejmuje tej nocy: najpewniej sprzedana albo zablokowana
            cur = own_month.get(d.month) or own_med
            cur_src = "brak_oferty"

        # 1. rynek cenowy: kształt cen rynku vs Twój na ten termin
        # dla każdego konkurenta: (jego cena / jego norma) / (Twoja cena / Twoja norma), normy z tych samych nocy
        idx_vals, comp_detail, skipped, sold_used = [], [], 0, 0
        for hk in active:
            v = comp_n[hk].get(d)
            if not v and sold_out(hk, d) and comp_last[hk].get(d):
                # noc wyprzedana: zostaje ostatnia znana cena (wyprzedaż nie może usuwać sygnału rynku, N5)
                v = comp_last[hk][d]
                sold_used += 1
                nk = (hk, d.month)
                if nk in norm and not closed:
                    idx_vals.append(((v / norm[nk][0]) / (cur / norm[nk][1]), wt(hk)))
                continue
            if v:
                comp_detail.append((hk, v))
                nk = (hk, d.month)
                if nk in norm and not closed:
                    if jump_outlier(comp_n[hk], [comp_n[o] for o in active if o != hk], d):
                        skipped += 1
                        continue
                    idx_vals.append(((v / norm[nk][0]) / (cur / norm[nk][1]), wt(hk)))
        who = "2 osoby"
        if d in peak and not closed:
            idx4 = [((comp_n4[hk][d] / norm4[(hk, d.month)][0]) / (cur / norm4[(hk, d.month)][1]), wt(hk))
                    for hk in active if (hk, d.month) in norm4 and comp_n4[hk].get(d)]
            if len(idx4) >= 3:
                idx_vals, who = idx4, "4 osoby"   # w szczycie porównujemy apartamenty rodzinne
        if sum(1 for _, w in idx_vals if w > 0) < 3:
            if weights is not None and len(idx_vals) >= 3:
                fallback.add(d)
            idx_vals = [(v, 1.0) for v, _ in idx_vals]
        if len(idx_vals) >= 3 and not closed:
            R = wmedian(idx_vals)
            x = clamp(0.5 * (R - 1), -0.10, 0.10)
            if abs(x) >= PROG_RYNKU:
                txt = (f"Względem swojej normy konkurencja jest na tę noc o {abs(R * 100 - 100):.0f}% "
                       f"{'droższa' if R > 1 else 'tańsza'} niż Ty względem Twojej "
                       f"(normy z tych samych nocy miesiąca, {who}, n={len(idx_vals)} obiektów"
                       + (f"; {skipped} pominięty: skok ceny przy stałym rynku, najpewniej inny typ pokoju" if skipped else "")
                       + (f"; {sold_used} wyprzedanych: ostatnia znana cena" if sold_used else "")
                       + ")")
                sig.append(("rynek", "Rynek " + ("drożeje" if x > 0 else "tanieje"), x, txt))

        # 2. podaż w okolicy
        if d in supply and supply_month.get(d.month):
            ratio = supply[d] / supply_month[d.month]
            x = clamp(-0.4 * (ratio - 1), -0.08, 0.08)
            if abs(x) >= 0.01:
                txt = (f"Wolnych miejsc u konkurencji jest {'mniej' if ratio < 1 else 'więcej'} niż zwykle w tym miesiącu "
                       f"({ratio * 100:.0f}% typowego poziomu)")
                sig.append(("podaz", "Mało wolnych miejsc" if x > 0 else "Dużo wolnych miejsc", x, txt))

        # 3. benchmark: duże hotele wyprzedane albo wyraźnie drożej niż zwykle
        # hotel: cena porównana z jego medianą TEGO miesiąca (nie sezonu); „bez wolnych” tylko gdy oferta na ten
        # dzień była i zniknęła, a sąsiednie dni są nadal w sprzedaży (brak oferty to nie rezerwacja)
        for hk in bench_active:
            if (hk, d) in offered and seen(hk, d) and not offers_any(hk, d) and \
                    any(offers_any(hk, d + timedelta(days=k)) for k in (-3, -2, -1, 1, 2, 3)):
                sig.append(("benchmark", "Hotel bez wolnych miejsc", 0.04,
                            "Duży hotel miał ofertę od tego dnia, teraz jej nie ma, a sąsiednie dni nadal sprzedaje "
                            "(prawdopodobnie rezerwacja)"))
                break
            v, mm = comp_n[hk].get(d), bench_mmed[hk].get(d.month)
            if v and mm and v / mm >= 1.25:
                sig.append(("benchmark", "Hotel podnosi ceny", 0.03,
                            f"Duży hotel ma na tę noc cenę {v / mm * 100 - 100:+.0f}% ponad swoją medianę tego miesiąca"))
                break

        # 4. własne tempo (Booking.com); pobyt sondy musi mieścić się w okresie sprzedaży
        f = None
        if not closed:
            f = free_units(own, d) if d + timedelta(days=probe_nights - 1) <= open_b else None
            if f is None and d + timedelta(days=2) <= open_b:
                f = free_units(own, d, L=3)
        lead = (d - today).days
        if f is not None and not closed:
            if f == 0 and own_n.get(d) is None and not offers_any(own, d):
                sig.append(("tempo", "Brak wolnych na Booking", 0.06,
                            "Na Booking.com nie ma już oferty tygodniowej od tego dnia; jeśli zostały apartamenty na stronie, możesz je sprzedawać drożej"))
            elif f <= 1 and lead > 90:
                sig.append(("tempo", "Szybka sprzedaż", 0.06,
                            f"Na Booking.com została {f} wolna jednostka na tydzień od tego dnia, {lead} dni przed przyjazdem"))

        # 5. wydarzenia i sygnały popytu (kalendarz, pogoda)
        if demand is None:
            for s, e, x, name in events:
                if date.fromisoformat(s) <= d <= date.fromisoformat(e):
                    sig.append(("wydarzenie", name, x, f"{name}: wyższy popyt na noclegi"))
        else:
            for k, label, x, txt in demand.get(d.isoformat(), []):
                if k == "pogoda" and (closed or cur_src == "brak_oferty"):
                    continue  # pogoda ma sens tylko dla nocy, które jeszcze można sprzedać
                sig.append((k, label, x, txt))

        # 6. weekend: tylko gdy sygnał rynku nie powstał (za mało cen na tę noc); dopłata zmierzona w danych
        #    konkurencji w tym miesiącu (pobyty 1-2-nocne), a nie stała wartość
        if d.weekday() in (4, 5) and not closed and not any(k == "rynek" for k, *_ in sig):
            prem = [wkp[hk][d.month] for hk in active if d.month in wkp.get(hk, {})]
            if len(prem) >= 3:
                mp, op = statistics.median(prem), own_wkp.get(d.month, 1.0)
                x = clamp(0.5 * (mp / op - 1), 0.0, 0.10)
                if x >= 0.01:
                    sig.append(("weekend", "Weekend", x,
                                f"Konkurencja liczy w tym miesiącu za piątek i sobotę {mp * 100 - 100:+.0f}% "
                                f"względem innych nocy, Ty {op * 100 - 100:+.0f}% (n={len(prem)} obiektów)"))

        ms = min_stay(own, d)
        tip = None
        if d.month in SHOULDER and ms and ms >= 5:
            tip = f"Minimalny pobyt {ms} nocy poza szczytem utrudnia zapełnianie luk; rozważ 3 noce"

        out.append({
            "date": d.isoformat(), "dow": d.weekday(), "month": d.month,
            "current_eur": round(cur, 2), "current_pln": round(cur * fx), "current_src": cur_src,
            "closed": closed, "sold": cur_src == "brak_oferty",
            "own_offer": own_n.get(d) is not None, "own_free": f, "min_stay": ms, "peak": d in peak,
            "signals": [{"key": k, "label": l, "pct": round(x, 4), "text": t} for k, l, x, t in sig],
            "tip": tip,
            "market": {hk: round(v * fx) for hk, v in comp_detail},
            "supply": round(supply[d], 3) if d in supply else None,
        })
    return {"scanned": scanned.isoformat(), "fx": fx, "nights": out, "active": active, "benchmarks": bench_active,
            "own_rel_month": {m: round(v, 3) for m, v in own_rel_m.items()},
            "oldest_obs": min(r[8] for r in rows).date().isoformat(),
            "open": [open_a.isoformat(), open_b.isoformat()] if open_a else None,
            "own_rel_market": round(own_rel, 3) if own_rel else None,
            "probe_comps": probe_comps, "own": own,
            "los": {hk: {"ref": m["ref"], "factors": {L: round(f[0], 3) for L, f in m["los"].items()},
                         "cross_month": m["cross_month"]} for hk, m in models.items() if m["nights"]},
            "tempo_rynku": market_pace(con, active, refs_like, as_of=as_of, origins=origins),
            "porownanie_4_osoby": sorted({hk for hk, _ in norm4}),
            "weekend": {hk: {mm: round(v, 3) for mm, v in w.items()} for hk, w in list(wkp.items()) + [(own, own_wkp)]},
            "weights": {hk: wt(hk) for hk in active} if weights is not None else None,
            "weights_fallback_nights": len(fallback)}


def apply_profile(night, profile, rounding=10, min_pln=None, max_pln=None):
    """Propozycja ceny nocy dla profilu: suma sygnałów × siła, limit zmiany profilu, zaokrąglenie.

    min_pln / max_pln to granice właściciela (plik klienta, typ obserwowany na Booking.com).
    Propozycja nigdy nie wychodzi poza nie: obniżka zatrzymuje się na minimum, podwyżka na maksimum.
    Gdy cena obecna już leży poza granicami, propozycja wraca do najbliższej granicy.
    """
    pr = PROFILES[profile]
    total = sum(s["pct"] for s in night["signals"]) * pr["strength"]
    total = clamp(total, -pr["max_change"], pr["max_change"])
    new = round(night["current_pln"] * (1 + total) / rounding) * rounding
    if min_pln:
        new = max(new, int(min_pln))
    if max_pln:
        new = min(new, int(max_pln))
    diff = new - night["current_pln"]
    alert = abs(diff) >= pr["alert_pln"] and abs(diff) / night["current_pln"] >= pr["alert_pct"]
    return new, total, alert


def limits(client):
    """(min_pln, max_pln) typu apartamentu obserwowanego na Booking.com (compset.own_unit_type)."""
    types = (client or {}).get("unit_types") or []
    ref_id = (client or {}).get("compset", {}).get("own_unit_type") or (types[0]["id"] if types else None)
    t = next((t for t in types if t["id"] == ref_id), {})
    return t.get("min_price_pln"), t.get("max_price_pln")
