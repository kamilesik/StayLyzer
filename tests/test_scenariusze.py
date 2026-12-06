"""Scenariusze rynkowe z tests/scenariusze/*.yml (stały zestaw testów, poziom 1).

Każdy plik to sztuczny rynek o znanej prawdzie + oczekiwany wynik silnika. Scenariusz z polem
„znany_blad” opisuje błąd, który jeszcze nie jest poprawiony: test oczekuje porażki (xfail, strict).
Gdy błąd zostanie poprawiony, test zgłosi „XPASS” i trzeba usunąć pole znany_blad w tym samym PR.
"""
from pathlib import Path

import pytest

from portier.testy import scenariusze as S

PLIKI = sorted((Path(__file__).parent / "scenariusze").glob("S*.yml"))


def test_scenariusze_maja_unikalne_numery():
    ids = [S.wczytaj(p)["id"] for p in PLIKI]
    assert len(ids) == len(set(ids)) and len(ids) >= 21
    for p, i in zip(PLIKI, ids):
        assert p.name.startswith(i + "-"), f"{p.name}: nazwa pliku musi zaczynać się od numeru {i}"


@pytest.mark.parametrize("plik", PLIKI, ids=[p.stem for p in PLIKI])
def test_scenariusz(plik, tmp_path):
    spec = S.wczytaj(plik)
    assert spec.get("nazwa") and spec.get("opis") and spec.get("oczekiwane"), "scenariusz bez opisu lub oczekiwań"
    res, rynek = S.uruchom(spec, tmp_path)
    bledy = S.sprawdz(spec, res, rynek)
    if spec.get("znany_blad"):
        if bledy:
            pytest.xfail("znany błąd: " + " ".join(spec["znany_blad"].split()))
        pytest.fail("Scenariusz przechodzi, choć ma pole znany_blad: błąd poprawiony? Usuń znany_blad.")
    assert not bledy, "\n".join(bledy)
