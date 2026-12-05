"""Pozycja właściciela wobec rynku (strategia cen 2026-12-05, etap 2).

Cena startowa to obecny cennik właściciela. Ten moduł go nie zmienia, tylko mierzy, gdzie stoi wobec
bezpośredniej konkurencji, i wskazuje rozbieżności do decyzji właściciela.

Zasady pomiaru:
- tylko Booking.com (wiersze z pricing.latest), lokal 1 (rooms = 1);
- ten sam dzień przyjazdu, ta sama liczba osób i ta sama długość pobytu;
- długość pobytu = minimalny pobyt właściciela w danym miesiącu (mediana dni przyjazdu), bo właśnie taki
  pobyt sprzedaje; cena za noc = cena całego pobytu / liczba nocy (tak podaje ją Xotelo; zawiera stałe
  opłaty za pobyt);
- pobyt nie może przechodzić przez przełom miesiąca (liczony osobno);
- cena rynku = mediana ważona podobieństwem z co najmniej 3 konkurentów (bez hoteli) danego dnia;
- miesiąc = mediana dni; ukryty, gdy dni jest mniej niż 3; zawsze podajemy n.
"""
import statistics
from datetime import timedelta

MIN_COMPS = 3
MIN_DAYS = 3
ODCHYLENIE = 0.10      # miesiąc odstaje, gdy jego pozycja różni się od pozycji sezonu o ponad 10 pkt proc.
ROZNICA_2_4 = 0.15     # przy 2 osobach odstajesz wyraźnie bardziej niż przy 4 (cena za lokal, nie za osobę)


def weighted_median(vals):
    """vals: lista (wartość, waga). Mediana ważona; przy równych wagach zwykła mediana."""
    vals = sorted((v, w) for v, w in vals if w > 0)
    if not vals:
        return None
    if len({w for _, w in vals}) == 1:
        return statistics.median(v for v, _ in vals)
    tot = sum(w for _, w in vals)
    acc = 0.0
    for i, (v, w) in enumerate(vals):
        acc += w
        if acc > tot / 2:
            return v
        if abs(acc - tot / 2) < 1e-9:
            return (v + vals[i + 1][0]) / 2
    return vals[-1][0]


def _index(rows):
    """rows z pricing.latest: (hotel_key, check_in, nights, adults, rooms, status, price_eur, ref, observed_at)."""
    ok = {}
    for hk, ci, L, ad, rm, st, p, *_ in rows:
        if rm == 1 and st == "ok" and p:
            ok[(hk, ci, L, ad)] = p
    return ok


def min_stay_by_month(ok, own):
    """Minimalny pobyt właściciela w każdym miesiącu: mediana najkrótszego dostępnego pobytu dni przyjazdu
    (2 osoby). Najkrótszy pobyt z ofertą to najlepsze, co widać na Booking.com."""
    per_day = {}
    for hk, ci, L, ad in ok:
        if hk == own and ad == 2:
            per_day[ci] = min(per_day.get(ci, 99), L)
    by_m = {}
    for ci, L in per_day.items():
        by_m.setdefault(ci.month, []).append(L)
    return {m: int(statistics.median(v)) for m, v in by_m.items()}


def pozycja(rows, own, comps, weights=None, fx=1.0, months=None, adults=(2, 4)):
    ok = _index(rows)
    wt = (lambda hk: 1.0) if weights is None else (lambda hk: float(weights.get(hk, 0.5)))
    ms = min_stay_by_month(ok, own)
    Ls_all = sorted({L for _, _, L, _ in ok})
    months = sorted(months or ms)
    out = []
    for m in months:
        target = ms.get(m)
        if target is None:
            continue
        # najbliższa długość >= minimalnego pobytu, dla której mamy dane właściciela w tym miesiącu
        cand = [L for L in Ls_all if L >= target and any(hk == own and ci.month == m and LL == L
                                                          for hk, ci, LL, _ in ok)]
        if not cand:
            continue
        L = cand[0]
        row = {"miesiac": m, "noce": L, "min_pobyt": target}
        for ad in adults:
            days = []
            for (hk, ci, LL, a), p in ok.items():
                if hk != own or LL != L or a != ad or ci.month != m:
                    continue
                if (ci + timedelta(days=L - 1)).month != m:
                    continue
                mk = [(ok[(c, ci, L, ad)], wt(c)) for c in comps if (c, ci, L, ad) in ok]
                if len(mk) < MIN_COMPS:
                    continue
                med = weighted_median(mk)
                days.append((p / med, p, med, len(mk)))   # Xotelo podaje cenę pobytu / liczba nocy
            if len(days) >= MIN_DAYS:
                row[f"os{ad}"] = {
                    "pozycja": round(statistics.median(d[0] for d in days) - 1, 3),
                    "ty_pln": round(statistics.median(d[1] for d in days) * fx),
                    "rynek_pln": round(statistics.median(d[2] for d in days) * fx),
                    "dni": len(days),
                    "obiekty": int(statistics.median(d[3] for d in days)),
                }
        out.append(row)

    sezon = {}
    for ad in adults:
        v = [r[f"os{ad}"]["pozycja"] for r in out if f"os{ad}" in r]
        if v:
            sezon[ad] = round(statistics.median(v), 3)
    return {"miesiace": out, "sezon": sezon, "zalecenia": zalecenia(out, sezon)}


def noce(n):
    return "noc" if n == 1 else "noce" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "nocy"


MNF = ["Styczeń", "Luty", "Marzec", "Kwiecień", "Maj", "Czerwiec", "Lipiec", "Sierpień", "Wrzesień",
       "Październik", "Listopad", "Grudzień"]



def zalecenia(rows, sezon):
    """Rozbieżności do decyzji właściciela. Nic nie zmieniamy automatycznie."""
    out = []
    ref_ad = 4 if 4 in sezon else 2
    s = sezon.get(ref_ad)
    for r in rows:
        x = r.get(f"os{ref_ad}")
        if s is None or not x:
            continue
        d = x["pozycja"] - s
        if abs(d) > ODCHYLENIE:
            kier = "taniej" if d < 0 else "drożej"
            out.append((
                f"{MNF[r['miesiac'] - 1]}: wyraźnie {kier} niż w reszcie sezonu ({x['pozycja']:+.0%} wobec {s:+.0%})",
                f"Wobec rynku jesteś tu na {x['pozycja']:+.0%}, a w całym sezonie na {s:+.0%} "
                f"({ref_ad} osoby, pobyt {r['noce']} {noce(r['noce'])}, {x['dni']} dni przyjazdu, mediana {x['obiekty']} obiektów). "
                f"Ty {x['ty_pln']} zł za noc, rynek {x['rynek_pln']} zł. "
                + ("Jeśli to nie celowa promocja, możesz podnieść cennik w tym miesiącu."
                   if d < 0 else "Jeśli noce w tym miesiącu sprzedają się wolno, to pierwszy kandydat do obniżki.")))
    for r in rows:
        a, b = r.get("os2"), r.get("os4")
        if a and b and a["pozycja"] - b["pozycja"] > ROZNICA_2_4:
            out.append((
                f"{MNF[r['miesiac'] - 1]}: dla par Twoja cena odstaje bardziej niż dla rodzin",
                f"Przy 2 osobach {a['pozycja']:+.0%} wobec rynku, przy 4 osobach {b['pozycja']:+.0%} "
                f"(pobyt {r['noce']} {noce(r['noce'])}, n = {a['dni']} i {b['dni']} dni). Konkurencja przy 2 osobach pokazuje "
                "mniejsze, tańsze lokale albo cenę za osobę. Możesz rozważyć niższą cenę dla 2 osób."))
    return out
