"""Raport HTML „Kto jest Twoją konkurencją” (jeden plik, bez zależności zewnętrznych)."""
import html
from datetime import date
from pathlib import Path

MG = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września",
      "października", "listopada", "grudnia"]
KLASY = {
    "bezposrednia": ("Bezpośrednia konkurencja", "#1f7a4d", "#e5f4e4"),
    "posrednia": ("Konkurencja pośrednia", "#8a5a00", "#f9eeda"),
    "brak_danych": ("Za mało danych", "#555", "#f0efec"),
    "punkt_odniesienia": ("Punkt odniesienia", "#2b5ea8", "#e7f1fb"),
    "nieporownywalny": ("Nieporównywalny", "#8b2e2e", "#fbebeb"),
}
AKW = {"morze": "morza", "zatoka": "zatoki", "posrodku": "obu brzegów podobnie"}


def dpl(iso):
    d = date.fromisoformat(iso[:10])
    return f"{d.day} {MG[d.month - 1]} {d.year} r."


def m(v):
    if v is None:
        return "–"
    return f"{v} m" if v < 1000 else f"{v / 1000:.1f} km".replace(".", ",")


def e(x):
    return html.escape(str(x))


def chip(k):
    n, fg, bg = KLASY[k]
    return f'<span class="chip" style="color:{fg};background:{bg}">{n}</span>'


def wiersz(o):
    rel = o.get("wzgledem_ciebie")
    rel_txt = "–" if rel is None else f"{rel * 100:+.0f}%".replace("-", "−")
    zg = o.get("zgodnosc_cen")
    zg_txt = "–" if zg is None else f"{zg:.2f}".replace(".", ",")
    dlaczego = ""
    if o.get("podobne"):
        dlaczego += "<b>Podobny:</b> " + e("; ".join(o["podobne"])) + ". "
    if o.get("rozne"):
        dlaczego += "<b>Różni się:</b> " + e("; ".join(o["rozne"])) + ". "
    if o.get("brak_sprzedazy"):
        dlaczego += "Nie sprzedaje jeszcze sezonu. "
    if o.get("wstepna"):
        dlaczego += f"Ocena wstępna: karta wypełniona w {round(100 * (o.get('karta') or 0))}%. "
    if o.get("powod"):
        dlaczego += f"<i>{e(o['powod'])}</i>"
    wyn = "–" if o.get("wynik") is None else f"{o['wynik']}"
    return (f"<tr><td><b>{e(o['name'])}</b><div class='sub'>{e(o.get('typ') or 'typ nieznany')}</div></td>"
            f"<td>{chip(o['klasa'])}</td>"
            f"<td class='num'>{wyn}<div class='sub'>pewność {round(100 * o['pewnosc'])}%</div></td>"
            f"<td class='num'>{m(o.get('odl_od_obiektu'))}</td>"
            f"<td class='num'>{m(o.get('odl_morze'))} / {m(o.get('odl_zatoka'))}</td>"
            f"<td class='num'>{m(o.get('odl_tory'))}</td>"
            f"<td class='num'>{rel_txt}</td><td class='num'>{zg_txt}</td>"
            f"<td class='why'>{dlaczego}</td></tr>")


def render(res, out):
    own = res["own"]
    mon = [o for o in res["obiekty"] if o["monitorowany"]]
    kand = [o for o in res["obiekty"] if not o["monitorowany"] and o["klasa"] == "bezposrednia"][:8]
    nb = sum(1 for o in mon if o["klasa"] == "bezposrednia")
    head = ("<tr><th>Obiekt</th><th>Klasa</th><th>Wynik</th><th>Od Ciebie</th><th>Brzeg morza / zatoki</th>"
            "<th>Tory</th><th>Cena sezonu względem Ciebie</th><th>Zgodność sezonowości cen</th><th>Dlaczego</th></tr>")
    kand_rows = "".join(
        f"<tr><td><b>{e(o['name'])}</b><div class='sub'>{e(o.get('typ') or '')}</div></td><td class='num'>{o['wynik']}</td>"
        f"<td class='num'>{m(o.get('odl_od_obiektu'))}</td><td class='num'>{m(o.get('odl_morze'))} / {m(o.get('odl_zatoka'))}</td>"
        f"<td class='num'>{o.get('opinie_tripadvisor', 0)}</td><td class='key'>{e(o['key'])}</td></tr>" for o in kand)
    lista = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    doc = f"""<!DOCTYPE html><html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Kto jest Twoją konkurencją · {e(own['name'])}</title>
<style>
body{{font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1d1d1b;margin:0;background:#faf9f7}}
main{{max-width:1180px;margin:0 auto;padding:32px 20px 60px}}
h1{{font-size:28px;margin:0 0 4px}} h2{{font-size:19px;margin:36px 0 8px}}
.lead{{font-size:16px;max-width:820px}} .muted,.sub{{color:#6b6b66}} .sub{{font-size:12.5px}}
.card{{background:#fff;border:1px solid #e6e4df;border-radius:12px;padding:16px 18px;margin:14px 0}}
.facts{{display:flex;flex-wrap:wrap;gap:12px}} .fact{{background:#fff;border:1px solid #e6e4df;border-radius:10px;padding:10px 14px;min-width:150px}}
.fact b{{display:block;font-size:20px}}
.tw{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;background:#fff;border:1px solid #e6e4df;border-radius:12px}}
th,td{{text-align:left;padding:9px 10px;border-bottom:1px solid #eeece8;vertical-align:top}} th{{font-size:12.5px;color:#6b6b66;font-weight:600}}
td.num{{white-space:nowrap}} td.why{{font-size:13px;min-width:280px}} td.key{{font:12px ui-monospace,monospace;color:#6b6b66}}
.chip{{display:inline-block;border-radius:999px;padding:2px 9px;font-size:12.5px;font-weight:600;white-space:nowrap}}
ul{{margin:6px 0 0 18px;padding:0}}
</style></head><body><main>
<h1>Kto jest Twoją konkurencją</h1>
<div class="muted">{e(own['name'])} · {e(res['miejscowosc'])} · przygotowano {dpl(res['przygotowano'])}</div>
<p class="lead">Wśród {len(mon)} monitorowanych obiektów {nb} to bezpośrednia konkurencja. Ocena opiera się na danych zebranych
automatycznie (położenie, typ obiektu, oferty i zasady sprzedaży), więc ma niską pewność: brakuje ocen z Booking.com, udogodnień, widoku i standardu.
Wynik od 70 oznacza bezpośrednią konkurencję, od 50 pośrednią. Hotele traktujemy jako punkt odniesienia.</p>
<div class="facts">
<div class="fact"><span class="muted">Brzeg morza</span><b>{m(own.get('odl_morze'))}</b><span class="sub">w linii prostej</span></div>
<div class="fact"><span class="muted">Brzeg zatoki</span><b>{m(own.get('odl_zatoka'))}</b><span class="sub">w linii prostej</span></div>
<div class="fact"><span class="muted">Tory kolejowe</span><b>{m(own.get('odl_tory'))}</b><span class="sub">najbliższy odcinek</span></div>
<div class="fact"><span class="muted">Typowa cena nocy w sezonie</span><b>{own.get('mediana_pln') or '–'} zł</b><span class="sub">2 osoby, Booking.com</span></div>
</div>
<h2>Monitorowane obiekty</h2>
<div class="tw"><table>{head}{''.join(wiersz(o) for o in mon)}</table></div>
<p class="sub">„Cena sezonu względem Ciebie”: mediana ceny nocy w sezonie dla 2 osób w porównaniu z Twoją. „Zgodność sezonowości cen”:
korelacja cen noc po nocy (1 = ceny rosną i spadają w tych samych terminach), liczona przy co najmniej 20 wspólnych nocach.
Obie wartości są tylko kontrolą i nie wchodzą do wyniku. Odległości liczymy w linii prostej, nie pieszo.</p>
<h2>Warto rozważyć do monitoringu</h2>
<p>Obiekty z listy miejscowości do 1 km od Ciebie, które po samym położeniu i typie wyglądają na bezpośrednią konkurencję.
Przed dodaniem warto sprawdzić, czy sprzedają przez Booking.com i czy mają apartamenty podobnej wielkości.</p>
<div class="tw"><table><tr><th>Obiekt</th><th>Wynik</th><th>Od Ciebie</th><th>Brzeg morza / zatoki</th><th>Opinie Tripadvisor</th><th>Klucz do config.yml</th></tr>{kand_rows}</table></div>
<h2>Jak wynik wpływa na ceny</h2>
<div class="card">Silnik cen liczy cenę rynku i wolne miejsca z wagami: bezpośrednia konkurencja waży 1, pośrednia 0,5,
a obiekty bez wystarczających danych 0,5. Hotele i obiekty nieporównywalne nie wchodzą do mediany; hotele dają osobny sygnał.
Gdy w danym terminie sprzedają mniej niż 3 obiekty z wagą, silnik liczy wszystkich po równo, tak jak przed profilem.</div>
<h2>Na czym opiera się ocena</h2>
<div class="card"><b>Zbierane automatycznie:</b><ul>{lista(res['cechy_auto'])}</ul></div>
<div class="card"><b>Z karty obiektu (wypełniana ręcznie z Booking.com, ok. 10 minut na obiekt):</b><ul>{lista(res['cechy_reczne'])}</ul>
Dopóki karta Twojego obiektu i konkurenta nie jest wypełniona co najmniej w 80%, wynik jest wstępny. Karta Twojego obiektu: {round(100 * (res.get('karta_wlasna') or 0))}%.</div>
<p class="sub">Źródła: lista obiektów z Xotelo (dane z serwisu Tripadvisor), pobrana {dpl(res['dane']['xotelo'] or res['przygotowano'])};
brzeg, tory i drogi z OpenStreetMap (© autorzy OpenStreetMap, licencja ODbL), pobrane {dpl(res['dane']['osm'] or res['przygotowano'])};
ceny z monitoringu SmartPortier. Katalog cech w wersji {res['katalog_wersja']}.</p>
</main></body></html>"""
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(doc, encoding="utf-8")
