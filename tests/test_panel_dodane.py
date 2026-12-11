"""Panel klienta: ogłoszenie dodane z wyszukiwarki nie wisi bez końca jako „dodacie po zapisaniu”."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parent.parent / "docs" / "panel-klienta-nowy" / "index.html"


def _funkcja(src: str, nazwa: str) -> str:
    i = src.index(f"function {nazwa}(")
    j = src.index("\n}\n", i)
    return src[i:j + 2]


@pytest.mark.skipif(not shutil.which("node"), reason="brak node")
def test_stan_dodanego_i_lista_niedodanych():
    src = HTML.read_text(encoding="utf-8")
    kod = "\n".join(_funkcja(src, n) for n in ("stanDodanego", "niedodane"))
    zestawy = {"powody": {"brak_lokalu_typu": "tylko mniejsze lokale"},
               "typy": {"4": {"obiekty": [{"booking_id": "1", "status": "pominiety", "powod": "brak_lokalu_typu", "nazwa": "Wil"},
                                          {"booking_id": "2", "status": "dodany", "nazwa": "Ok"}]}}}
    zmiany = {"4": {"dodaj": ["1", "2", "3"]}, "nowe": {"3": {"nazwa": "Bez danych"}}}
    skrypt = f"""
const esc = s => String(s); let typ = 4, przeliczTrwa = false;
const zestawy = {json.dumps(zestawy)}; let zmiany = {json.dumps(zmiany)};
let zmianyZapisane = JSON.stringify({{"4": {{"dodaj": ["1", "2", "3"]}}}});
{kod}
const wynik = {{s1: stanDodanego("1"), s2: stanDodanego("2"), s3: stanDodanego("3"), nd: niedodane()}};
zmianyZapisane = "{{}}"; wynik.s4 = stanDodanego("3");
przeliczTrwa = true; zmianyZapisane = JSON.stringify(zmiany); wynik.s5 = stanDodanego("3");
console.log(JSON.stringify(wynik));
"""
    out = json.loads(subprocess.run(["node", "-e", skrypt], capture_output=True, text=True, check=True).stdout)
    assert "nie liczy się do mediany" in out["s1"] and "tylko mniejsze lokale" in out["s1"]
    assert "już w obliczeniach" in out["s2"]
    assert "nie liczy się do mediany" in out["s3"] and "Booking.com" in out["s3"]
    assert "dodacie po zapisaniu" in out["s4"]          # niezapisane
    assert "trwa przeliczanie" in out["s5"]
    assert [re.match(r"\w+", x).group() for x in out["nd"]] == ["Wil", "Bez"]
