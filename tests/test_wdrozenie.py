from datetime import date

from staylyzer.wdrozenie import chunks, requests


def test_chunks_cover_season_without_gaps():
    ch = chunks(date(2027, 4, 15), date(2027, 10, 31))
    assert ch[0][0] == date(2027, 4, 15) and ch[-1][1] == date(2027, 10, 31)
    assert all((e - s).days <= 30 for s, e in ch)
    assert all((ch[i + 1][0] - ch[i][1]).days == 1 for i in range(len(ch) - 1))


def test_requests_are_named_for_engine():
    r = requests("x", ["k"], date(2027, 5, 1), date(2027, 5, 31), [3, 7], [2, 4])
    assert r[0]["id"] == "nowy-x-01"
    assert r[0]["specs"] == [{"key": "k", "adults": [2, 4], "nights": [3, 7], "rooms": [1]}]
