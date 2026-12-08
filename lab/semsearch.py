"""Semantic search over every place (C08's strong retrieval baseline): BM25 + dense embeddings, fused by reciprocal rank.

The search box (`discover.search_places`) matches kind words and name fragments and ranks by prominence: a weak
retriever. This is the strong one, so "retrieval vs discovery" is tested against real retrieval:

- **Documents.** Every place, essential and AI company the graph knows, written out as text: name, kind, Wikidata
  description, notes, artwork type, SF neighborhood (or nothing outside SF), and its nearest BART/Caltrain station with
  walking minutes.
- **Sparse.** BM25 (k1 = 1.5, b = 0.75) over lower-cased word tokens.
- **Dense.** BAAI/bge-small-en-v1.5 (384 dimensions, via fastembed, runs locally); queries use the model's retrieval
  instruction prefix. Embeddings are cached in ~/.cache/way2bay/semsearch/ (keyed by the data's build date), not committed.
- **Fusion.** Reciprocal rank fusion, score = 1/(60 + rank_bm25) + 1/(60 + rank_dense).
- **Filters,** the same as the search box: near a named place or station within a walk; optionally kinds.

Exposed as the MCP tool `semantic_search` (toolset `semantic`) in the repository and local servers only: the file GitHub
Pages serves stays dependency-light, and this needs fastembed and a model download (~70 MB).
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import discover as D
import geo
import graph as G
from solver import matches, walk_min

MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
CACHE = Path.home() / ".cache" / "way2bay" / "semsearch"
STOP = set("a an the and or of to in on at for from with by is are near any some place places that this my me i we our".split())


def _tok(s):
    return [w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in STOP and len(w) > 1]


INDEX = __import__("os").environ.get("WAY2BAY_INDEX", "v1")  # v2: enriched documents (creeks, trails, streets, locations); no chains


@lru_cache(maxsize=1)
def corpus():
    """(records, documents): one text document per thing in the graph (index v1), or the enriched index v2."""
    if INDEX == "v2":
        return corpus_v2()
    g = G.G()
    T = D.texts()
    recs, docs = [], []
    for t in g["things"]:
        ns = g["near_station"].get(id(t))
        nb = g["nb_of"].get(id(t))
        extra = T.get(str(t["id"]), "")
        kind = (t.get("cat") or "").replace("_", " ")
        where = (f" In {nb}, San Francisco." if nb else "") + (f" {ns[1]:.0f} min walk from {ns[0]['name']}." if ns else "")
        recs.append(t)
        docs.append(f"{t['name']}. A {kind}. {extra if extra and extra != t['name'].lower() else ''}{where}".strip())
    return recs, docs


@lru_cache(maxsize=1)
def corpus_v2():
    """Index v2: each document also says which creek it sits beside (and whether that creek runs in a culvert there), which
    trail it is on, its street, and where it is (nearest station at any distance, SF neighborhood); chain stores (a name
    shared by more than 20 essentials) are left out. Creeks and trails are the map's own layers (creeks.geojson,
    trails.geojson); "beside" = within 150 m."""
    import duckdb
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    g = G.G()
    T = D.texts()
    P = (geo.DATA / "parquet").as_posix()
    street = {str(i): (st or ad) for i, st, ad in duckdb.connect().execute(f"SELECT id, street, addr FROM '{P}/places.parquet'").fetchall()}
    KX, KY = 87_900.0, 111_000.0  # metres per degree at the Bay's latitude
    def scaled(geom):
        from shapely.ops import transform
        return transform(lambda x, y, z=None: (x * KX, y * KY), geom)
    layers = {}
    for name in ("creeks", "trails"):
        feats = json.loads((geo.DATA / f"{name}.geojson").read_text())["features"]
        geoms = [scaled(shape(f["geometry"])) for f in feats]
        layers[name] = (STRtree(geoms), geoms, [f["properties"] for f in feats])
    def beside(name, pt):
        tree, geoms, props = layers[name]
        i = tree.nearest(pt)
        return props[i] if geoms[i].distance(pt) <= 150 else None
    names = Counter(t["name"].strip().lower() for t in g["things"] if t["kind"] == "essential")
    stations = list(g["stations"].values())
    recs, docs = [], []
    for t in g["things"]:
        if t["kind"] == "essential" and names[t["name"].strip().lower()] > 20:
            continue  # chain stores: never a discovery, only noise
        pt = Point(t["lon"] * KX, t["lat"] * KY)
        extra = T.get(str(t["id"]), "")
        kind = (t.get("cat") or "").replace("_", " ")
        bits = [f"{t['name']}. A {kind}."]
        if extra and extra != t["name"].lower():
            bits.append(extra.rstrip(".") + ".")
        st_ = street.get(str(t["id"]))
        if st_:
            bits.append(f"On {st_}.")
        c = beside("creeks", pt)
        if c:
            bits.append(f"Beside {c['name']}" + (" (here it runs in a culvert, underground)" if c.get("culvert") else "") +
                        (", a seasonal creek" if c.get("seasonal") else "") + ".")
        tr = beside("trails", pt)
        if tr:
            bits.append(f"On or by the {tr['name']}.")
        nb = g["nb_of"].get(id(t))
        if nb:
            bits.append(f"In {nb}, San Francisco.")
        ns = min(stations, key=lambda s_: walk_min(s_, t))
        bits.append(f"{walk_min(ns, t):.0f} min walk from {ns['name']}.")
        recs.append(t)
        docs.append(" ".join(bits))
    return recs, docs


@lru_cache(maxsize=1)
def bm25():
    _, docs = corpus()
    toks = [_tok(d) for d in docs]
    df = Counter(w for ts in toks for w in set(ts))
    n = len(docs)
    idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}
    avg = sum(len(ts) for ts in toks) / n
    return [Counter(ts) for ts in toks], [len(ts) for ts in toks], idf, avg


def _bm25_scores(query, idx):
    tf, ln, idf, avg = bm25()
    q = _tok(query)
    k1, b = 1.5, 0.75
    out = []
    for i in idx:
        s = 0.0
        for w in q:
            f = tf[i].get(w)
            if f:
                s += idf[w] * f * (k1 + 1) / (f + k1 * (1 - b + b * ln[i] / avg))
        out.append(s)
    return out


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding
    return TextEmbedding(MODEL)


@lru_cache(maxsize=1)
def embeddings():
    import numpy as np
    _, docs = corpus()
    build = json.loads((geo.DATA / "meta.json").read_text()).get("build_date", "unknown")
    path = CACHE / f"{MODEL.replace('/', '_')}-{build}-{INDEX}-{len(docs)}.npy"
    if path.exists():
        return np.load(path)
    CACHE.mkdir(parents=True, exist_ok=True)
    E = np.array(list(_model().embed(docs, batch_size=256)), dtype="float32")
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    np.save(path, E)
    return E


def rank(query, idx, mode="hybrid"):
    """Positions into idx, best first: by BM25, by embeddings, or by their reciprocal-rank fusion."""
    import numpy as np
    sparse = _bm25_scores(query, idx) if mode in ("bm25", "hybrid") else None
    if mode in ("dense", "hybrid"):
        q = np.array(list(_model().embed([QUERY_PREFIX + query]))[0], dtype="float32")
        q /= np.linalg.norm(q)
        dense = embeddings()[idx] @ q
    if mode == "bm25":
        return sorted(range(len(idx)), key=lambda k: -sparse[k])
    if mode == "dense":
        return sorted(range(len(idx)), key=lambda k: -dense[k])
    r_s = {i: r for r, i in enumerate(sorted(range(len(idx)), key=lambda k: -sparse[k]))}
    r_d = {i: r for r, i in enumerate(sorted(range(len(idx)), key=lambda k: -dense[k]))}
    return sorted(range(len(idx)), key=lambda k: -(1 / (60 + r_s[k]) + 1 / (60 + r_d[k])))


def semantic_search(query: str, near: str | None = None, max_walk: float = 15, kinds: list | None = None, limit: int = 10, mode: str = "hybrid"):
    """Places ranked by relevance to the words (BM25) and their meaning (embeddings), fused; optionally near a place."""
    import numpy as np
    recs, docs = corpus()
    anchor = None
    if near:
        anchor = D.station(near) or next(iter(matches(near)), None)
        if not anchor:
            return {"error": f"not found: {near!r}"}
    want = {D.cat_of(k) for k in (kinds or [])} - {None}
    idx = [i for i, t in enumerate(recs) if (not want or t.get("cat") in want) and (anchor is None or walk_min(anchor, t) <= float(max_walk))]
    if not idx:
        return {"query": query, "near": anchor["name"] if anchor else None, "count": 0, "results": []}
    fused = rank(query, idx, mode)
    g = G.G()
    out = []
    for k in fused[: int(limit)]:
        t = recs[idx[k]]
        ns = g["near_station"].get(id(t))
        out.append({"name": t["name"], "kind": t.get("cat"), "about": docs[idx[k]][:160],
                    **({"walk_min": round(walk_min(anchor, t), 1)} if anchor else {}),
                    **({"nearest_station": ns[0]["name"], "station_walk_min": round(ns[1], 1)} if ns else {})})
    return {"query": query, "near": anchor["name"] if anchor else None, "count": len(idx), "results": out,
            "method": {"hybrid": "BM25 + bge-small embeddings, reciprocal rank fusion", "bm25": "BM25", "dense": "bge-small embeddings"}[mode]}


def bm25_search(query: str, near: str | None = None, max_walk: float = 15, kinds: list | None = None, limit: int = 10):
    return semantic_search(query, near, max_walk, kinds, limit, mode="bm25")


def dense_search(query: str, near: str | None = None, max_walk: float = 15, kinds: list | None = None, limit: int = 10):
    return semantic_search(query, near, max_walk, kinds, limit, mode="dense")


TOOLS = {"semantic_search": semantic_search, "bm25_search": bm25_search, "dense_search": dense_search}
TOOL_SCHEMAS = [
    {"name": "semantic_search", "description": (
        "Semantic search over every place in the Bay Area data: describe what you want in plain words (a curiosity, a mood, "
        "kinds of place) and get places ranked by relevance to the words (BM25) and to their meaning (neural embeddings), "
        "fused. Each result has a short description, its kind, and its nearest BART/Caltrain station with walking minutes. "
        "Optionally only near a named place or station within a walk, or only some kinds."),
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}, "near": {"type": "string"},
                      "max_walk": {"type": "number", "default": 15}, "kinds": {"type": "array", "items": {"type": "string"}},
                      "limit": {"type": "integer", "default": 10}}, "required": ["query"], "additionalProperties": False}},
]
_PROPS = TOOL_SCHEMAS[0]["input_schema"]
TOOL_SCHEMAS += [
    {"name": "bm25_search", "description": "Keyword-relevance search (BM25) over every place's name and description: plain words in, places ranked by "
     "how well their text matches, each with its nearest BART/Caltrain station and walking minutes. Optionally near a place within a walk, or only some kinds.",
     "input_schema": _PROPS},
    {"name": "dense_search", "description": "Neural search (embeddings) over every place's name and description: describe what you want in plain words and "
     "get places ranked by closeness in meaning, each with its nearest BART/Caltrain station and walking minutes. Optionally near a place within a walk, or only some kinds.",
     "input_schema": _PROPS},
]
