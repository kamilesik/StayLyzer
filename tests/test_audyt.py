"""Testy poprawek z audytu cen (2026-12-05): tylko Booking.com, błędy API, wiek odczytu, duplikaty,
hotele poza medianą rynku, sygnał „hotel bez wolnych miejsc”. Uruchom: python -m pytest tests"""
import csv
import os
from datetime import date, datetime, timedelta

from portier import warehouse

OWN, A, B, C, H = "own", "c-a", "c-b", "c-c", "hotel"


def _row(hk, ci, L, status, offers, ts, adults=2, rooms=1, ref="nowy-x"):
    price = None
    if status == "ok" and offers:
        price = min(float(x.split("=")[1]) for x in offers.split("|"))
    return dict(client_id="rynek", origin="monthscan", observed_at=ts, hotel_key=hk, check_in=ci, nights=L,
                adults=adults, rooms=rooms, status=status, price_eur=price, n_offers=None, offers=offers,
                fx_eur_pln=None, err=None, ref=ref)


def _con(tmp_path, rows):
    warehouse.write_origin("rate_obs", "monthscan", rows, data=str(tmp_path))
    return warehouse.connect(str(tmp_path))


def test_latest_uses_booking_only_and_skips_errors(tmp_path):
    from portier.pricing import latest
    ts1, ts2 = datetime(2026, 12, 4), datetime(2026, 12, 5)
    ci = date(2027, 5, 4)
    rows = [
        _row(H, ci, 4, "ok", "Agoda.com=78|Booking.com=153", ts1),       # Agoda za osobę: bierzemy Booking
        _row(A, ci, 7, "ok", "Booking.com=100", ts1),
        _row(A, ci, 7, "error", "", ts2),                                # nowszy błąd nie zasłania oferty
        _row(B, ci, 7, "ok", "Agoda.com=90", ts1),                       # tylko inny portal = brak oferty
    ]
    got = {r[0]: (r[5], r[6]) for r in latest(_con(tmp_path, rows), "ref LIKE 'nowy-%'", daily=False)}
    assert got[H] == ("ok", 153.0)
    assert got[A] == ("ok", 100.0)
    assert got[B] == ("empty", None)


def test_latest_drops_old_observations_and_breaks_ties(tmp_path):
    from portier.pricing import latest
    ci = date(2027, 6, 1)
    new = datetime(2026, 12, 20)
    rows = [
        _row(A, ci, 4, "ok", "Booking.com=120", datetime(2026, 12, 1)),     # 19 dni starszy niż najnowszy
        _row(A, ci, 7, "ok", "Booking.com=110", new),
        _row(B, ci, 7, "empty", "", new, ref="nowy-1"),                      # dwa odczyty z tej samej chwili
        _row(B, ci, 7, "ok", "Booking.com=99", new, ref="nowy-0"),
    ]
    got = {(r[0], r[2]): (r[5], r[6]) for r in latest(_con(tmp_path, rows), "ref LIKE 'nowy-%'", daily=False)}
    assert (A, 4) not in got and got[(A, 7)] == ("ok", 110.0)
    assert got[(B, 7)] == ("ok", 99.0)


def _season_rows(ts, hotel_gap=None, hotel_never=None):
    """3 konkurentów + własny + hotel, pobyty 7-nocne co dzień w czerwcu 2027."""
    rows = []
    a = date(2027, 6, 1)
    for i in range(24):
        ci = a + timedelta(days=i)
        rows.append(_row(OWN, ci, 7, "ok", "Booking.com=150", ts))
        for k, p in ((A, 100), (B, 120), (C, 140)):
            rows.append(_row(k, ci, 7, "ok", f"Booking.com={p}", ts))
        if hotel_never and ci in hotel_never:
            rows.append(_row(H, ci, 7, "empty", "", ts))
        elif hotel_gap and ci in hotel_gap:
            rows.append(_row(H, ci, 7, "ok", "Booking.com=300", ts - timedelta(days=3)))
            rows.append(_row(H, ci, 7, "empty", "", ts))
        else:
            rows.append(_row(H, ci, 7, "ok", "Booking.com=300", ts))
    return rows


def _build(tmp_path, rows):
    from portier.pricing import build
    return build(_con(tmp_path, rows), OWN, [A, B, C], [H], (date(2027, 6, 1), date(2027, 6, 30)), 4.4,
                 today=date(2026, 12, 5))


def test_hotel_out_of_market_median(tmp_path):
    res = _build(tmp_path, _season_rows(datetime(2026, 12, 5)))
    assert res["active"] == [A, B, C] and res["benchmarks"] == [H]
    n = next(x for x in res["nights"] if x["date"] == "2027-06-10")
    assert H not in n["market"]


def test_hotel_full_only_when_offer_disappeared(tmp_path):
    ts = datetime(2026, 12, 5)
    gap = {date(2027, 6, 12)}
    never = {date(2027, 6, 18)}
    res = _build(tmp_path, _season_rows(ts, hotel_gap=gap, hotel_never=never))
    sig = {x["date"]: [s["label"] for s in x["signals"]] for x in res["nights"]}
    assert "Hotel bez wolnych miejsc" in sig["2027-06-12"]          # oferta była i zniknęła
    assert "Hotel bez wolnych miejsc" not in sig["2027-06-18"]      # nigdy nie było oferty: nic nie wiemy


def test_collector_price_from_one_portal(monkeypatch):
    import staylyzer.collector as col
    monkeypatch.setattr(col, "MOCK", False)
    monkeypatch.setattr(col, "http_json", lambda url, limiter=None: {"result": {"rates": [
        {"name": "Booking.com", "rate": 153}, {"name": "Agoda.com", "rate": 78}]}})
    cfg = {"api": "x", "portal": "Booking.com"}
    r = col.fetch_rates(cfg, None, "k", "2027-05-04", 4, 2)
    assert r["status"] == "ok" and r["best_eur"] == 153 and "Agoda.com=78" in r["offers"]
    monkeypatch.setattr(col, "http_json", lambda url, limiter=None: {"result": {"rates": [
        {"name": "Agoda.com", "rate": 78}]}})
    r = col.fetch_rates(cfg, None, "k", "2027-05-04", 4, 2)
    assert r["status"] == "empty" and r["best_eur"] is None and r["offers"] == "Agoda.com=78"


def test_second_run_same_day_skips_done(tmp_path, monkeypatch):
    import staylyzer.collector as col
    monkeypatch.setattr(col, "OBS_DIR", str(tmp_path))
    today = date(2026, 12, 3)
    path = os.path.join(str(tmp_path), "2026-12.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=col.OBS_FIELDS)
        w.writeheader()
        w.writerow(dict(obs_date="2026-12-03", hotel_key="k", check_in="2027-05-01", nights=7, adults=2,
                        status="ok", best_eur=1, n_offers=1, offers="", err=""))
        w.writerow(dict(obs_date="2026-12-03", hotel_key="k", check_in="2027-05-02", nights=7, adults=2,
                        status="error", best_eur="", n_offers=0, offers="", err="x"))
    done = col.already_done(today)
    assert ("k", "2027-05-01", "7", "2") in done and ("k", "2027-05-02", "7", "2") not in done
