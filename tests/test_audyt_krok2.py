"""Testy kroku 2 audytu: model ceny pobytu (opłata, rabat, weekend), macierz zapytań, powiadomienia w EUR,
profil cenowy z testu struktury cen."""
import csv
import os
from datetime import date, timedelta

NIGHTS = [date(2027, 5, 1) + timedelta(days=i) for i in range(31)]


def _true_night(d):
    return 130.0 if d.weekday() in (4, 5) else 100.0       # weekend +30%


def _stays(fee=0.0, tier=None, lengths=(1, 2, 3, 7)):
    out = []
    for L in lengths:
        p = {}
        for d in NIGHTS:
            ns = [d + timedelta(days=k) for k in range(L)]
            if ns[-1].month != d.month:
                continue
            tot = sum(_true_night(x) for x in ns)
            if tier and L >= tier[0]:
                tot *= 1 - tier[1]
            p[d] = (tot + fee) / L
        out.append({"L": L, "p": p})
    return out


def test_fee_is_removed_and_weekend_recovered():
    from portier.pricing import nightly_model
    m = nightly_model(_stays(fee=100.0), NIGHTS)
    assert m["ref"] == 7 and m["los"][1][0] > 1.5           # krótki pobyt drożej przez opłatę
    n = m["nights"]
    wk = [v for d, v in n.items() if d.weekday() in (4, 5)]
    wd = [v for d, v in n.items() if d.weekday() not in (4, 5)]
    ratio = (sum(wk) / len(wk)) / (sum(wd) / len(wd))
    assert 1.15 < ratio < 1.4                                # weekend widoczny dzięki pobytom 1-2-nocnym


def test_seven_night_stays_alone_cannot_see_weekend():
    from portier.pricing import nightly_model
    n = nightly_model(_stays(lengths=(7,)), NIGHTS)["nights"]
    wk = [v for d, v in n.items() if d.weekday() in (4, 5)]
    wd = [v for d, v in n.items() if d.weekday() not in (4, 5)]
    assert abs((sum(wk) / len(wk)) / (sum(wd) / len(wd)) - 1) < 0.05


def test_tier_discount_detected_in_los_factors():
    from portier.pricing import los_factors
    ref, f = los_factors(_stays(tier=(5, 0.18), lengths=(2, 3, 4, 5, 7)))
    assert ref == 7 and abs(f[5][0] - 1.0) < 0.05 and f[3][0] > 1.15


def test_profile_stays_new_and_old_format():
    from staylyzer.collector import profile_stays
    new = profile_stays({"stays": [{"nights": 2, "adults": [2], "weekdays": [4]}, {"nights": 14, "every": 7}]})
    assert new[0]["weekdays"] == [4] and new[1]["every"] == 7 and new[1]["adults"] == [2]
    old = profile_stays({"nights": [3, 7], "probe_nights": [1], "guests": [{"adults": 2}, {"adults": 4}]})
    assert [(s["nights"], s["adults"], s["probe"]) for s in old] == [(3, [2, 4], False), (7, [2, 4], False), (1, [2], True)]


def test_own_short_stays_found(tmp_path, monkeypatch):
    import staylyzer.collector as col
    monkeypatch.setattr(col, "OBS_DIR", str(tmp_path))
    today = date(2026, 12, 10)
    with open(os.path.join(str(tmp_path), "2026-12.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=col.OBS_FIELDS)
        w.writeheader()
        for n, st in ((3, "empty"), (7, "ok")):
            w.writerow(dict(obs_date="2026-12-09", hotel_key="own", check_in="2027-07-10", nights=n, adults=2,
                            status=st, best_eur="", n_offers=0, offers="", err=""))
    cfg = {"properties": [{"key": "own", "role": "own"}]}
    assert col.own_short_stays(cfg, today) == {("2027-07-10", 3)}


def test_alerts_ignore_pure_fx_change(tmp_path):
    from portier.cennik import alerts

    def night(cur):
        return {"date": "2027-06-07", "dow": 0, "month": 6, "current_pln": cur, "closed": False, "sold": False,
                "min_stay": 7, "signals": [{"key": "rynek", "label": "Rynek", "pct": 0.0, "text": ""}]}
    st = tmp_path / "stan.json"
    import json
    _, state = alerts({"scanned": "2026-12-05", "fx": 4.0, "nights": [night(600)]}, "zrownowazony", st)
    st.write_text(json.dumps(state))
    # ta sama cena w EUR (150), kurs +5%: cena w zł 630, ale to nie zmiana ceny
    ch, _ = alerts({"scanned": "2026-12-06", "fx": 4.2, "nights": [night(630)]}, "zrownowazony", st)
    assert ch == []


def test_structure_profile_classifies_fee_and_tier():
    from portier.struktura import profile
    ds = [date(2027, 5, 18), date(2027, 6, 15), date(2027, 7, 13), date(2027, 9, 14)]

    def obs(fee=0.0, tier=None, per_person=0.0):
        o = {}
        for d in ds:
            for L in (1, 2, 3, 4, 5, 7, 14):
                for g in (2, 4):
                    n = 100.0 + per_person * (g - 2)
                    tot = n * L
                    if tier and L >= tier[0]:
                        tot *= 1 - tier[1]
                    o[(d, L, g)] = (tot + fee) / L
        return o
    p = profile(obs(fee=60.0), 4.0)
    assert p["dlugosc"]["rodzaj"] == "oplata" and 220 <= p["oplata_za_pobyt_pln"] <= 260
    p = profile(obs(tier=(5, 0.18)), 4.0)
    assert p["dlugosc"]["rodzaj"] == "rabat_schodkowy" and p["rabat_schodkowy"]["od_nocy"] == 5
    p = profile(obs(per_person=10.0), 4.0)
    assert p["doplata_za_osobe_pln"] == 40
