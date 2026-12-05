"""Wczytanie pliku miejscowości (portier/miejsca/<id>.yml albo dowolna ścieżka)."""
from pathlib import Path

import yaml

DIR = Path(__file__).resolve().parent.parent / "miejsca"
REQUIRED = ["id", "name", "country", "lat", "lon"]


def load(name_or_path):
    p = Path(name_or_path)
    if not p.suffix:
        p = DIR / f"{name_or_path}.yml"
    town = yaml.safe_load(p.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if k not in town]
    if missing:
        raise ValueError(f"{p}: brak pól {missing}")
    guests = town.setdefault("guests", {town["country"]: 1.0})
    total = sum(guests.values())
    if total <= 0:
        raise ValueError(f"{p}: udziały gości sumują się do 0")
    town["guests"] = {k: v / total for k, v in guests.items()}
    return town


def available():
    return sorted(p.stem for p in DIR.glob("*.yml"))
