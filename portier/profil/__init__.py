"""Profil konkurencji: spójne cechy obiektów i wynik podobieństwa do obiektu klienta.

Wersja automatyczna (bez ręcznego wpisywania). Cechy zbieramy z:
- Xotelo (lista obiektów miejscowości): typ z Tripadvisora, współrzędne, ocena i liczba opinii,
- OpenStreetMap (Overpass): brzeg morza i zatoki, tory, główne drogi,
- naszego monitoringu cen (magazyn portier): oferty dla 4 osób, minimalny pobyt, dni sprzedaży.

Katalog cech i wagi: portier/profil/cechy.yml. Miejscowości: portier/profil/miejscowosci.yml.
Cechy oznaczone auto: false czekają na formularz (kolejny etap) i dziś liczą się jako brak danych:
nie podnoszą ani nie obniżają wyniku, tylko zmniejszają jego pewność.
"""
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent


def katalog():
    return yaml.safe_load((HERE / "cechy.yml").read_text(encoding="utf-8"))


def miejscowosc(slug):
    m = yaml.safe_load((HERE / "miejscowosci.yml").read_text(encoding="utf-8"))
    if slug not in m:
        raise SystemExit(f"Nieznana miejscowość: {slug}. Dodaj ją do portier/profil/miejscowosci.yml.")
    return {"slug": slug, **m[slug]}
