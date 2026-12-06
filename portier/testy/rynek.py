"""Generator sztucznego rynku do testów silnika cen (dane zmyślone, mogą być publiczne).

Każdy obiekt ma ukryty, znany cennik nocy, więc wiemy z góry, jaka jest prawda: cena każdej nocy, opłata
za pobyt, rabat za długość, dopłata za 4 osoby, liczba wolnych lokali. Generator zapisuje odczyty w tym
samym formacie co kolektor (rate_obs: Booking.com i inne portale, brak oferty, błędy API, sonda wolnych
lokali), a silnik czyta je tak samo jak prawdziwe dane.

Opis rynku (słownik albo plik YAML scenariusza):

    sezon: {od: 2027-06-01, do: 2027-07-15}
    odczyty: [2026-12-01, 2026-12-05]     # dni odczytów; ostatni to „stan na”
    dlugosci: [1, 2, 7]                   # długości pobytów w zapytaniach
    osoby: [2]                            # liczba osób w zapytaniach
    sonda: false                          # sonda wolnych lokali (1..8 lokali naraz, pobyty 7-nocne, 2 osoby)
    wlasciciel: own
    obiekty:
      own: {cena: 150}
      a:   {cena: 100, weekend: 1.3, oplata: 60, rabat: {5: 0.85}, osoby4: 1.2, lokale: 4, min_pobyt: 1}
      h:   {cena: 300, rola: hotel}
    zmiany:                               # kolejno nakładane modyfikatory
      - {typ: cena, obiekty: [a], noce: [2027-06-14, 2027-06-20], x: 1.2}
      - {typ: brak_oferty, obiekty: [a], noce: [...], od_odczytu: 2026-12-03}
      - {typ: wolne, obiekty: [a], noce: [...], lokale: 0}
      - {typ: blad, obiekty: [a], przyjazdy: [...], od_odczytu: ...}       # błąd API zamiast odczytu
      - {typ: agoda, obiekty: [a], x: 0.5}                                 # dodatkowa oferta Agody
      - {typ: przelom, obiekty: [own], x: 1.1}                             # pobyt przez przełom miesięcy drożej
      - {typ: osoby, obiekty: [a], noce: [...], osoby: 4, x: 1.15}         # zmiana ceny tylko dla 4 osób

Pola „noce” dotyczą nocy pobytu, „przyjazdy” dni przyjazdu; zakresy są obustronnie domknięte.
„dni_tygodnia” (0 = poniedziałek) zawęża zmianę do wybranych nocy. „od_odczytu”/„do_odczytu” ograniczają
zmianę do odczytów z tych dni (zmiana w czasie, np. zamknięcie sprzedaży albo wyprzedaż).
"""
from datetime import date, datetime, timedelta

ORIGIN = "monthscan"
REF = "nowy-syntetyczny"


def _d(x):
    return x if isinstance(x, date) else date.fromisoformat(str(x))


def daterange(a, b):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)


def _w_zakresie(d, rng):
    if rng is None:
        return True
    return _d(rng[0]) <= d <= _d(rng[1])


class Rynek:
    def __init__(self, spec):
        self.spec = spec
        self.od, self.do = _d(spec["sezon"]["od"]), _d(spec["sezon"]["do"])
        self.odczyty = [_d(x) for x in spec.get("odczyty", ["2026-12-05"])]
        self.stan_na = max(self.odczyty)
        self.dlugosci = spec.get("dlugosci", [1, 2, 7])
        self.osoby = spec.get("osoby", [2])
        self.sonda = spec.get("sonda", False)
        self.obiekty = spec["obiekty"]
        self.wlasciciel = spec.get("wlasciciel", "own")
        self.zmiany = spec.get("zmiany", [])

    # --- role -----------------------------------------------------------------------------------------
    def konkurenci(self):
        return [k for k, o in self.obiekty.items()
                if k != self.wlasciciel and o.get("rola", "konkurent") == "konkurent"]

    def hotele(self):
        return [k for k, o in self.obiekty.items() if o.get("rola") == "hotel"]

    # --- prawda ---------------------------------------------------------------------------------------
    def _zmiany(self, typ, k, obs, d=None, ci=None):
        for z in self.zmiany:
            if z["typ"] != typ or k not in z.get("obiekty", [k]):
                continue
            if "od_odczytu" in z and obs < _d(z["od_odczytu"]):
                continue
            if "do_odczytu" in z and obs > _d(z["do_odczytu"]):
                continue
            if d is not None and not _w_zakresie(d, z.get("noce")):
                continue
            if ci is not None and not _w_zakresie(ci, z.get("przyjazdy")):
                continue
            if d is not None and "dni_tygodnia" in z and d.weekday() not in z["dni_tygodnia"]:
                continue
            yield z

    def cena_nocy(self, k, d, obs=None, osoby=2):
        """Prawdziwa cena jednej nocy (EUR), bez opłaty za pobyt i rabatu za długość."""
        obs = obs or self.stan_na
        o = self.obiekty[k]
        p = float(o["cena"])
        if d.weekday() in (4, 5):
            p *= float(o.get("weekend", 1.0))
        if osoby == 4:
            p *= float(o.get("osoby4", 1.0))
        for z in self._zmiany("cena", k, obs, d=d):
            p *= float(z["x"])
        for z in self._zmiany("osoby", k, obs, d=d):
            if z.get("osoby", 4) == osoby:
                p *= float(z["x"])
        return p

    def rabat(self, k, L):
        r = 1.0
        for Lmin, x in sorted((self.obiekty[k].get("rabat") or {}).items()):
            if L >= int(Lmin):
                r = float(x)
        return r

    def cena_jak_tydzien(self, k, d, obs=None, osoby=2):
        """Cena nocy „jak przy pobycie tygodniowym” (tak ją liczy silnik): noc × rabat(7) + opłata / 7."""
        return self.cena_nocy(k, d, obs, osoby) * self.rabat(k, 7) + float(self.obiekty[k].get("oplata", 0)) / 7

    def wolne(self, k, d, obs):
        n = int(self.obiekty[k].get("lokale", 4))
        for z in self._zmiany("wolne", k, obs, d=d):
            n = int(z["lokale"])
        for _ in self._zmiany("brak_oferty", k, obs, d=d):
            n = 0
        return n

    def cena_pobytu(self, k, ci, L, obs, osoby=2):
        """Cena za noc pobytu (EUR, jak podaje Booking.com przez Xotelo: cały pobyt / liczba nocy)."""
        noce = [ci + timedelta(days=i) for i in range(L)]
        total = sum(self.cena_nocy(k, d, obs, osoby) for d in noce) * self.rabat(k, L)
        total += float(self.obiekty[k].get("oplata", 0))
        if noce[-1].month != ci.month:
            for z in self._zmiany("przelom", k, obs):
                total *= float(z["x"])
        return total / L

    # --- odczyty --------------------------------------------------------------------------------------
    def _wiersz(self, k, obs, ci, L, osoby, rooms):
        ts = datetime(obs.year, obs.month, obs.day, 6, 0)
        base = dict(client_id="syntetyczny", origin=ORIGIN, observed_at=ts, hotel_key=k, check_in=ci, nights=L,
                    adults=osoby, rooms=rooms, status="empty", price_eur=None, n_offers=0, offers="",
                    fx_eur_pln=None, err=None, ref=REF)
        if any(True for _ in self._zmiany("blad", k, obs, ci=ci)):
            return dict(base, status="error", err="HTTP 500 (scenariusz)")
        noce = [ci + timedelta(days=i) for i in range(L)]
        free = min(self.wolne(k, d, obs) for d in noce)
        if L < int(self.obiekty[k].get("min_pobyt", 1)) or free < rooms:
            return base
        p = round(self.cena_pobytu(k, ci, L, obs, osoby), 2)
        offers = f"Booking.com={p:g}"
        for z in self._zmiany("agoda", k, obs):
            offers = f"Agoda.com={round(p * float(z['x']), 2):g}|" + offers
        return dict(base, status="ok", price_eur=p, n_offers=offers.count("=") , offers=offers)

    def wiersze(self):
        out = []
        for obs in self.odczyty:
            for k in self.obiekty:
                for ci in daterange(self.od, self.do):
                    for L in self.dlugosci:
                        for osoby in self.osoby:
                            out.append(self._wiersz(k, obs, ci, L, osoby, 1))
                    if self.sonda and 7 in self.dlugosci:
                        for rooms in range(2, 9):
                            out.append(self._wiersz(k, obs, ci, 7, 2, rooms))
        return out

    def zapisz(self, data):
        """Zapisuje odczyty do magazynu w folderze data i zwraca połączenie DuckDB."""
        from portier import warehouse
        warehouse.write_origin("rate_obs", ORIGIN, self.wiersze(), data=str(data))
        return warehouse.connect(str(data))


def losowy(seed, noce=35):
    """Losowy, ale powtarzalny (stałe ziarno) rynek do testów niezmienników: 3–6 konkurentów, różne ceny,
    dopłaty weekendowe, opłaty za pobyt, wolne lokale, czasem hotel i losowe zmiany cen w części sezonu."""
    import random
    rnd = random.Random(seed)
    od = date(2027, 6, 1) + timedelta(days=rnd.randrange(0, 60))
    do = od + timedelta(days=noce - 1)
    ob = {"own": {"cena": rnd.randrange(110, 220), "weekend": rnd.choice([1.0, 1.0, 1.1])}}
    for i in range(rnd.randrange(3, 7)):
        ob[f"k{i}"] = {"cena": rnd.randrange(80, 240), "weekend": rnd.choice([1.0, 1.15, 1.3]),
                       "oplata": rnd.choice([0, 0, 0, 50, 65]), "lokale": rnd.randrange(2, 7)}
    if rnd.random() < 0.6:
        ob["h"] = {"cena": rnd.randrange(250, 400), "rola": "hotel"}
    zm = []
    for _ in range(rnd.randrange(0, 4)):
        a = od + timedelta(days=rnd.randrange(0, noce - 7))
        zm.append({"typ": rnd.choice(["cena", "cena", "wolne"]),
                   "obiekty": rnd.sample([k for k in ob if k.startswith("k")], rnd.randrange(1, 3)),
                   "noce": [a.isoformat(), (a + timedelta(days=rnd.randrange(2, 9))).isoformat()],
                   "x": rnd.choice([0.8, 0.9, 1.1, 1.25]), "lokale": rnd.randrange(0, 2)})
    return {"sezon": {"od": od.isoformat(), "do": do.isoformat()}, "dlugosci": [1, 2, 7], "sonda": True,
            "obiekty": ob, "zmiany": zm, "szczyt": ["2027-06-26", "2027-08-29"]}
