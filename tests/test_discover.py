"""Checks on the discovery engine (lab/discover.py) and its checker (lab/evals/verify_discover.py). Run by `make test`."""
from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1] / "lab"
sys.path.insert(0, str(LAB))

import discover as D  # noqa: E402
from evals.verify_discover import check  # noqa: E402
from solver import walk_min  # noqa: E402

ROUTE = [{"op": "route", "from": "Palo Alto Caltrain", "to": "24th St Mission BART"}]


def test_station_names_as_people_write_them():
    assert D.station("24th St Mission")["name"] == "24th Street / Mission BART"
    assert D.station("Palo Alto")["name"] == "Palo Alto Caltrain"
    assert D.station("Stanford") is None  # a place, not a station


def test_near_respects_the_walk_and_the_stations():
    out = D.execute(ROUTE + [{"op": "near", "kinds": ["books", "historic"], "max_walk": 8}])
    g = D.G.G()
    for p in out["places"]:
        assert p["sid"] in out["stations"] or p["sid"] in {s for s in out["stations"]}
        assert p["walk"] <= 8 and p["t"]["cat"] in {"books", "historic"}
        assert abs(walk_min(g["stations"][p["sid"]], p["t"]) - p["walk"]) < 1e-6


def test_reach_from_two_stations_is_within_both():
    out = D.run([{"op": "reach", "from": ["Glen Park BART", "Downtown Berkeley BART"], "max_minutes": 25}])
    assert out["count"] > 0
    assert all(max(r["ride_min_from_each"].values()) <= 25 for r in out["results"])


def test_errors_are_typed_and_say_how_to_fix():
    assert D.run([{"op": "fly"}])["fix"].startswith("ops:")
    assert "kinds:" in D.run(ROUTE + [{"op": "near", "kinds": ["bookz"]}])["fix"]
    assert "near starts from stations" in D.run([{"op": "near", "kinds": ["books"]}])["error"]
    assert "not a station" in D.run([{"op": "from", "station": "Stanford"}])["error"] or "not found" in D.run([{"op": "from", "station": "Stanford"}])["error"]


def test_long_tail_and_diversify():
    out = D.run(ROUTE + [{"op": "near", "kinds": ["books", "historic", "gallery"], "max_walk": 10}, {"op": "long_tail"},
                         {"op": "diversify", "by": "station", "per": 1}])
    assert all(r["fame"] == 0 for r in out["results"])
    assert len({r["station"] for r in out["results"]}) == len(out["results"])


def test_search_ranks_relevance_then_prominence():
    rows = D.search("bookshop")
    assert rows[0][0] >= rows[-1][0]
    top = [r for r in rows if r[0] == rows[0][0]]
    assert all(top[i][1] >= top[i + 1][1] for i in range(len(top) - 1))


def test_checker_on_the_bench():
    bench = json.loads((LAB / "data" / "baygeobench_discovery_candidates.json").read_text())
    for it in bench["items"]:
        ok, _ = check(it, it["reference"])
        assert ok, it["id"]
    it = bench["items"][0]
    ok, res = check(it, {"picks": [{"name": "The Imaginary Bookshop of Nowhere", "station": "Palo Alto Caltrain"}]})
    assert not ok and res[2]["detail"][0]["status"] == "invented"
    ok, res = check(it, {"picks": [{"name": "Little free library"}]})
    assert res[2]["detail"][0]["status"] == "ambiguous"


def test_match_carries_the_curiosity():
    base = ROUTE + [{"op": "near", "kinds": ["any"], "max_walk": 15}]
    allp = D.execute(base)["places"]
    hit = D.execute(base + [{"op": "match", "words": ["creeks"]}])["places"]
    assert 0 < len(hit) < len(allp)
    assert all("creek" in D.texts().get(str(p["t"]["id"]), p["t"]["name"].lower()) for p in hit)


def test_request_check_warns_when_the_program_misses_the_request():
    meet = {"type": "meet", "stations": ["Balboa Park BART", "Lake Merritt BART"]}
    one = [{"op": "reach", "from": ["Balboa Park BART"], "max_minutes": 30}]
    both = [{"op": "reach", "from": ["Balboa Park BART", "Lake Merritt BART"], "max_minutes": 30}]
    assert D.run(one, meet).get("warnings")
    assert not D.run(both, meet).get("warnings")
    home = {"type": "way_home", "stations": ["Palo Alto Caltrain", "24th St Mission BART"]}
    assert not D.run(ROUTE, home).get("warnings")
    assert D.run([{"op": "reach", "from": ["Palo Alto Caltrain"], "max_minutes": 60}], home).get("warnings")
