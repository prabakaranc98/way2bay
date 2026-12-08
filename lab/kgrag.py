"""Knowledge-graph retrieval (KG-RAG) over the Bay (C08): the strongest retrieval baseline for discovery.

The map as a knowledge graph with text on the nodes and distances on the edges:
  nodes  places, essentials and AI companies (text: name, kind, Wikidata description, notes; lab/semsearch.py),
         BART and Caltrain stations, SF neighborhoods
  edges  walk   place <-> station, walking minutes (within 15)       ride  station -> station, timetable riding minutes
         in     place -> SF neighborhood                             similar  neighborhood <-> neighborhoods of its type

Retrieval works like GraphRAG-style local search:
  1. link     the words to nodes: hybrid search (BM25 + embeddings, fused) over the place texts;
  2. expand   from a station: the one the caller names (`from_station`), or else the nearest stations of the linked
              places; along rides within `max_minutes`, then walks within `max_walk`;
  3. rank     the places reached by meaning first (their rank for the words) and graph distance second (riding +
              walking minutes): score = 1/(10 + meaning rank) + 0.25/(10 + distance rank);
  4. return   each place with its path in the graph, as text an agent can read and cite.
Unlike a graph program, nothing is filtered by what the person already knows or by fame, and the region is a radius in
riding minutes, not the route a request describes: retrieval ranks, it does not state constraints.
"""
from __future__ import annotations

import discover as D
import graph as G
import semsearch as S


def _paths_from(src_ids, max_minutes):
    best = {}
    for sid in src_ids:
        dist, chain = D._sp(sid)
        for t, d in dist.items():
            if d <= max_minutes and (t not in best or d < best[t][0]):
                best[t] = (d, chain(t))
    return best


def kg_retrieve(query: str, from_station: str | None = None, max_minutes: float = 30, max_walk: float = 10, limit: int = 10):
    """Link the words to places, expand along rides and walks in the Bay graph, rank by meaning and graph distance."""
    g = G.G()
    recs, docs = S.corpus()
    pos = {id(t): i for i, t in enumerate(recs)}
    if from_station:
        s0 = D.station(from_station)
        if not s0:
            return {"error": f"not a station: {from_station!r}; use a BART or Caltrain station name"}
        seeds_st = [s0["id"]]
        linked = []
    else:  # link first: the stations of the best-matching places anywhere
        reachable = [i for i, t in enumerate(recs) if g["near_station"].get(id(t))]  # link only to nodes the graph connects
        linked = [recs[reachable[k]] for k in S.rank(query, reachable, "hybrid")[:8]]
        seeds_st = list(dict.fromkeys(g["near_station"][id(t)][0]["id"] for t in linked if g["near_station"].get(id(t))))[:4]
        if not seeds_st:
            return {"query": query, "expanded_from": [], "linked": [t["name"] for t in linked[:5]], "count": 0, "results": [],
                    "note": "no linked place is near a station"}
    reach = _paths_from(seeds_st, float(max_minutes))
    cand = {}
    for sid, (d, chain) in reach.items():
        for t, w in g["station_near"].get(sid, []):
            if w <= float(max_walk) and id(t) in pos:
                cost = d + w
                if id(t) not in cand or cost < cand[id(t)][0]:
                    cand[id(t)] = (cost, t, sid, w, d, chain)
    if not cand:
        return {"query": query, "expanded_from": [g["stations"][s_]["name"] for s_ in seeds_st], "linked": [t["name"] for t in linked[:5]],
                "count": 0, "results": []}
    items = list(cand.values())
    idx = [pos[id(c[1])] for c in items]
    sem = S.rank(query, idx, "hybrid")
    r_sem = {k: r for r, k in enumerate(sem)}
    r_dist = {k: r for r, k in enumerate(sorted(range(len(items)), key=lambda k: items[k][0]))}
    order = sorted(range(len(items)), key=lambda k: -(1 / (10 + r_sem[k]) + 0.25 / (10 + r_dist[k])))  # meaning first, distance second
    nm = lambda sid: g["stations"][sid]["name"]  # noqa: E731
    out = []
    for k in order[: int(limit)]:
        cost, t, sid, w, d, chain = items[k]
        path = (f"{w:.0f} min walk from {nm(sid)}" + (f", {d:.0f} min ride from {nm(chain[0])}" if len(chain) > 1 else ""))
        nb = g["nb_of"].get(id(t))
        out.append({"name": t["name"], "kind": t.get("cat"), "about": docs[pos[id(t)]][:150], "station": nm(sid),
                    "walk_min": round(w, 1), "ride_min": round(d, 1), "path": path, **({"neighborhood": nb} if nb else {})})
    return {"query": query, "expanded_from": [nm(s) for s in seeds_st], "linked": [t["name"] for t in linked[:5]],
            "count": len(items), "results": out, "method": "link (BM25 + embeddings) → expand (rides, walks) → rank (meaning + graph distance)"}


TOOLS = {"kg_retrieve": kg_retrieve}
TOOL_SCHEMAS = [
    {"name": "kg_retrieve", "description": (
        "Knowledge-graph retrieval over the Bay: places, stations and neighborhoods as nodes with text, linked by walking and "
        "riding minutes. Give plain words (a curiosity, kinds of place); it links them to places, expands along rides and walks "
        "from a station (the one you name in from_station, or else the stations of the best-matching places) within max_minutes "
        "of riding and max_walk of walking, and ranks what it reaches by meaning and graph distance. Each result has its path "
        "in the graph (walk from a station, ride from the start)."),
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}, "from_station": {"type": "string"},
                      "max_minutes": {"type": "number", "default": 30}, "max_walk": {"type": "number", "default": 10},
                      "limit": {"type": "integer", "default": 10}}, "required": ["query"], "additionalProperties": False}},
]


# ------------------------------------------------------------------ Spatial-RAG-style retrieval (a rung of the ladder)
def spatial_rag(query: str, from_station: str, to_station: str | None = None, max_minutes: float = 30, max_walk: float = 10,
                limit: int = 10):
    """Spatial filter first, then Pareto ranking of meaning and distance (in the spirit of Spatial-RAG, Yu et al. 2025):
    the caller states the region (the route from_station -> to_station, or everything within max_minutes of from_station);
    places of any kind within max_walk of those stations are candidates; each is scored on relevance to the words (hybrid
    rank) and on distance (riding + walking minutes); results come in Pareto layers (layer 1: no candidate is both more
    relevant and closer), most relevant first within a layer."""
    g = G.G()
    recs, docs = S.corpus()
    pos = {id(t): i for i, t in enumerate(recs)}
    head = ([{"op": "route", "from": from_station, "to": to_station}] if to_station else
            [{"op": "reach", "from": [from_station], "max_minutes": max_minutes}])
    ex = D.execute(head)
    if "error" in ex:
        return {"error": ex["error"], "fix": ex.get("fix")}
    cand = {}
    for sid, sv in ex["stations"].items():
        for t, w in g["station_near"].get(sid, []):
            if w <= float(max_walk) and id(t) in pos and (id(t) not in cand or sv["ride"] + w < cand[id(t)][0]):
                cand[id(t)] = (sv["ride"] + w, t, sid, w, sv["ride"])
    if not cand:
        return {"query": query, "count": 0, "results": []}
    items = list(cand.values())
    rel = S.rank(query, [pos[id(c[1])] for c in items], "hybrid")
    r_rel = {k: r for r, k in enumerate(rel)}
    left, layers = set(range(len(items))), []
    while left and sum(len(x) for x in layers) < limit:
        front = [k for k in left if not any(r_rel[j] <= r_rel[k] and items[j][0] <= items[k][0] and (r_rel[j], items[j][0]) != (r_rel[k], items[k][0]) for j in left)]
        layers.append(sorted(front, key=lambda k: r_rel[k]))
        left -= set(front)
    nm = lambda sid: g["stations"][sid]["name"]  # noqa: E731
    out = []
    for li, layer in enumerate(layers, 1):
        for k in layer:
            cost, t, sid, w, ride = items[k]
            out.append({"name": t["name"], "kind": t.get("cat"), "station": nm(sid), "walk_min": round(w, 1), "ride_min": round(ride, 1),
                        "pareto_layer": li, "about": docs[pos[id(t)]][:140]})
    return {"query": query, "region": [nm(s) for s in list(ex["stations"])[:20]], "count": len(items), "results": out[: int(limit)],
            "method": "spatial filter (route or reach) → Pareto layers of relevance (BM25 + embeddings) and distance"}


# ------------------------------------------------------------------ facts for a corrective (agentic) RAG loop
def place_facts(name: str, near_station: str | None = None):
    """What the data says about a place, to check a candidate against a person's limits: kind, walking minutes from a
    station (if given) and from its nearest station, SF neighborhood, and whether it is famous (a Wikipedia article)."""
    from solver import matches, walk_min
    ms = [m for m in matches(name) if m["kind"] in ("place", "essential")]
    if not ms:
        return {"name": name, "found": False}
    st = D.station(near_station) if near_station else None
    if st:
        ms = sorted(ms, key=lambda m: walk_min(st, m))
    g = G.G()
    out = []
    for m in ms[:3]:
        ns = g["near_station"].get(id(m))
        out.append({"name": m["name"], "kind": m.get("cat"), "famous": bool(m.get("fame")),
                    **({"walk_min_from_" + st["name"]: round(walk_min(st, m), 1)} if st else {}),
                    **({"nearest_station": ns[0]["name"], "nearest_walk_min": round(ns[1], 1)} if ns else {"nearest_station": None}),
                    **({"neighborhood": g["nb_of"].get(id(m))} if g["nb_of"].get(id(m)) else {})})
    return {"name": name, "found": True, "matches": out, "more": max(0, len(ms) - 3)}


TOOLS.update({"spatial_rag": spatial_rag, "place_facts": place_facts})
TOOL_SCHEMAS += [
    {"name": "spatial_rag", "description": (
        "Spatial retrieval: you state the region (the route from_station → to_station, or everything within max_minutes of "
        "from_station), it takes the places within max_walk of those stations and ranks them in Pareto layers of relevance to "
        "your words (BM25 + embeddings) and distance (riding + walking minutes)."),
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}, "from_station": {"type": "string"},
                      "to_station": {"type": "string"}, "max_minutes": {"type": "number", "default": 30},
                      "max_walk": {"type": "number", "default": 10}, "limit": {"type": "integer", "default": 10}},
                      "required": ["query", "from_station"], "additionalProperties": False}},
    {"name": "place_facts", "description": (
        "Check a candidate: what the data says about a place (kind, walking minutes from a station you name and from its "
        "nearest station, SF neighborhood, whether it is famous). Use it to verify picks against a person's limits."),
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}, "near_station": {"type": "string"}},
                      "required": ["name"], "additionalProperties": False}},
]
