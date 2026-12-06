"""Pliki wzorcowe: porównanie wyniku silnika cen „przed” i „po” zmianie kodu albo danych.

Wzorzec to wynik silnika zapisany przez `python -m portier.report ... --as-of RRRR-MM-DD --json PLIK`.
Stała data „stan na” sprawia, że ten sam kod na tych samych danych daje zawsze ten sam plik.

    python -m portier.testy.wzorzec porownaj WZORZEC.json NOWY.json [--md raport.md] [--profil zalecany]
    python -m portier.testy.wzorzec sprawdz --manifest wzorce.yml --data FOLDER_DANYCH [--md raport.md]
    python -m portier.testy.wzorzec zapisz  --manifest wzorce.yml --data FOLDER_DANYCH [--tylko NAZWA]
    python -m portier.testy.wzorzec dodaj   --manifest wzorce.yml --data FOLDER_DANYCH --nazwa N \
        --klient clients/<id>.yml --as-of RRRR-MM-DD --fx 4.45 [--config config.yml]   (nowy klient)

Manifest (YAML, w prywatnym repozytorium klienta) wymienia wzorce na prawdziwych danych:

    wzorce:
      - nazwa: mikroklimat-2026-12-05
        klient: clients/mikroklimat.yml      # ścieżki względem folderu danych
        as_of: 2026-12-05
        fx: 4.449
        plik: testy/wzorce/mikroklimat-2026-12-05.json
        config: testy/wzorce/config-2026-12-05.yml   # zamrożona lista obiektów (inaczej config.yml z kodu)
        profil_konkurencji: null             # opcjonalnie zamrożona kopia wyniku profilu (wagi)
        sezon: null                          # opcjonalnie od:do zamiast sezonu z pliku klienta

Kod wyjścia: 0 = brak różnic, 1 = są różnice (opis w raporcie), 2 = błąd pliku.
Różnica nie jest błędem sama w sobie: raport mówi, które noce, o ile i z jakiego powodu się zmieniły,
a nowy wzorzec zapisuje się dopiero po akceptacji właściciela.
"""
import argparse
import json
import sys
from pathlib import Path

from portier.pricing import PROFILES, apply_profile

# pola nocy, których zmiana zmienia to, co widzi właściciel
POLA_NOCY = ("current_pln", "current_src", "closed", "sold", "own_offer", "own_free", "min_stay", "peak", "tip")
# pola zbiorcze, które zmieniają się z dnia na dzień tylko wtedy, gdy zmienią się dane albo logika
POLA_ZBIORCZE = ("scanned", "fx", "active", "benchmarks", "open", "own_rel_market", "own_rel_month",
                 "porownanie_4_osoby", "los", "weekend", "tempo_rynku", "weights", "weights_fallback_nights")


def wczytaj(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _sygnaly(n):
    return {s["key"] + ":" + s["label"]: s["pct"] for s in n.get("signals", [])}


def _granice(res):
    lim = res.get("limits") or {}
    return {"min_pln": lim.get("min_pln"), "max_pln": lim.get("max_pln")}


def porownaj(stary, nowy, profil="zalecany", rounding=10):
    """Zwraca słownik różnic: noce dodane/usunięte, zmiany rekomendacji, zmiany sygnałów, pola zbiorcze."""
    # obie strony w postaci jak z pliku JSON (klucze słowników jako tekst), żeby wynik z pamięci i z pliku
    # porównywały się tak samo
    stary, nowy = (json.loads(json.dumps(x, ensure_ascii=False)) for x in (stary, nowy))
    a = {n["date"]: n for n in stary["nights"]}
    b = {n["date"]: n for n in nowy["nights"]}
    out = {"noce_dodane": sorted(set(b) - set(a)), "noce_usuniete": sorted(set(a) - set(b)),
           "rekomendacje": [], "sygnaly": [], "pola_nocy": [], "zbiorcze": []}
    for d in sorted(set(a) & set(b)):
        x, y = a[d], b[d]
        rx, _, ax = apply_profile(x, profil, rounding, **_granice(stary))
        ry, _, ay = apply_profile(y, profil, rounding, **_granice(nowy))
        sx, sy = _sygnaly(x), _sygnaly(y)
        if rx != ry or ax != ay:
            out["rekomendacje"].append({"data": d, "przed": rx, "po": ry, "alert_przed": ax, "alert_po": ay,
                                        "obecna_przed": x["current_pln"], "obecna_po": y["current_pln"]})
        if sx != sy:
            out["sygnaly"].append({"data": d,
                                   "dodane": sorted(k for k in sy if k not in sx),
                                   "usuniete": sorted(k for k in sx if k not in sy),
                                   "zmienione": sorted(k for k in sx if k in sy and sx[k] != sy[k])})
        for f in POLA_NOCY:
            if x.get(f) != y.get(f):
                out["pola_nocy"].append({"data": d, "pole": f, "przed": x.get(f), "po": y.get(f)})
    for f in POLA_ZBIORCZE:
        if stary.get(f) != nowy.get(f):
            out["zbiorcze"].append({"pole": f, "przed": stary.get(f), "po": nowy.get(f)})
    return out


def jest_roznica(r):
    return any(r[k] for k in r)


def raport_md(r, profil="zalecany", limit=40):
    """Czytelny raport różnic po polsku (Markdown)."""
    if not jest_roznica(r):
        return "**Brak różnic.** Wynik silnika jest identyczny ze wzorcem.\n"
    L = [f"## Różnice względem wzorca (poziom: {PROFILES[profil]['label']})", ""]
    rek = r["rekomendacje"]
    L.append(f"- Noce ze zmianą rekomendowanej ceny lub alertu: **{len(rek)}**")
    L.append(f"- Noce ze zmianą sygnałów: {len(r['sygnaly'])}")
    L.append(f"- Noce dodane / usunięte: {len(r['noce_dodane'])} / {len(r['noce_usuniete'])}")
    L.append(f"- Zmienione pola zbiorcze: {', '.join(z['pole'] for z in r['zbiorcze']) or 'brak'}")
    if rek:
        sy = {s["data"]: s for s in r["sygnaly"]}
        L += ["", "| Noc | Cena obecna | Rekomendacja przed | Rekomendacja po | Alert | Powód (sygnały) |",
              "| --- | --- | --- | --- | --- | --- |"]
        for x in rek[:limit]:
            s = sy.get(x["data"], {})
            why = "; ".join(["+" + k for k in s.get("dodane", [])] + ["−" + k for k in s.get("usuniete", [])]
                            + ["≠" + k for k in s.get("zmienione", [])]) or "cena obecna"
            obecna = (f"{x['obecna_przed']} → {x['obecna_po']}" if x["obecna_przed"] != x["obecna_po"]
                      else str(x["obecna_po"]))
            al = ("tak" if x["alert_po"] else "nie") + (" (zmiana)" if x["alert_przed"] != x["alert_po"] else "")
            L.append(f"| {x['data']} | {obecna} zł | {x['przed']} zł | {x['po']} zł | {al} | {why} |")
        if len(rek) > limit:
            L.append(f"| … | | | | | jeszcze {len(rek) - limit} nocy |")
    for z in r["zbiorcze"]:
        L += ["", f"**{z['pole']}**: `{json.dumps(z['przed'], ensure_ascii=False)[:300]}` → "
                  f"`{json.dumps(z['po'], ensure_ascii=False)[:300]}`"]
    return "\n".join(L) + "\n"


def _sciezka(base, p):
    """Ścieżka z manifestu: względem folderu danych (tam leżą clients/ i testy/)."""
    q = Path(p)
    return q if q.is_absolute() else Path(base) / q


def _uruchom(w, data, out_json):
    """Uruchamia silnik dokładnie tak jak codzienny raport, ale ze stałą datą „stan na” i stałym kursem."""
    import tempfile
    from portier import report
    args = ["--data", str(data), "--client", str(_sciezka(data, w["klient"])), "--fx", str(w["fx"]),
            "--as-of", str(w["as_of"]), "--json", str(out_json),
            "--out", str(Path(tempfile.mkdtemp()) / "raport.html")]
    if w.get("profil_konkurencji"):
        args += ["--profil", str(_sciezka(data, w["profil_konkurencji"]))]
    if w.get("config"):
        args += ["--config", str(_sciezka(data, w["config"]))]
    if w.get("sezon"):
        args += ["--season", str(w["sezon"])]
    report.main(args)


def _manifest(path):
    import yaml
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")).get("wzorce", [])


def sprawdz(manifest, data, md=None, profil="zalecany"):
    """Uruchamia silnik dla każdego wzorca z manifestu i porównuje. Zwraca 0 (zgodne) albo 1 (różnice)."""
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    czesci, kod = [], 0
    for w in _manifest(manifest):
        nowy = tmp / f"{w['nazwa']}.json"
        _uruchom(w, data, nowy)
        wz = _sciezka(data, w["plik"])
        if not wz.exists():
            czesci.append(f"# {w['nazwa']}\n\n**Brak pliku wzorca** {w['plik']}: zapisz go poleceniem `zapisz`.\n")
            kod = 1
            continue
        r = porownaj(wczytaj(wz), wczytaj(nowy), profil)
        kod = max(kod, 1 if jest_roznica(r) else 0)
        czesci.append(f"# {w['nazwa']} (stan na {w['as_of']})\n\n" + raport_md(r, profil))
    txt = "\n".join(czesci) or "Manifest nie zawiera wzorców.\n"
    if md:
        Path(md).write_text(txt, encoding="utf-8")
    print(txt)
    return kod


def zapisz(manifest, data, tylko=None):
    """Zapisuje (nadpisuje) pliki wzorców. Używać dopiero po akceptacji raportu różnic przez właściciela."""
    for w in _manifest(manifest):
        if tylko and w["nazwa"] != tylko:
            continue
        cel = _sciezka(data, w["plik"])
        cel.parent.mkdir(parents=True, exist_ok=True)
        _uruchom(w, data, cel)
        print(f"zapisano wzorzec {w['nazwa']}: {w['plik']}")
    return 0


def dodaj(manifest, data, nazwa, klient, as_of, fx, config=None):
    """Nowy wzorzec w manifeście (np. przy wdrożeniu klienta): wpis + plik wyniku. Lista obiektów zostaje
    zamrożona (kopia config.yml obok wzorca), żeby zmiany monitoringu nie zmieniały wzorca silnika."""
    import shutil
    import yaml
    m = Path(manifest)
    doc = yaml.safe_load(m.read_text(encoding="utf-8")) if m.exists() else {}
    doc = doc or {}
    wz = doc.setdefault("wzorce", [])
    if any(w["nazwa"] == nazwa for w in wz):
        raise SystemExit(f"Wzorzec {nazwa} już jest w manifeście.")
    w = {"nazwa": nazwa, "klient": klient, "as_of": str(as_of), "fx": float(fx),
         "plik": f"testy/wzorce/{nazwa}.json"}
    src = Path(config) if config else Path(__file__).resolve().parents[2] / "config.yml"
    cel = _sciezka(data, f"testy/wzorce/config-{nazwa}.yml")
    cel.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, cel)
    w["config"] = f"testy/wzorce/config-{nazwa}.yml"
    wz.append(w)
    m.parent.mkdir(parents=True, exist_ok=True)
    m.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return zapisz(manifest, data, tylko=nazwa)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m portier.testy.wzorzec")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("porownaj", help="porównaj wynik silnika ze wzorcem")
    p.add_argument("wzorzec")
    p.add_argument("nowy")
    p.add_argument("--md", help="zapisz raport różnic (Markdown)")
    p.add_argument("--profil", default="zalecany", choices=sorted(PROFILES) + ["lagodny", "zrownowazony", "agresywny"])
    for nazwa, opis in (("sprawdz", "uruchom silnik dla wzorców z manifestu i porównaj"),
                        ("zapisz", "zapisz wzorce na nowo (po akceptacji różnic)")):
        q = sub.add_parser(nazwa, help=opis)
        q.add_argument("--manifest", required=True)
        q.add_argument("--data", required=True, help="folder danych klienta (PORTIER_DATA)")
        if nazwa == "sprawdz":
            q.add_argument("--md", help="zapisz raport różnic (Markdown)")
            q.add_argument("--profil", default="zalecany", choices=sorted(PROFILES) + ["lagodny", "zrownowazony", "agresywny"])
        else:
            q.add_argument("--tylko", help="nazwa jednego wzorca")
    q = sub.add_parser("dodaj", help="dodaj wzorzec nowego klienta")
    q.add_argument("--manifest", required=True)
    q.add_argument("--data", required=True)
    q.add_argument("--nazwa", required=True)
    q.add_argument("--klient", required=True, help="ścieżka pliku klienta względem folderu danych")
    q.add_argument("--as-of", required=True)
    q.add_argument("--fx", required=True, type=float)
    q.add_argument("--config", help="lista obiektów do zamrożenia (domyślnie config.yml z kodu)")
    a = ap.parse_args(argv)
    if a.cmd == "dodaj":
        return dodaj(a.manifest, a.data, a.nazwa, a.klient, a.as_of, a.fx, a.config)
    if a.cmd == "sprawdz":
        return sprawdz(a.manifest, a.data, a.md, a.profil)
    if a.cmd == "zapisz":
        return zapisz(a.manifest, a.data, a.tylko)
    try:
        r = porownaj(wczytaj(a.wzorzec), wczytaj(a.nowy), a.profil)
    except (OSError, ValueError, KeyError) as e:
        print(f"Błąd pliku: {e}", file=sys.stderr)
        return 2
    md = raport_md(r, a.profil)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    print(md)
    return 1 if jest_roznica(r) else 0


if __name__ == "__main__":
    sys.exit(main())
