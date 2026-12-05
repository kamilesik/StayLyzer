"""Zbieranie sygnałów popytu do magazynu.

  python -m portier sygnaly --miejsce jastarnia [--zrodla kalendarz,pogoda,trends,gus] [--proba]

Każde źródło to moduł portier.sygnaly.<nazwa> z funkcją collect(town, data, today, proba),
która zwraca listę (tabela, origin, wiersze, klucz). klucz=None: źródło przebudowane w całości;
klucz=(kolumny): wiersze dopisane (upsert). Błąd jednego źródła nie zatrzymuje pozostałych.
--proba: pobiera i pokazuje podsumowanie, nic nie zapisuje.
"""
import importlib
import time
import traceback
from datetime import date

from portier import warehouse
from portier.sygnaly import miejsce

ORDER = ["kalendarz", "pogoda", "trends", "gus"]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def run(town_name, sources=None, data=None, today=None, proba=False):
    town = miejsce.load(town_name)
    today = today or date.today()
    sources = sources or ORDER
    failed = []
    for name in sources:
        try:
            mod = importlib.import_module(f"portier.sygnaly.{name}")
        except ModuleNotFoundError:
            log(f"{name}: źródło jeszcze nie istnieje, pomijam")
            continue
        try:
            for table, origin, rows, key in mod.collect(town, data, today, proba):
                if proba:
                    log(f"{name}: {table}/{origin}: {len(rows)} wierszy (próba, bez zapisu)")
                    lines = mod.summary(rows) if hasattr(mod, "summary") else \
                        [str({k: v for k, v in r.items() if v not in (None, "")}) for r in rows[:3]]
                    for line in lines:
                        log("   ", line)
                    continue
                n = (warehouse.write_origin(table, origin, rows, data) if key is None
                     else warehouse.upsert_origin(table, origin, rows, key, data))
                log(f"{name}: {table}/{origin}: {len(rows)} nowych, razem {n}")
        except Exception as e:  # noqa: BLE001 - jedno źródło nie może zatrzymać reszty
            failed.append(name)
            log(f"{name}: BŁĄD {type(e).__name__}: {e}")
            traceback.print_exc()
    return failed
