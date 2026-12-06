"""Ustawienia ceny: składniki, trzy stany i trzy poziomy (plan „Ceny dynamiczne: wnioski z Wheelhouse”, etap A).

Cena nocy składa się ze składników (rynek, podaż, wydarzenia, pogoda, dzień tygodnia...). Każdy składnik ma:

- stan: ``auto`` (liczymy z danych, domyślnie), ``zasada`` (właściciel wpisuje własną wartość, silnik jej nie
  zmienia) albo ``wylaczony`` (nie wpływa na cenę),
- poziom (tylko w stanie ``auto``): ``ostrozny`` / ``zalecany`` / ``odwazny``; brak poziomu = poziom ogólny obiektu.

Plik klienta (``pricing``)::

    pricing:
      profile: zalecany            # poziom ogólny; stare nazwy lagodny/zrownowazony/agresywny nadal działają
      skladniki:
        rynek: {poziom: odwazny}
        pogoda: {stan: wylaczony}
        dzien_tygodnia: {stan: zasada, wartosci: {pt: 8, sob: 12}}     # % względem ceny obecnej
        sezon: {stan: zasada, wartosci: {cze: -5, wrz: -8}}             # % na miesiąc, ponad cenę obecną

Korekty wybranych dni (``pricing.korekty``), lista; przy nakładaniu się wygrywa późniejsza pozycja::

      korekty:
        - {od: 2027-07-09, do: 2027-07-11, rodzaj: procent, wartosc: 10, powod: "Regaty", wygasa: 2027-06-30}
        - {od: 2027-08-14, do: 2027-08-15, rodzaj: stala, wartosc: 990, powod: "Długi weekend"}
        - {od: 2027-06-01, do: 2027-06-03, rodzaj: zamrozenie, powod: "Grupa pyta o te dni"}

``procent`` = cena z silnika ± % (dalej reaguje na rynek, granice min/max obowiązują), ``stala`` = dokładnie
ta cena, ``zamrozenie`` = zostaje cena obecna. Po dacie ``wygasa`` (albo po ``do``) korekta przestaje działać.

Bez sekcji ``skladniki`` i ``korekty`` wynik jest dokładnie taki sam jak przed wprowadzeniem składników (test w
``tests/test_ustawienia.py`` i wzorce na prawdziwych danych). Dawne przełączniki ``pricing.signals``
(market_price, market_supply, own_pace, weather, events, benchmark) nadal działają: ``false`` = składnik wyłączony.

Wartości zasad właściciela nie są mnożone przez siłę poziomu ani obcinane limitem zmiany: to decyzja właściciela.
Limit zmiany i granice min/max dotyczą części liczonej automatycznie; granice min/max obcinają też wynik końcowy.
"""

POZIOMY = {
    "ostrozny": {"label": "Ostrożny", "strength": 0.5, "max_change": 0.10, "alert_pct": 0.10, "alert_pln": 50},
    "zalecany": {"label": "Zalecany", "strength": 1.0, "max_change": 0.20, "alert_pct": 0.08, "alert_pln": 40},
    "odwazny": {"label": "Odważny", "strength": 1.5, "max_change": 0.30, "alert_pct": 0.05, "alert_pln": 30},
}
# dawne nazwy profili (do 2026-12-06) i warianty z polskimi znakami
ALIASY = {"lagodny": "ostrozny", "łagodny": "ostrozny", "zrownowazony": "zalecany", "zrównoważony": "zalecany",
          "agresywny": "odwazny", "ostrożny": "ostrozny", "odważny": "odwazny"}
DOMYSLNY = "zalecany"

STANY = ("auto", "zasada", "wylaczony")

# Składniki ceny. sygnaly = klucze sygnałów silnika (pricing.build, sygnaly/*), zasada = rodzaj reguły właściciela
# (None = składnik nie ma reguły ręcznej), gotowy = False dla składników z planu, których silnik jeszcze nie liczy.
SKLADNIKI = [
    {"id": "sezon", "nazwa": "Sezon", "grupa": "Cena", "sygnaly": [], "zasada": "miesiace", "stary": None,
     "opis": "Automatycznie: sezon jest w Twoim cenniku, a rynek koryguje go noc po nocy. "
             "Własna zasada: dodatkowy % na wybrane miesiące."},
    {"id": "dzien_tygodnia", "nazwa": "Dzień tygodnia", "grupa": "Cena", "sygnaly": ["weekend"],
     "zasada": "dni_tygodnia", "stary": None,
     "opis": "Automatycznie: dopłata za piątek i sobotę zmierzona u konkurencji. Własna zasada: % na każdy dzień."},
    {"id": "rynek", "nazwa": "Ceny konkurencji", "grupa": "Popyt", "sygnaly": ["rynek"], "zasada": None,
     "stary": "market_price", "opis": "Konkurencja drożeje albo tanieje na dany termin względem swojej normy."},
    {"id": "podaz", "nazwa": "Wolne miejsca w okolicy", "grupa": "Popyt", "sygnaly": ["podaz"], "zasada": None,
     "stary": "market_supply", "opis": "Mniej wolnych miejsc u konkurencji niż zwykle w tym miesiącu = wyższa cena."},
    {"id": "hotele", "nazwa": "Duże hotele", "grupa": "Popyt", "sygnaly": ["benchmark"], "zasada": None,
     "stary": "benchmark", "opis": "Duży hotel wyprzedany albo wyraźnie drożej niż zwykle."},
    {"id": "wydarzenia", "nazwa": "Wydarzenia i dni wolne", "grupa": "Popyt", "sygnaly": ["wydarzenie", "dni_wolne"],
     "zasada": None, "stary": "events", "opis": "Długie weekendy, ferie, wakacje w Polsce, Niemczech i Czechach, "
                                               "wydarzenia w miejscowości."},
    {"id": "pogoda", "nazwa": "Pogoda", "grupa": "Popyt", "sygnaly": ["pogoda"], "zasada": None, "stary": "weather",
     "opis": "Prognoza na najbliższe dni: ładna pogoda podnosi popyt na wolne noce."},
    {"id": "zainteresowanie", "nazwa": "Zainteresowanie w internecie", "grupa": "Popyt", "sygnaly": ["trends", "gus"],
     "zasada": None, "stary": None,
     "opis": "Google Trends i dane GUS. Na razie tylko obserwujemy: nie zmieniają ceny, dopóki nie potwierdzimy, "
             "że przewidują popyt."},
    {"id": "tempo", "nazwa": "Tempo sprzedaży", "grupa": "Czas", "sygnaly": ["tempo"], "zasada": None,
     "stary": "own_pace", "opis": "Jak szybko sprzedają się Twoje noce. Dziś przybliżenie z Booking.com; "
                                  "po podłączeniu kalendarza: prawdziwe obłożenie."},
    {"id": "wyprzedzenie", "nazwa": "Wyprzedzenie rezerwacji", "grupa": "Czas", "sygnaly": [], "zasada": None,
     "stary": "last_minute", "gotowy": False,
     "opis": "Ostatnia chwila i daleka przyszłość jako jedna krzywa. W przygotowaniu (etap B)."},
    {"id": "luki", "nazwa": "Luki między rezerwacjami", "grupa": "Czas", "sygnaly": [], "zasada": None,
     "stary": "gap_filler", "gotowy": False,
     "opis": "Krótszy pobyt i rabat na luki krótsze niż minimalny pobyt. W przygotowaniu (etap B, wymaga kalendarza)."},
    {"id": "min_pobyt", "nazwa": "Minimalny pobyt", "grupa": "Pobyt", "sygnaly": [], "zasada": None, "stary": None,
     "gotowy": False, "opis": "Minimalny pobyt dopasowany do okresu i terminu. W przygotowaniu (etap B)."},
]
PO_ID = {s["id"]: s for s in SKLADNIKI}
SYGNAL_DO_SKLADNIKA = {k: s["id"] for s in SKLADNIKI for k in s["sygnaly"]}

MIESIACE = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paz", "lis", "gru"]
MIESIACE_PELNE = ["styczen", "luty", "marzec", "kwiecien", "maj", "czerwiec", "lipiec", "sierpien", "wrzesien",
                  "pazdziernik", "listopad", "grudzien"]
DNI = ["pon", "wt", "sr", "czw", "pt", "sob", "nd"]
DNI_PELNE = {"poniedzialek": "pon", "wtorek": "wt", "sroda": "sr", "czwartek": "czw", "piatek": "pt",
             "sobota": "sob", "niedziela": "nd"}
_ZNAKI = str.maketrans("ąćęłńóśźż", "acelnoszz")


class BladUstawien(ValueError):
    pass


def poziom(nazwa):
    """Nazwa poziomu po ujednoliceniu (stare nazwy profili też). Nieznana nazwa = błąd."""
    k = str(nazwa or DOMYSLNY).strip().lower()
    k = ALIASY.get(k, k)
    if k not in POZIOMY:
        raise BladUstawien(f"nieznany poziom „{nazwa}” (możliwe: {', '.join(POZIOMY)})")
    return k


def _klucz(x):
    return str(x).strip().lower().translate(_ZNAKI)


def _wartosci(rodzaj, raw, sid):
    """Zasada właściciela → słownik {numer miesiąca 1-12 | numer dnia 0-6: ułamek}."""
    nazwy = MIESIACE if rodzaj == "miesiace" else DNI
    out = {}
    for k, v in (raw or {}).items():
        kk = _klucz(k)
        kk = DNI_PELNE.get(kk, kk) if rodzaj == "dni_tygodnia" else kk
        if isinstance(k, int) or kk.isdigit():
            i = int(kk) - 1                       # miesiące 1-12, dni 1 = poniedziałek ... 7 = niedziela
        elif rodzaj == "miesiace" and kk in MIESIACE_PELNE:
            i = MIESIACE_PELNE.index(kk)
        elif kk in nazwy:
            i = nazwy.index(kk)
        else:
            raise BladUstawien(f"składnik {sid}: nieznany klucz „{k}” (użyj: {', '.join(nazwy)})")
        if not 0 <= i < len(nazwy):
            raise BladUstawien(f"składnik {sid}: klucz „{k}” poza zakresem")
        x = float(v) / 100.0
        if not -0.5 <= x <= 1.0:
            raise BladUstawien(f"składnik {sid}: wartość {v}% poza zakresem -50..+100")
        out[i + (1 if rodzaj == "miesiace" else 0)] = x
    if not out:
        raise BladUstawien(f"składnik {sid}: stan „zasada” wymaga pola wartosci")
    return out


RODZAJE_KOREKT = {"procent": "Twoja korekta", "stala": "Twoja stała cena", "zamrozenie": "Zamrożona cena"}


def _data(x, gdzie):
    from datetime import date
    if isinstance(x, date):
        return x
    try:
        return date.fromisoformat(str(x))
    except ValueError:
        raise BladUstawien(f"{gdzie}: nieprawidłowa data „{x}” (format RRRR-MM-DD)")


def _korekty(raw, dzis=None):
    """Lista korekt z pliku klienta → {data ISO: korekta}; wygasłe pomijamy, późniejsza pozycja wygrywa."""
    from datetime import timedelta
    out = {}
    for i, k in enumerate(raw or [], 1):
        gdzie = f"korekta {i}"
        if not isinstance(k, dict):
            raise BladUstawien(f"{gdzie}: oczekiwano słownika z polami od, do, rodzaj")
        rodzaj = k.get("rodzaj")
        if rodzaj not in RODZAJE_KOREKT:
            raise BladUstawien(f"{gdzie}: nieznany rodzaj „{rodzaj}” (możliwe: {', '.join(RODZAJE_KOREKT)})")
        od = _data(k.get("od"), gdzie)
        do = _data(k.get("do", k.get("od")), gdzie)
        if do < od:
            raise BladUstawien(f"{gdzie}: data „do” wcześniejsza niż „od”")
        item = {"rodzaj": rodzaj, "powod": str(k.get("powod") or "").strip(), "od": od.isoformat(), "do": do.isoformat()}
        if rodzaj == "procent":
            x = float(k.get("wartosc", 0)) / 100.0
            if not -0.5 <= x <= 1.0 or x == 0:
                raise BladUstawien(f"{gdzie}: wartość procentowa musi być od -50 do +100 i różna od 0")
            item["wartosc"] = x
        elif rodzaj == "stala":
            v = k.get("wartosc")
            if not isinstance(v, (int, float)) or v <= 0:
                raise BladUstawien(f"{gdzie}: stała cena wymaga dodatniej wartości w zł")
            item["wartosc"] = int(round(v))
        wyg = _data(k["wygasa"], gdzie) if k.get("wygasa") else do
        if dzis is not None and wyg < dzis:
            continue
        d = od
        while d <= do:
            out[d.isoformat()] = item
            d += timedelta(days=1)
    return out


def z_klienta(client, dzis=None):
    """Ustawienia z pliku klienta (sekcja pricing). Zwraca słownik gotowy dla wyceny.

    {"poziom": "zalecany", "skladniki": {id: {"stan", "poziom", "wartosci"}}, "domyslne": bool}
    ``domyslne`` = True, gdy żaden składnik nie odbiega od ustawień domyślnych (wynik jak przed zmianą).
    """
    pr = (client or {}).get("pricing") or {}
    ogolny = poziom(pr.get("profile"))
    stare = pr.get("signals") or {}
    raw = pr.get("skladniki") or {}
    nieznane = sorted(set(raw) - set(PO_ID))
    if nieznane:
        raise BladUstawien(f"nieznane składniki: {', '.join(nieznane)} (możliwe: {', '.join(PO_ID)})")
    out = {}
    for s in SKLADNIKI:
        cfg = raw.get(s["id"]) or {}
        stan = cfg.get("stan")
        if stan is None:
            stan = "wylaczony" if (s["stary"] and stare.get(s["stary"]) is False) or s.get("gotowy") is False else "auto"
        if stan not in STANY:
            raise BladUstawien(f"składnik {s['id']}: nieznany stan „{stan}” (możliwe: {', '.join(STANY)})")
        if s.get("gotowy") is False and stan != "wylaczony":
            raise BladUstawien(f"składnik {s['id']} jest jeszcze w przygotowaniu: zostaw stan wylaczony")
        if stan == "zasada" and not s["zasada"]:
            raise BladUstawien(f"składnik {s['id']} nie ma zasady ręcznej: możliwe stany auto albo wylaczony")
        item = {"stan": stan, "poziom": poziom(cfg["poziom"]) if cfg.get("poziom") else None}
        if stan == "zasada":
            item["wartosci"] = _wartosci(s["zasada"], cfg.get("wartosci"), s["id"])
        out[s["id"]] = item
    domyslne = all(v["stan"] == "auto" and v["poziom"] is None
                   for k, v in out.items() if PO_ID[k].get("gotowy", True))
    kor = _korekty(pr.get("korekty"), dzis)
    return {"poziom": ogolny, "skladniki": out, "korekty": kor, "domyslne": domyslne and not kor}


def opis(ust):
    """Licznik i lista do raportu: ile składników liczymy automatycznie."""
    gotowe = [s for s in SKLADNIKI if s.get("gotowy", True)]
    auto = [s for s in gotowe if ust["skladniki"][s["id"]]["stan"] == "auto"]
    kor = {}
    for d, k in sorted((ust.get("korekty") or {}).items()):
        kor.setdefault((k["od"], k["do"], k["rodzaj"]), {**k, "noce": 0})["noce"] += 1
    return {"auto": len(auto), "wszystkie": len(gotowe), "poziom": ust["poziom"],
            "korekty": [{kk: (round(v * 100) if kk == "wartosc" and k["rodzaj"] == "procent" else v)
                         for kk, v in k.items()} for k in kor.values()],
            "lista": [{"id": s["id"], "nazwa": s["nazwa"], "grupa": s["grupa"], "opis": s["opis"],
                       "gotowy": s.get("gotowy", True), **{k: v for k, v in ust["skladniki"][s["id"]].items()
                                                           if k != "wartosci"},
                       "wartosci": {str(k): round(v * 100, 1) for k, v in
                                    (ust["skladniki"][s["id"]].get("wartosci") or {}).items()}}
                      for s in SKLADNIKI]}


def wycena(night, ust=None, poziom_ogolny=None, rounding=10, min_pln=None, max_pln=None):
    """Propozycja ceny nocy ze składnikami. Zwraca słownik z ceną, sumą zmian i wkładem każdego składnika.

    ust = wynik z_klienta() albo None (wszystkie składniki automatycznie, poziom ogólny = poziom_ogolny).
    poziom_ogolny nadpisuje poziom ogólny z ustawień (przełącznik poziomu w raporcie).
    """
    if ust is None:
        ust = {"poziom": DOMYSLNY, "skladniki": {}}
    og = poziom(poziom_ogolny or ust["poziom"])
    P = POZIOMY[og]
    cur = night["current_pln"]
    po_sile, zasady, wklad = {}, 0.0, []
    for s in night.get("signals", []):
        sid = SYGNAL_DO_SKLADNIKA.get(s.get("key"))
        cfg = ust["skladniki"].get(sid, {}) if sid else {}
        stan = cfg.get("stan", "auto")
        if stan != "auto":
            wklad.append({"skladnik": sid, "key": s.get("key"), "label": s.get("label"), "pct": 0.0, "pominiety": stan})
            continue
        sila = POZIOMY[cfg["poziom"]]["strength"] if cfg.get("poziom") else P["strength"]
        x = s["pct"] * sila
        po_sile.setdefault(sila, []).append(s["pct"])   # sum() z listy, potem mnożenie: co do bitu jak dawniej
        wklad.append({"skladnik": sid, "key": s.get("key"), "label": s.get("label"), "pct": x})
    for sid, cfg in ust["skladniki"].items():
        if cfg["stan"] != "zasada":
            continue
        rodzaj = PO_ID[sid]["zasada"]
        k = night["month"] if rodzaj == "miesiace" else night["dow"]
        x = cfg["wartosci"].get(k)
        if x:
            zasady += x
            wklad.append({"skladnik": sid, "key": "zasada", "label": PO_ID[sid]["nazwa"] + " (Twoja zasada)",
                          "pct": x, "zasada": True})
    auto = sum(sum(v) * k for k, v in po_sile.items())
    auto_c = max(-P["max_change"], min(P["max_change"], auto))
    total = auto_c + zasady
    new = round(cur * (1 + total) / rounding) * rounding
    silnik = new
    kor = (ust.get("korekty") or {}).get(night.get("date"))
    if kor and kor["rodzaj"] == "procent":
        new = round(cur * (1 + total) * (1 + kor["wartosc"]) / rounding) * rounding
    przed_granica = new
    granica = None
    if min_pln and new < int(min_pln):
        new, granica = int(min_pln), "min"
    if max_pln and new > int(max_pln):
        new, granica = int(max_pln), "max"
    if kor and kor["rodzaj"] in ("stala", "zamrozenie"):
        # decyzja właściciela wygrywa z silnikiem i z granicami min/max (to on je ustala)
        new, granica = (kor["wartosc"] if kor["rodzaj"] == "stala" else cur), None
    diff = new - cur
    alert = abs(diff) >= P["alert_pln"] and abs(diff) / cur >= P["alert_pct"]
    out = {"cena": new, "suma": total, "alert": alert, "obecna": cur, "wklad": wklad,
           "limit_zmiany": auto != auto_c, "granica": granica, "poziom": og, "korekta": kor,
           "silnik": silnik}
    out["rozbicie"] = _rozbicie(out, auto, auto_c, przed_granica)
    return out


def _rozbicie(w, auto, auto_c, przed_granica):
    """Droga od ceny obecnej do propozycji w pełnych złotych; kwoty sumują się dokładnie do propozycji.

    Wkład składnika automatycznego = cena obecna × jego %; gdy zadziałał limit zmiany, wszystkie wkłady
    automatyczne skalujemy tym samym ułamkiem (limit ścina je proporcjonalnie). Zaokrąglenie do 10 zł
    i granica min/max to osobne pozycje.
    """
    cur = w["obecna"]
    kor = w.get("korekta")
    kroki = [{"krok": "obecna", "label": "Cena obecna", "zl": int(round(cur))}]
    if kor and kor["rodzaj"] in ("stala", "zamrozenie"):
        label = RODZAJE_KOREKT[kor["rodzaj"]] + (f" ({kor['powod']})" if kor.get("powod") else "")
        if w["cena"] != int(round(cur)):
            kroki.append({"krok": "korekta", "label": label, "zl": w["cena"] - int(round(cur)),
                          "opis": f"silnik proponowałby {w['silnik']} zł"})
        else:
            kroki.append({"krok": "korekta", "label": label, "zl": 0, "opis": f"silnik proponowałby {w['silnik']} zł"})
        kroki.append({"krok": "propozycja", "label": "Propozycja", "zl": w["cena"]})
        return kroki
    skala = (auto_c / auto) if auto else 1.0
    suma = 0
    for it in w["wklad"]:
        if it.get("pominiety") or not it["pct"]:
            continue
        zl = int(round(cur * it["pct"] * (1.0 if it.get("zasada") else skala)))
        if zl:
            kroki.append({"krok": "skladnik", "skladnik": it["skladnik"], "label": it["label"], "zl": zl,
                          "zasada": bool(it.get("zasada"))})
            suma += zl
    if w["limit_zmiany"]:
        kroki.append({"krok": "limit", "label": "Limit zmiany poziomu", "zl": 0,
                      "opis": (f"suma składników automatycznych {auto * 100:+.1f}% ścięta do {auto_c * 100:+.1f}%"
                               .replace(".", ",").replace("-", "−"))})
    reszta = w["silnik"] - int(round(cur)) - suma
    if reszta:
        kroki.append({"krok": "zaokraglenie", "label": "Zaokrąglenie", "zl": reszta})
    if kor and kor["rodzaj"] == "procent":
        kroki.append({"krok": "korekta", "zl": przed_granica - w["silnik"],
                      "label": f"{RODZAJE_KOREKT['procent']} {kor['wartosc'] * 100:+.0f}%".replace("-", "−")
                               + (f" ({kor['powod']})" if kor.get("powod") else "")})
    if w["granica"]:
        kroki.append({"krok": "granica", "label": "Cena minimalna" if w["granica"] == "min" else "Cena maksymalna",
                      "zl": w["cena"] - przed_granica})
    kroki.append({"krok": "propozycja", "label": "Propozycja", "zl": w["cena"]})
    return kroki


def rozbicie_tekst(w, najwyzej=3):
    """Najważniejsze składniki w złotych do powiadomienia, np. [„Rynek tanieje −30 zł”, „Pogoda +20 zł”]."""
    kr = [k for k in w["rozbicie"] if k["krok"] in ("skladnik", "granica", "korekta") and k["zl"]]
    kr.sort(key=lambda k: -abs(k["zl"]))
    return [f"{k['label']} {k['zl']:+d} zł".replace("-", "−") for k in kr[:najwyzej]]
