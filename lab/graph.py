"""The Bay as a graph (C06): nodes and edges derived from the published tables, with traversal tools for agents.

Nodes: rail stations, SF neighborhoods, cities, places, everyday essentials, AI companies (at their office).
Edges (relations):
  rides     station -> next station on a BART or Caltrain trip; riding minutes (timetable median, 07-10 weekdays)
  transfer  BART <-> Caltrain station within 500 m; walking minutes + 2 to change
  near      station <-> every place / essential / company within a 15-minute walk (a radius; straight line × 1.3 at 80 m/min)
  in        place / station -> SF neighborhood -> city
  similar   SF neighborhood <-> neighborhoods of the same type (k-means over 9 traits)
Tools (Think-on-Graph style: explore relations, then entities; plus two classic graph queries):
  graph_node(name), graph_neighbors(node, relation, kind, max_minutes, limit), graph_route(from, to), graph_reach(from, max_minutes)
Every node and edge comes from code over the published data; nothing is entered by hand.

Known gaps (tests/test_graph.py checks what the graph does claim):
- Rail only: BART and Caltrain. No VTA light rail, Muni Metro or buses, and BART<->Caltrain changes only where the
  stations are within 500 m (Millbrae). Cross-system trips can be faster in the transit model (e.g. Berryessa -> Stanford
  via VTA) than in this graph.
- Directed and time-windowed (07-10 weekdays): the Gilroy branch is reachable from the north only later in the day.
"""
from __future__ import annotations

import heapq
from collections import defaultdict
from functools import lru_cache

import duckdb

import geo
from solver import good_name, matches, records, walk_min

NEAR_MIN = 15.0


@lru_cache(maxsize=1)
def G():
    con = duckdb.connect()
    P = (geo.DATA / "parquet").as_posix()
    stations = {r["id"]: r for r in records("station")}
    rides = defaultdict(list)
    for u, v, minutes, kind in con.execute(f"SELECT u, v, minutes, kind FROM '{P}/rail_edges.parquet'").fetchall():
        if u in stations and v in stations:
            rides[u].append((v, float(minutes), kind))
    things = [r for r in records() if r["kind"] in ("place", "essential", "ai_company") and (r["kind"] != "place" or good_name(r))]
    near_station, station_near = {}, defaultdict(list)
    st_list = list(stations.values())
    for t in things:  # near = every station within the walk (a radius); near_station = the nearest of them
        within = [(s, walk_min(s, t)) for s in st_list if abs(s["lat"] - t["lat"]) < 0.02 and abs(s["lon"] - t["lon"]) < 0.025]
        within = [(s, w) for s, w in within if w <= NEAR_MIN]
        for s, w in within:
            station_near[s["id"]].append((t, w))
        if within:
            near_station[id(t)] = min(within, key=lambda sw: sw[1])
    nb_of = {}
    for t in things + st_list:
        nb = geo.neighborhood_of(t["lon"], t["lat"]) if -122.52 < t["lon"] < -122.35 and 37.70 < t["lat"] < 37.84 else None
        if nb:
            nb_of[id(t)] = nb
    nb_rows = con.execute(f"SELECT neighborhood, type_name FROM '{P}/neighborhoods.parquet'").fetchall()
    by_type = defaultdict(list)
    for n, ty in nb_rows:
        by_type[ty].append(n)
    return {"stations": stations, "rides": rides, "near_station": near_station, "station_near": station_near, "nb_of": nb_of,
            "nb_type": dict(nb_rows), "by_type": by_type, "things": things}


def _node(name):
    g = G()
    nb = {geo.norm(n): n for n in g["nb_type"]}
    if geo.norm(name or "") in nb:
        return {"kind": "neighborhood", "name": nb[geo.norm(name)]}
    ms = matches(name)
    if not ms:
        return None
    st = next((m for m in ms if m["kind"] == "station"), None)
    return st or ms[0]


def _label(r, **extra):
    d = {"name": r["name"], "kind": r["kind"], "id": r.get("id")}
    if r.get("cat") and r["kind"] != "station":
        d["category"] = r["cat"]
    if r["kind"] == "station":
        d["system"] = r["cat"]
    return d | {k: round(v, 1) if isinstance(v, float) else v for k, v in extra.items()}


def graph_node(name: str):
    g, n = G(), _node(name)
    if not n:
        return {"error": f"not found: {name}"}
    if n["kind"] == "neighborhood":
        inside = [t for t in g["things"] if g["nb_of"].get(id(t)) == n["name"]]
        kinds = defaultdict(int)
        for t in inside:
            kinds[t["cat"]] += 1
        return {"node": {"name": n["name"], "kind": "neighborhood", "type": g["nb_type"].get(n["name"])},
                "relations": {"contains": dict(sorted(kinds.items(), key=lambda kv: -kv[1])[:20]),
                              "similar": len(g["by_type"][g["nb_type"].get(n["name"])]) - 1,
                              "stations": sum(1 for s in g["stations"].values() if g["nb_of"].get(id(s)) == n["name"])}}
    rel = {}
    if n["kind"] == "station":
        rel["rides"] = len(g["rides"].get(n["id"], []))
        kinds = defaultdict(int)
        for t, _ in g["station_near"].get(n["id"], []):
            kinds[t["cat"]] += 1
        rel["near"] = dict(sorted(kinds.items(), key=lambda kv: -kv[1])[:20])
    else:
        ns = g["near_station"].get(id(n))
        rel["near_station"] = _label(ns[0], walk_min=ns[1]) if ns else None
    rel["in"] = g["nb_of"].get(id(n))
    return {"node": _label(n), "relations": rel}


def graph_neighbors(node: str, relation: str, kind: str | None = None, max_minutes: float | None = None, limit: int = 25):
    g, n = G(), _node(node)
    if not n:
        return {"error": f"not found: {node}"}
    cat = None
    if kind:
        from solver import kind_of
        cat = kind_of(kind)[1] or kind
    out = []
    if relation in ("rides", "transfer") and n.get("kind") == "station":
        out = [_label(g["stations"][v], minutes=m, edge=k) for v, m, k in g["rides"].get(n["id"], []) if k == relation or relation == "rides" and k == "ride"]
    elif relation == "near":
        if n.get("kind") == "station":
            out = [_label(t, walk_min=w) for t, w in sorted(g["station_near"].get(n["id"], []), key=lambda tw: tw[1])
                   if (not cat or t["cat"] == cat) and (max_minutes is None or w <= max_minutes)]
        else:
            ns = g["near_station"].get(id(n))
            out = [_label(ns[0], walk_min=ns[1])] if ns else []
    elif relation == "contains" and n.get("kind") == "neighborhood":
        out = [_label(t) for t in g["things"] if g["nb_of"].get(id(t)) == n["name"] and (not cat or t["cat"] == cat)]
    elif relation == "in":
        nb = g["nb_of"].get(id(n)) if n.get("kind") != "neighborhood" else None
        out = [{"name": nb, "kind": "neighborhood"}, {"name": "San Francisco", "kind": "city"}] if nb else [{"name": "San Francisco", "kind": "city"}] if n.get("kind") == "neighborhood" else []
    elif relation == "similar" and n.get("kind") == "neighborhood":
        ty = g["nb_type"].get(n["name"])
        out = [{"name": x, "kind": "neighborhood", "type": ty} for x in g["by_type"][ty] if x != n["name"]]
    else:
        return {"error": f"relation {relation!r} does not apply to a {n.get('kind')}; use rides, transfer, near, contains, in or similar"}
    return {"node": n["name"], "relation": relation, "count": len(out), "neighbors": out[:limit]}


def _dijkstra(src):
    g = G()
    dist, prev, pq = {src: 0.0}, {}, [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e9):
            continue
        for v, m, _ in g["rides"].get(u, []):
            if d + m < dist.get(v, 1e9):
                dist[v], prev[v] = d + m, u
                heapq.heappush(pq, (d + m, v))
    return dist, prev


def graph_route(from_station: str, to_station: str):
    g = G()
    a, b = _node(from_station), _node(to_station)
    if not a or a.get("kind") != "station" or not b or b.get("kind") != "station":
        return {"error": "both ends must be BART or Caltrain stations"}
    dist, prev = _dijkstra(a["id"])
    if b["id"] not in dist:
        return {"error": f"no rail path from {a['name']} to {b['name']}"}
    path, x = [b["id"]], b["id"]
    while x != a["id"]:
        x = prev[x]; path.append(x)
    path = path[::-1]
    systems = [g["stations"][p]["cat"] for p in path]
    changes = [g["stations"][path[i]]["name"] for i in range(1, len(path)) if systems[i] != systems[i - 1]]
    return {"from": a["name"], "to": b["name"], "riding_minutes": round(dist[b["id"]], 1), "stops": len(path) - 1,
            "stations": [g["stations"][p]["name"] for p in path], "system_changes_at": changes,
            "definition": "timetable riding minutes between stops (07-10 weekday median); no waiting; BART<->Caltrain change by walking"}


def graph_reach(from_station: str, max_minutes: float):
    g, a = G(), _node(from_station)
    if not a or a.get("kind") != "station":
        return {"error": f"not a station: {from_station}"}
    dist, _ = _dijkstra(a["id"])
    out = sorted(((g["stations"][s]["name"], round(d, 1)) for s, d in dist.items() if 0 < d <= float(max_minutes)), key=lambda x: x[1])
    return {"from": a["name"], "max_minutes": max_minutes, "count": len(out), "stations": [{"name": n, "riding_minutes": d} for n, d in out]}


TOOLS = {"graph_node": graph_node, "graph_neighbors": graph_neighbors, "graph_route": graph_route, "graph_reach": graph_reach}
TOOL_SCHEMAS = [
    {"name": "graph_node", "description": "Look up a node of the Bay graph (a station, place, essential, AI company or SF neighborhood) and list its relations with counts: rides (next stations), near (what is within a 15-minute walk, by kind), in (neighborhood), contains, similar.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"], "additionalProperties": False}},
    {"name": "graph_neighbors", "description": "Follow one relation from a node: rides (stations one stop away, with riding minutes), transfer, near (places within a walk of a station, filter by kind and max walking minutes; or a place's nearest station), contains (places in a neighborhood, by kind), in, similar (neighborhoods of the same type).",
     "input_schema": {"type": "object", "properties": {"node": {"type": "string"}, "relation": {"type": "string", "enum": ["rides", "transfer", "near", "contains", "in", "similar"]},
                                                       "kind": {"type": "string"}, "max_minutes": {"type": "number"}, "limit": {"type": "integer"}},
                      "required": ["node", "relation"], "additionalProperties": False}},
    {"name": "graph_route", "description": "Fastest rail route between two BART or Caltrain stations by timetable riding minutes (no waiting): the stations in order, minutes, stops, and where it changes between BART and Caltrain.",
     "input_schema": {"type": "object", "properties": {"from_station": {"type": "string"}, "to_station": {"type": "string"}}, "required": ["from_station", "to_station"], "additionalProperties": False}},
    {"name": "graph_reach", "description": "Every BART or Caltrain station reachable from a station within N riding minutes (timetable minutes between stops, no waiting).",
     "input_schema": {"type": "object", "properties": {"from_station": {"type": "string"}, "max_minutes": {"type": "number"}}, "required": ["from_station", "max_minutes"], "additionalProperties": False}},
]
