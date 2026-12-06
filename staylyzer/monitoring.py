#!/usr/bin/env python3
"""Dodanie obiektów do stałego, codziennego zbierania cen (config.yml, lista properties).

  python -m staylyzer.monitoring --klucze g1-d2,g1-d3 [--nazwy "g1-d2=Nazwa"] [--grupa demo-abc]
  python -m staylyzer.monitoring --usun-grupe demo-abc      # wyłączenie: usuwa obiekty dodane z tej analizy

Obiekty dopisujemy na końcu listy properties z zachowaniem komentarzy w pliku. Obiekt, który już jest na
liście, pomijamy. Ochrona budżetu zapytań: łączna liczba obiektów nie może przekroczyć `max_properties`
z config.yml (domyślnie 25; dzienny limit zapytań to max_queries_per_run, ok. 150–290 zapytań na obiekt).
W publicznym config.yml zapisujemy tylko nazwę i klucz obiektu (dane publiczne) oraz grupę, bez danych klienta.
"""
import argparse
import json
import os
import re

import yaml

from staylyzer.analiza import keys_from_text
from staylyzer.collector import ROOT

DEFAULT_MAX = 25


def add(path, keys, names=None, grupa=None, today=None):
    names = names or {}
    text = open(path, encoding="utf-8").read()
    cfg = yaml.safe_load(text)
    have = {p.get("key") for p in cfg.get("properties", [])}
    off = {p.get("key") for p in cfg.get("properties", []) if p.get("aktywny", True) is False}
    new = [k for k in dict.fromkeys(keys) if k not in have]
    wake = [k for k in dict.fromkeys(keys) if k in off]
    limit = int(cfg.get("max_properties", DEFAULT_MAX))
    active = len(have) - len(off)
    if active + len(new) + len(wake) > limit:
        raise SystemExit(f"Za dużo obiektów: {active} + {len(new) + len(wake)} > {limit} (max_properties w config.yml). "
                         "Dzienny limit zapytań by nie wystarczył; najpierw wyłącz nieużywane obiekty albo podnieś limit.")
    if wake:
        set_active(path, set(wake), True)            # obiekt już był na liście, ale wyłączony: włączamy go
        text = open(path, encoding="utf-8").read()
    if not new:
        return wake
    lines = text.splitlines(keepends=True)
    # ostatni wiersz listy properties: "  - {name: ..., key: ...}" w bloku properties:
    start = next(i for i, l in enumerate(lines) if re.match(r"^properties:\s*$", l))
    last = start
    for i in range(start + 1, len(lines)):
        if re.match(r"^\s+- ", lines[i]):
            last = i
        elif lines[i].strip() and not lines[i].startswith((" ", "#")):
            break
    add_lines = []
    for k in new:
        n = (names.get(k) or k).replace('"', "'")
        extra = f", grupa: {json.dumps(grupa)}" if grupa else ""
        add_lines.append(f'  - {{name: {json.dumps(n, ensure_ascii=False)}, key: {k}, role: competitor{extra}}}'
                         f'   # dodany {today or ""} z analizy na żądanie\n'.replace(" dodany  z", " dodany z"))
    if not lines[last].endswith("\n"):
        lines[last] += "\n"
    lines[last + 1:last + 1] = add_lines
    out = "".join(lines)
    yaml.safe_load(out)                      # plik musi zostać poprawnym YAML
    open(path, "w", encoding="utf-8").write(out)
    return wake + new


def remove(path, grupa):
    """Usuwa z listy properties obiekty dodane z danej grupy (analizy). Obiektów bez tej grupy nie rusza."""
    text = open(path, encoding="utf-8").read()
    cfg = yaml.safe_load(text)
    keys = [p["key"] for p in cfg.get("properties", []) if p.get("grupa") == grupa and p.get("role") != "own"]
    if not keys:
        return []
    lines = [l for l in text.splitlines(keepends=True)
             if not (re.match(r"^\s+- \{", l) and any(re.search(rf"\bkey: {re.escape(k)}\b", l) for k in keys)
                     and json.dumps(grupa) in l)]
    out = "".join(lines)
    left = {p.get("key") for p in yaml.safe_load(out).get("properties", [])}
    assert not left & set(keys), "nie udało się usunąć wszystkich obiektów grupy"
    open(path, "w", encoding="utf-8").write(out)
    return keys


def set_active(path, keys, on):
    """Włącza albo wyłącza zbieranie cen obiektów (pole `aktywny: false` w wierszu obiektu). Obiekt zostaje
    na liście, więc dotychczasowe dane i nazwa w raportach zostają. Własnego obiektu nie wyłączamy."""
    text = open(path, encoding="utf-8").read()
    cfg = yaml.safe_load(text)
    own = {p.get("key") for p in cfg.get("properties", []) if p.get("role") == "own"}
    if on:
        props = cfg.get("properties", [])
        active = sum(1 for p in props if p.get("aktywny", True) is not False)
        wake = sum(1 for p in props if p.get("key") in keys and p.get("aktywny", True) is False)
        limit = int(cfg.get("max_properties", DEFAULT_MAX))
        if active + wake > limit:
            raise SystemExit(f"Za dużo włączonych obiektów: {active} + {wake} > {limit}. Najpierw wyłącz inne obiekty.")
    lines, changed = text.splitlines(keepends=True), []
    for i, l in enumerate(lines):
        m = re.match(r"^(\s+- \{)(.*?)(\}\s*(#.*)?\n?)$", l)
        if not m:
            continue
        k = re.search(r"\bkey: (g\d+-d\d+)\b", m.group(2))
        if not k or k.group(1) not in keys or (not on and k.group(1) in own):
            continue
        body = re.sub(r",\s*aktywny: (false|true)", "", m.group(2))
        if not on:
            body += ", aktywny: false"
        if body != m.group(2):
            lines[i] = m.group(1) + body + m.group(3)
            changed.append(k.group(1))
    out = "".join(lines)
    yaml.safe_load(out)
    open(path, "w", encoding="utf-8").write(out)
    return changed


def lista(path):
    """Lista obiektów dla strony Monitoring."""
    cfg = yaml.safe_load(open(path, encoding="utf-8"))
    return {"limit": int(cfg.get("max_properties", DEFAULT_MAX)),
            "obiekty": [{"nazwa": p.get("name"), "klucz": p.get("key"), "rola": p.get("role"),
                         "aktywny": p.get("aktywny", True) is not False, "grupa": p.get("grupa")}
                        for p in cfg.get("properties", []) if p.get("key")]}


def main(argv=None):
    from datetime import date
    ap = argparse.ArgumentParser(prog="python -m staylyzer.monitoring")
    ap.add_argument("--klucze", default="", help="klucze albo linki z Tripadvisora")
    ap.add_argument("--usun-grupe", default="", help="usuń obiekty dodane z tej grupy (wyłączenie monitoringu)")
    ap.add_argument("--wlacz", default="", help="klucze obiektów do włączenia")
    ap.add_argument("--wylacz", default="", help="klucze obiektów do wyłączenia (zostają na liście)")
    ap.add_argument("--nazwy", default="", help="linie albo pary rozdzielone ; w postaci klucz=Nazwa")
    ap.add_argument("--grupa", default="")
    ap.add_argument("--config", default=os.path.join(ROOT, "config.yml"))
    a = ap.parse_args(argv)
    if a.usun_grupe:
        gone = remove(a.config, a.usun_grupe)
        print(f"usunięto {len(gone)} obiektów: {', '.join(gone) if gone else 'brak obiektów tej grupy'}")
        return
    if a.wlacz or a.wylacz:
        on = set_active(a.config, set(keys_from_text(a.wlacz)), True)
        off = set_active(a.config, set(keys_from_text(a.wylacz)), False)
        print(f"włączono {len(on)}, wyłączono {len(off)}")
        if not a.klucze:
            return
    if not a.klucze:
        ap.error("podaj --klucze, --wlacz, --wylacz albo --usun-grupe")
    names = {}
    for part in re.split(r"[;\n]", a.nazwy or ""):
        if "=" in part:
            k, v = part.split("=", 1)
            names[k.strip()] = v.strip()
    new = add(a.config, keys_from_text(a.klucze), names, a.grupa or None, date.today().isoformat())
    print(f"dodano {len(new)} obiektów: {', '.join(new) if new else 'wszystkie już były na liście'}")


if __name__ == "__main__":
    main()
