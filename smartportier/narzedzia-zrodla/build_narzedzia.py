"""
Buduje narzędzia 1–4 SmartPortier (RapidAPI / Booking.com) i stronę „Wszystkie narzędzia”.

Użycie:
    python tools/build_narzedzia.py <katalog docs> --posrednik https://smartportier.kamilesik.workers.dev

Każda strona to szablon tools/narzedzie-<ścieżka>.template.html + wspólny kod narzedzia.wspolne.js i styl
narzedzia.wspolne.css (wklejane w miejsce __WSPOLNE_JS__ i __WSPOLNE_CSS__). Strony są samodzielne (styl strony obok),
jak przy build_analiza.py --samodzielna. Wynik: <docs>/<ścieżka>/index.html.
"""
import argparse
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
from build_apartmeter import HEADER, FOOTER  # noqa: E402

STRONY = ["obiekt", "konkurencja", "cennik", "porownanie", "narzedzia", "konsola", "panel-klienta"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docs")
    ap.add_argument("--posrednik", required=True)
    a = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    fav = re.search(r'<link rel="icon" href="([^"]+)"', open(os.path.join(here, "build_apartmeter.py"), encoding="utf-8").read()).group(1)
    js = open(os.path.join(here, "narzedzia.wspolne.js"), encoding="utf-8").read()
    css = open(os.path.join(here, "narzedzia.wspolne.css"), encoding="utf-8").read()
    for s in STRONY:
        if not os.path.exists(os.path.join(here, f"narzedzie-{s}.template.html")):
            print("pomijam", s, "(brak szablonu)")
            continue
        tpl = open(os.path.join(here, f"narzedzie-{s}.template.html"), encoding="utf-8").read()
        page = (tpl.replace("__WSPOLNE_JS__", js).replace("__WSPOLNE_CSS__", css)
                .replace("__HEADER__", HEADER).replace("__FOOTER__", FOOTER).replace("__FAVICON__", fav)
                .replace("__POSREDNIK__", a.posrednik.rstrip("/")))
        # strona samodzielna w GitHub Pages StayLyzer: styl obok strony, strona główna piętro wyżej
        page = page.replace('href="../../assets/style.css"', 'href="style.css"').replace("../../index.html", "../")
        dst = os.path.join(a.docs, s, "index.html")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(os.path.join(here, "..", "assets", "style.css"), os.path.join(os.path.dirname(dst), "style.css"))
        open(dst, "w", encoding="utf-8").write(page)
        left = re.findall(r"__[A-Z_]+__", page)
        print("zapisano", dst, len(page), "znaków", ("POZOSTAŁO: " + ", ".join(sorted(set(left)))) if left else "")


if __name__ == "__main__":
    main()
