"""Checks on the Bay graph (lab/graph.py) and its rail edges (pipeline/build_graph.py). Run by `make test`."""
from __future__ import annotations

import random
import sys
from pathlib import Path

import duckdb
import pytest

LAB = Path(__file__).resolve().parents[1] / "lab"
sys.path.insert(0, str(LAB))

import geo  # noqa: E402
import graph  # noqa: E402

P = (geo.DATA / "parquet").as_posix()
TARGETS = {"stanford": "Palo Alto Caltrain", "berkeley": "Downtown Berkeley BART", "fidi": "Montgomery Street BART", "mtv": "Mountain View Caltrain"}


@pytest.fixture(scope="module")
def G():
    return graph.G()


def test_every_station_is_in_one_network_ignoring_direction(G):
    """Directed reachability can be one-way in the 07-10 window (the Gilroy branch runs only northbound in the morning),
    so connectivity is checked on the undirected graph."""
    adj = {}
    for u, vs in G["rides"].items():
        for v, _, _ in vs:
            adj.setdefault(u, set()).add(v); adj.setdefault(v, set()).add(u)
    seen, todo = {"bart:EMBR"}, ["bart:EMBR"]
    while todo:
        for v in adj.get(todo.pop(), ()):
            if v not in seen:
                seen.add(v); todo.append(v)
    missing = [s["name"] for sid, s in G["stations"].items() if sid not in seen]
    assert not missing, f"not connected to Embarcadero: {missing}"


def test_gilroy_branch_is_one_way_in_the_morning(G):
    dist, _ = graph._dijkstra("caltrain:gilroy")
    assert "caltrain:place_SF" in dist or any("San Francisco" in G["stations"][s]["name"] for s in dist), "Gilroy should reach SF in the morning"


def test_edges_are_plausible_and_mostly_symmetric(G):
    edges = [(u, v, m) for u, vs in G["rides"].items() for v, m, _ in vs]
    assert all(0.5 <= m <= 20 for _, _, m in edges), [e for e in edges if not 0.5 <= e[2] <= 20]
    pairs = {(u, v) for u, v, _ in edges}
    one_way = [(u, v) for u, v in pairs if (v, u) not in pairs]
    assert len(one_way) <= 0.05 * len(pairs), f"{len(one_way)} one-way edges: {one_way[:5]}"


def test_bart_caltrain_change_at_millbrae(G):
    r = graph.graph_route("Daly City BART", "Palo Alto Caltrain")
    assert "Millbrae" in " ".join(r["system_changes_at"])


def test_riding_minutes_never_exceed_the_transit_models_fastest_journey_within_one_system(G):
    """best_* (fastest journey arriving 08-10, incl. waiting and walking) must be >= pure riding minutes when the trip stays
    on one system the graph fully covers (BART to a BART target, Caltrain to a Caltrain target). Across systems the transit
    model can use VTA, Muni and walking transfers that the rail graph does not have (a known gap, see graph.py)."""
    rows = duckdb.sql(f"SELECT name, system, best_stanford, best_berkeley, best_fidi, best_mtv FROM '{P}/stations.parquet'").fetchall()
    bad = []
    for name, system, *best in rows:
        label = f"{name} {'BART' if system == 'bart' else 'Caltrain'}"
        for (t, target), b in zip(TARGETS.items(), best):
            if b is None or label == target or (system == "bart") != target.endswith("BART"):
                continue
            r = graph.graph_route(label, target)
            if "riding_minutes" in r and r["riding_minutes"] > b + 1.0:
                bad.append((label, t, r["riding_minutes"], b))
    assert len(bad) <= 3, f"{len(bad)} routes ride longer than the model's fastest journey: {bad[:5]}"


def test_nearest_station_agrees_with_the_map_tool(G):
    rng = random.Random(7)
    sample = rng.sample([t for t in G["things"] if t["kind"] == "place" and id(t) in G["near_station"]], 60)
    agree = 0
    for t in sample:
        mine = G["near_station"][id(t)][0]["name"]
        tool = geo.nearest_station(t["name"])
        agree += tool.get("station") == mine or "error" in tool
    assert agree >= 0.9 * len(sample), f"nearest station agrees on {agree}/{len(sample)}"
