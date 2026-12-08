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
