from staylyzer import radar


def test_candidates_filters_type_distance_and_known():
    cfg = {"properties": [{"key": "k1"}],
           "radar": {"own": "own", "typy": ["Villa"], "promien_m": 1000, "pomin": ["k4"]}}
    geo = lambda lat: {"latitude": lat, "longitude": 18.68}
    kat = [{"key": "own", "name": "Own", "accommodation_type": "Villa", "geo": geo(54.70)},
           {"key": "k1", "name": "Known", "accommodation_type": "Villa", "geo": geo(54.70)},
           {"key": "k2", "name": "Near", "accommodation_type": "Villa", "geo": geo(54.701)},
           {"key": "k3", "name": "Cottage", "accommodation_type": "Cottage", "geo": geo(54.701)},
           {"key": "k4", "name": "Rejected", "accommodation_type": "Villa", "geo": geo(54.701)},
           {"key": "k5", "name": "Far", "accommodation_type": "Villa", "geo": geo(54.75)}]
    assert [c["key"] for c in radar.candidates(cfg, kat)] == ["k2"]


def test_pl_date():
    assert radar.pl_date("2027-07-13") == "13 lipca 2027"
