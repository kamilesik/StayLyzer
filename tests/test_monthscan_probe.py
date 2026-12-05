import json
import os

import staylyzer.monthscan as m


def test_probe_skips_properties_without_offers_but_never_own(tmp_path, monkeypatch):
    calls = []

    def fake(cfg, lim, key, ci, nights, adults, rooms=1):
        calls.append(key)
        ok = key == "A"
        return {"status": "ok" if ok else "empty", "best_eur": 100 if ok else None, "offers": 1, "err": None}

    monkeypatch.setattr(m, "fetch_rates", fake)
    monkeypatch.setattr(m, "OUT", str(tmp_path))
    monkeypatch.setattr(m, "DATA", str(tmp_path))          # brak coverage.json: sondujemy wszystko
    cfg = m.load_config()
    cfg["properties"] = [{"key": "OWN", "role": "own"}]
    cfg["rate_limit_sec"] = 0
    req = {"id": "t", "from": "2027-06-01", "to": "2027-06-02",
           "specs": [{"key": k, "nights": [3]} for k in ("A", "B", "OWN")]}
    p = tmp_path / "t-req.json"
    p.write_text(json.dumps(req))
    m.run(str(p), cfg)
    out = json.loads((tmp_path / "t.json").read_text())
    assert out["skipped"] == ["B"]
    assert {r[0] for r in out["rows"]} == {"A", "OWN"}
    assert "OWN" not in calls[:24]                          # własny obiekt bez sondy
