"""Sygnały popytu: kalendarz dni wolnych, pogoda, Google Trends, GUS.

Każde źródło ma moduł z funkcją fetch(miejsce, ...) -> wiersze do magazynu oraz funkcję,
która z danych w magazynie liczy sygnał dla nocy. Ustawienia miejsca: portier/miejsca/<id>.yml.
"""
