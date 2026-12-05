"""SmartPortier: wspólny rdzeń danych i (w kolejnych etapach) silnik cen.

Etap 0: jeden schemat danych dla wszystkich źródeł (kolektor StayLyzer, skany sezonu,
stary arkusz Google), zapisany jako pliki Parquet w jednym folderze i czytany przez DuckDB.
Folder danych wskazuje zmienna PORTIER_DATA (albo opcja --data), więc ten sam kod działa
na GitHub Actions, na laptopie i na serwerze: przeniesienie = skopiowanie folderu.
"""
