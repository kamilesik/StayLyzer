"""Panel klienta: mapa konkurencji opisuje cenę precyzyjnie (miesiąc, liczba dni, typ lokalu, odczyt) i poprawnie odmienia „lokal”."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parent.parent / "docs" / "panel-klienta-nowy" / "index.html"


def _linia(src: str, poczatek: str) -> str:
    i = src.index(poczatek)
    return src[i:src.index("\n", i)]


def _funkcja(src: str, nazwa: str) -> str:
    i = src.index(f"function {nazwa}(")
    return src[i:src.index("\n}\n", i) + 2]


@pytest.mark.skipif(not shutil.which("node"), reason="brak node")
def test_opis_ceny_na_mapie():
    src = HTML.read_text(encoding="utf-8")
    kod = "\n".join([_linia(src, "const MIES = "), _linia(src, "const zl = "), _linia(src, "const noce = "),
                     _linia(src, "const lokaliTxt = "), _funkcja(src, "cenaMiesMapy")])
    skrypt = f"""let typ = 5, mapaMies = 7;
{kod}
console.log(JSON.stringify({{ok: cenaMiesMapy([1131, 27, 7], "11.12.2026", 6), malo: cenaMiesMapy([900, 2, 7], "11.12.2026", 5),
  brak: cenaMiesMapy(undefined, "11.12.2026", 5), l: [1, 2, 5, 12, 18, 22].map(lokaliTxt)}}));"""
    out = json.loads(subprocess.run(["node", "-e", skrypt], capture_output=True, text=True, check=True).stdout)
    assert "Lipiec 2027" in out["ok"] and "1131zł" in "".join(out["ok"].split()).replace("\xa0", "").replace("\u202f", "")
    assert "27 dni z wolnym apartamentem 6-osobowym" in out["ok"] and "11.12.2026" in out["ok"] and "bez opłaty miejscowej" in out["ok"]
    assert "brak ceny" in out["malo"] and "tylko 2 dni" in out["malo"]
    assert "brak dni z wolnym lokalem" in out["brak"]
    assert out["l"] == ["1 lokal", "2 lokale", "5 lokali", "12 lokali", "18 lokali", "22 lokale"]


def test_mapa_ma_karte_i_wczytuje_leaflet_z_sri():
    src = HTML.read_text(encoding="utf-8")
    assert 'id="kartaMapa" data-strona="konkurencja"' in src and 'id="mapaK"' in src
    assert "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" in src
