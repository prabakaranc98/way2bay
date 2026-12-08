"""Export the Bay graph's stations for visualisation: site/data/graph_nodes.json (small; the edges are rail_edges.json).

    .venv/bin/python lab/graph_export.py

Per station: id, name, system, lon, lat, the SF neighborhood (if any), rides out, and how many places of each kind are
within a 10-minute walk (the graph's `near` relation, a radius). Same code path as the agents' graph tools.
"""
from __future__ import annotations

import json
from collections import Counter

import graph as G

KINDS = ["cafe", "books", "park", "grocery", "pharmacy", "bakery", "gallery", "museum", "library", "restaurant", "gym", "laundry"]
WALK = 10.0


def main():
    g = G.G()
    nodes = []
    for sid, s in sorted(g["stations"].items()):
        near = Counter(t["cat"] for t, w in g["station_near"].get(sid, []) if w <= WALK)
        nodes.append({"id": sid, "name": s["name"], "system": s["cat"], "lon": round(s["lon"], 6), "lat": round(s["lat"], 6),
                      "neighborhood": g["nb_of"].get(id(s)), "rides_out": len(g["rides"].get(sid, [])),
                      "near": {k: near.get(k, 0) for k in KINDS}})
    out = {"rules": {"near": f"places of each kind within a {WALK:g}-minute walk (straight line x 1.3 at 80 m/min), from the graph's near relation",
                     "edges": "rail_edges.json (riding minutes, 07-10 weekday median; transfers by walking)"},
           "kinds": KINDS, "nodes": nodes}
    path = G.geo.DATA / "graph_nodes.json"
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(f"graph_nodes.json: {len(nodes)} stations, {path.stat().st_size // 1024} kB")


if __name__ == "__main__":
    main()
