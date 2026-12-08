"""Discovery over the Bay graph (C08): a small program language an agent writes, and a search-box baseline.

Retrieval answers a request the person can state ("a bookshop near Palo Alto"): the query fixes the answer set.
Discovery answers a request whose target the person cannot name ("something I'd enjoy on my way home"): the agent
composes relations the person did not name (the line they ride anyway, a short walk, the long tail), and every result
carries the path that justifies it. The model writes the program; this engine runs it over the published data and
answers with results or a typed error (LLM-Modulo: generate, then check with something the model cannot argue with).

A program is a list of steps run left to right over a frame of stations or places:
  from      {"station": S}                              stations: one station
  route     {"from": S, "to": S}                        stations on the fastest rail path, riding minutes from `from`
  reach     {"from": [S, ...], "max_minutes": m}        stations within m riding minutes of every `from` (one or more)
  near      {"kinds": [k, ...], "max_walk": w}          stations -> places of those kinds within w walking minutes (w <= 15)
  long_tail {"max_fame": 0}                             places with at most that many Wikipedia language editions
  match     {"words": [w, ...]}                         places whose name or description (Wikidata, artwork type, notes)
                                                        contains any of the words: the curiosity, not just the kind
  exclude   {"names": [...]} or {"near_station": S, "max_walk": w}   drop named places or stations / places near a station
  rank      {"by": "walk" | "ride" | "total" | "fame"}  ascending (fame ascending = least known first)
  diversify {"by": "station" | "kind", "per": k}        at most k results per station or per kind
  limit     {"n": k}
  count_near {"kinds": [...], "max_walk": w, "as": name}  stations: add how many places of those kinds are within the walk
  keep      {"at_least": {name: n, ...}}                stations: keep those with at least n of each count_near score
  pareto    {"objectives": {attr: "min" | "max", ...}}  stations: keep those no other station beats on every objective;
                                                        attrs: ride (the longest ride from the starts), ride_total, or a
                                                        count_near name

A call may also state the request it serves, {"request": {"type": "way_home" | "outing" | "meet", "stations": [...]}}; the
engine then warns when the program does not encode it (way home: a route between the two stations; outing: reach from
home; meet: reach from both). The warning is a check on the request, as the typed errors are a check on the program.

Same definitions as the rest of way2bay: riding minutes from the GTFS timetables (weekday 07-10 median, BART and
Caltrain, change at Millbrae by walking); walking minutes = straight line x 1.3 at 80 m/min; fame = Wikipedia
language editions (Wikidata). Read-only; no model calls.
"""
from __future__ import annotations

import re
from functools import lru_cache

import geo
import graph as G
from solver import KINDS, kind_of, matches, walk_min

MAX_STEPS = 12
SHOW = 15
OPS = ("from", "route", "reach", "near", "long_tail", "match", "exclude", "rank", "diversify", "limit", "count_near", "keep", "pareto")
EXTRA = {  # everyday words for kinds the solver's vocabulary does not name
    "little free library": "public_bookcase", "public bookcase": "public_bookcase", "bookcase": "public_bookcase",
    "community garden": "community_garden", "garden": "community_garden", "makerspace": "hackerspace",
    "bike shop": "bike_shop", "art shop": "art_shop", "art supplies": "art_shop", "climbing gym": "climbing",
    "movie theater": "cinema", "cinema": "cinema", "farmers market": "market", "market": "market",
    "history": "historic", "view": "viewpoint", "lookout": "viewpoint", "hike": "trailhead", "trail": "trailhead",
}


@lru_cache(maxsize=1)
def cats() -> frozenset:
    return frozenset(t["cat"] for t in G.G()["things"])


@lru_cache(maxsize=1)
def texts() -> dict:
    """Lower-case searchable text per place id: name, curated name, Wikidata description, notes, artwork type."""
    import duckdb
    P = (geo.DATA / "parquet").as_posix()
    rows = duckdb.connect().execute(f"SELECT id, lower(concat_ws(' ', name, curated_name, wdesc, note, art)) FROM '{P}/places.parquet'").fetchall()
    return {str(i): t or "" for i, t in rows}


def cat_of(word: str):
    """A kind word -> the data's category, or None."""
    w = str(word).strip().lower().replace("-", " ")
    for cand in (w, w.replace(" ", "_"), w.rstrip("s"), w.rstrip("s").replace(" ", "_")):
        if cand in cats():
            return cand
        if cand in EXTRA:
            return EXTRA[cand]
        c = kind_of(cand)[1]
        if c in cats():
            return c
    return None


SYN = {"st": "street", "ave": "avenue", "intl": "international", "sfo": "san francisco international airport", "sf": "san francisco",
       "ctr": "center", "dtwn": "downtown"}
DROP = {"bart", "caltrain", "station", "stn", "the"}


def _toks(s):
    return {w for x in geo.norm(s).split() for w in SYN.get(x, x).split() if w not in DROP}


def station(name):
    """A station by a name as people write it ('24th St Mission', 'Palo Alto', 'Berkeley BART'): exact, then token overlap."""
    g = G.G()
    n = G._node(name) if name else None
    if n and n.get("kind") == "station":
        return n
    want = _toks(name or "")
    if not want:
        return None
    scored = sorted(((len(want & (t := _toks(s["name"]) | _toks(s.get("alias") or ""))) / len(want | t), s) for s in g["stations"].values()),
                    key=lambda x: -x[0])
    sys_hint = "bart" if "bart" in geo.norm(name) else "caltrain" if "caltrain" in geo.norm(name) else None
    top = [x for x in scored if x[0] == scored[0][0] and (not sys_hint or x[1]["cat"] == sys_hint)] or [x for x in scored if x[0] == scored[0][0]]
    return top[0][1] if top and top[0][0] >= 0.5 else None


def _suggest(name):
    g = G.G()
    want = _toks(name or "")
    scored = sorted(g["stations"].values(), key=lambda s: -len(want & (_toks(s["name"]) | _toks(s.get("alias") or ""))))
    return [s["name"] for s in scored[:3]]


def _station(name):
    n = station(name) if name else None
    if n:
        return n, None
    n = G._node(name) if name else None
    if n and n.get("kind") != "neighborhood":
        ns = G.G()["near_station"].get(id(n))
        return None, f"{name!r} is a {n.get('kind')}, not a station" + (f"; its nearest station is {ns[0]['name']!r} ({ns[1]:.0f} min walk)" if ns else "")
    return None, f"station not found: {name!r}; closest names: {_suggest(name)}"


def _sp(src_id):
    dist, prev = G._dijkstra(src_id)
    def chain(dst):
        out = [dst]
        while out[-1] != src_id:
            out.append(prev[out[-1]])
        return out[::-1]
    return dist, chain


def _fame(t):
    return t.get("fame") or 0


def _err(i, step, msg, fix=None):
    return {"error": msg, "step": i, "op": (step or {}).get("op") if isinstance(step, dict) else None,
            **({"fix": fix} if fix else {})}


def run(steps, request=None):
    """Run a program; returns {"frame", "count", "results", "program"[, "warnings"]} or {"error", "step", "fix"}."""
    out = execute(steps)
    if "error" in out:
        return out
    res = _render(out["frame"], out["stations"], out["places"], out["program"])
    warn = check_request(out["program"], request) if request else []
    if warn:
        res["warnings"] = warn
    return res


def check_request(steps, request):
    """Does the program encode the request's structure? A list of warnings (empty when it does)."""
    if isinstance(steps, dict):
        steps = steps.get("steps", [])
    typ = (request or {}).get("type")
    want = [x for x in (station(n) for n in (request or {}).get("stations") or []) if x]
    ids = {x["id"] for x in want}
    names = " and ".join(x["name"] for x in want)
    route = next((st for st in steps if isinstance(st, dict) and st.get("op") == "route"), None)
    reach = next((st for st in steps if isinstance(st, dict) and st.get("op") == "reach"), None)
    srcs = set()
    if reach:
        f = reach.get("from")
        srcs = {x["id"] for x in (station(n) for n in (f if isinstance(f, list) else [f])) if x}
    if typ == "way_home":
        ends = {x["id"] for x in (station(route.get("from")), station(route.get("to"))) if x} if route else set()
        if not route or not ids <= ends:
            return [f"the request is the way home between {names}: use route from the weekly station to home"]
    elif typ == "meet":
        if not reach or not ids <= srcs:
            return [f"the request is to meet between {names}: reach must start from every one of them"]
    elif typ == "outing":
        if not (reach or route) or (reach and not ids <= srcs):
            return [f"the request is an outing from {names}: reach from there"]
    elif typ:
        return [f"unknown request type {typ!r}: way_home, outing or meet"]
    return []


def execute(steps):
    """Run a program and return the raw frame: {"frame", "stations": {sid: {ride, chain}}, "places": [{t, sid, walk, ride, chain}]}."""
    g = G.G()
    if isinstance(steps, dict) and "steps" in steps:
        steps = steps["steps"]
    if not isinstance(steps, list) or not steps:
        return _err(None, None, "a program is a non-empty list of steps", 'e.g. [{"op": "from", "station": "Glen Park BART"}, {"op": "near", "kinds": ["books"], "max_walk": 10}]')
    if len(steps) > MAX_STEPS:
        return _err(None, None, f"at most {MAX_STEPS} steps")
    frame, st, pl = None, {}, []  # st: sid -> {ride, chain}; pl: list of {t, sid, walk, ride, chain}
    for i, s in enumerate(steps):
        if not isinstance(s, dict) or s.get("op") not in OPS:
            return _err(i, s, f"unknown op {s.get('op') if isinstance(s, dict) else s!r}", f"ops: {', '.join(OPS)}")
        op = s["op"]
        if op == "from":
            n, e = _station(s.get("station"))
            if e:
                return _err(i, s, e)
            frame, st = "stations", {n["id"]: {"ride": 0.0, "chain": [n["id"]]}}
        elif op == "route":
            a, e1 = _station(s.get("from"))
            b, e2 = _station(s.get("to"))
            if e1 or e2:
                return _err(i, s, e1 or e2)
            dist, chain = _sp(a["id"])
            if b["id"] not in dist:
                return _err(i, s, f"no rail path from {a['name']} to {b['name']} in the 07-10 weekday timetable")
            path = chain(b["id"])
            frame, st = "stations", {sid: {"ride": dist[sid], "chain": path[: k + 1]} for k, sid in enumerate(path)}
        elif op == "reach":
            srcs = s.get("from")
            srcs = [srcs] if isinstance(srcs, str) else srcs
            try:
                m = float(s.get("max_minutes"))
            except (TypeError, ValueError):
                return _err(i, s, "reach needs max_minutes (a number)")
            if not srcs:
                return _err(i, s, "reach needs from: a station or a list of stations")
            per = []
            for name in srcs:
                n, e = _station(name)
                if e:
                    return _err(i, s, e)
                per.append((n, *_sp(n["id"])))
            ok = set.intersection(*[{sid for sid, d in dist.items() if d <= m} for _, dist, _ in per])
            frame = "stations"
            st = {sid: {"ride": max(dist[sid] for _, dist, _ in per), "chain": per[0][2](sid),
                        "each": {n["name"]: round(dist[sid], 1) for n, dist, _ in per}} for sid in ok}
        elif op == "near":
            if frame != "stations":
                return _err(i, s, "near starts from stations", "put from, route or reach before near")
            kinds = s.get("kinds") or ([s["kind"]] if s.get("kind") else [])
            want = {k: cat_of(k) for k in kinds if str(k).lower() != "any"}
            if any(str(k).lower() == "any" for k in kinds):  # every kind (narrow with match)
                want.update({c: c for c in cats()})
            bad = [k for k, c in want.items() if c is None]
            if not kinds or bad:
                return _err(i, s, f"unknown kind(s): {bad or 'none given'}", f"kinds: {', '.join(sorted(cats()))}")
            try:
                w = float(s.get("max_walk", 10))
            except (TypeError, ValueError):
                return _err(i, s, "max_walk must be a number of minutes")
            if w > G.NEAR_MIN:
                return _err(i, s, f"near covers walks up to {G.NEAR_MIN:g} minutes", f"use max_walk <= {G.NEAR_MIN:g}")
            want_c, best = set(want.values()), {}
            for sid, sv in st.items():
                for t, wk in g["station_near"].get(sid, []):
                    if t["cat"] in want_c and wk <= w:
                        cur = best.get(id(t))
                        if cur is None or sv["ride"] + wk < cur["ride"] + cur["walk"]:
                            best[id(t)] = {"t": t, "sid": sid, "walk": wk, "ride": sv["ride"], "chain": sv["chain"]}
            frame, pl = "places", sorted(best.values(), key=lambda p: (p["ride"] + p["walk"], p["t"]["name"]))
        elif op == "long_tail":
            if frame != "places":
                return _err(i, s, "long_tail filters places", "put near before long_tail")
            mf = float(s.get("max_fame", 0))
            pl = [p for p in pl if _fame(p["t"]) <= mf]
        elif op == "match":
            if frame != "places":
                return _err(i, s, "match filters places", "put near before match")
            words = [str(w).lower().strip() for w in (s.get("words") or []) if str(w).strip()]
            if not words:
                return _err(i, s, "match needs words", 'e.g. {"op": "match", "words": ["creek", "mural"]}')
            stems = [w[:-1] if len(w) > 4 and w.endswith("s") else w for w in words]
            T = texts()
            pl = [p for p in pl if any(w in T.get(str(p["t"]["id"]), p["t"]["name"].lower()) for w in stems)]
        elif op == "exclude":
            names = {geo.norm(n) for n in s.get("names") or []}
            if s.get("near_station"):
                n, e = _station(s["near_station"])
                if e:
                    return _err(i, s, e)
                w = float(s.get("max_walk", 10))
                if frame == "places":
                    pl = [p for p in pl if walk_min(n, p["t"]) > w]
                elif frame == "stations":
                    st = {k: v for k, v in st.items() if walk_min(n, g["stations"][k]) > w}
            if names:
                if frame == "places":
                    pl = [p for p in pl if geo.norm(p["t"]["name"]) not in names]
                elif frame == "stations":
                    st = {k: v for k, v in st.items() if geo.norm(g["stations"][k]["name"]) not in names
                          and geo.norm(g["stations"][k].get("alias") or "") not in names}
            if not names and not s.get("near_station"):
                return _err(i, s, "exclude needs names or near_station")
        elif op == "rank":
            by = s.get("by", "total")
            key = {"walk": lambda p: p["walk"], "ride": lambda p: p["ride"], "total": lambda p: p["ride"] + p["walk"],
                   "fame": lambda p: _fame(p["t"])}.get(by)
            if key is None:
                return _err(i, s, f"rank by {by!r}?", "by: walk, ride, total or fame")
            if frame == "places":
                pl = sorted(pl, key=key)
            elif by in ("ride", "total"):
                st = dict(sorted(st.items(), key=lambda kv: kv[1]["ride"]))
        elif op == "diversify":
            if frame != "places":
                return _err(i, s, "diversify works on places")
            by, per = s.get("by", "station"), int(s.get("per", 1))
            if by not in ("station", "kind"):
                return _err(i, s, f"diversify by {by!r}?", "by: station or kind")
            seen, out = {}, []
            for p in pl:
                k = p["sid"] if by == "station" else p["t"]["cat"]
                if seen.get(k, 0) < per:
                    seen[k] = seen.get(k, 0) + 1
                    out.append(p)
            pl = out
        elif op == "count_near":
            if frame != "stations":
                return _err(i, s, "count_near scores stations", "put from, route or reach before count_near")
            kinds = s.get("kinds") or []
            want_c = {cat_of(k) for k in kinds}
            if not kinds or None in want_c:
                return _err(i, s, f"unknown kind(s) in {kinds}", f"kinds: {', '.join(sorted(cats()))}")
            w, name = float(s.get("max_walk", 10)), str(s.get("as") or "count")
            for sid, sv in st.items():
                sv.setdefault("attrs", {})[name] = sum(1 for t, wk in g["station_near"].get(sid, []) if t["cat"] in want_c and wk <= w)
        elif op == "keep":
            if frame != "stations":
                return _err(i, s, "keep filters stations")
            mins = s.get("at_least") or {}
            st = {k: v for k, v in st.items() if all((v.get("attrs") or {}).get(a, 0) >= n for a, n in mins.items())}
        elif op == "pareto":
            if frame != "stations":
                return _err(i, s, "pareto works on stations", "put reach (and count_near) before pareto")
            obj = s.get("objectives") or {}
            if not obj or any(d not in ("min", "max") for d in obj.values()):
                return _err(i, s, "pareto needs objectives {attr: min|max}", 'e.g. {"ride": "min", "liked": "max"}')
            def val(sv, a):
                if a == "ride":
                    return sv["ride"]
                if a == "ride_total":
                    return sum((sv.get("each") or {"x": sv["ride"]}).values())
                return (sv.get("attrs") or {}).get(a)
            missing = [a for a in obj if any(val(sv, a) is None for sv in st.values())]
            if missing:
                return _err(i, s, f"unknown objective(s) {missing}", "use ride, ride_total, or a name given to count_near")
            vec = {sid: tuple(val(sv, a) if d == "min" else -val(sv, a) for a, d in obj.items()) for sid, sv in st.items()}
            keep = {sid for sid, v in vec.items()
                    if not any(all(o <= x for o, x in zip(w_, v)) and w_ != v for w_ in vec.values())}
            st = {k: v for k, v in st.items() if k in keep}
        elif op == "limit":
            n = int(s.get("n", 10))
            if frame == "places":
                pl = pl[:n]
            else:
                st = dict(list(st.items())[:n])
    return {"frame": frame, "stations": st, "places": pl, "program": steps}


def _render(frame, st, pl, steps):
    g = G.G()
    nm = lambda sid: g["stations"][sid]["name"]  # noqa: E731
    def path(chain, ride):
        if len(chain) == 1:
            return f"at {nm(chain[0])}"
        return f"ride {ride:.0f} min from {nm(chain[0])} ({len(chain) - 1} stop{'s' * (len(chain) > 2)}) to {nm(chain[-1])}"
    if frame == "stations":
        rows = [{"station": nm(sid), "ride_min": round(v["ride"], 1), "path": path(v["chain"], v["ride"]),
                 **({"ride_min_from_each": v["each"]} if v.get("each") and len(v["each"]) > 1 else {}), **(v.get("attrs") or {})}
                for sid, v in sorted(st.items(), key=lambda kv: kv[1]["ride"])]
    else:
        rows = [{"name": p["t"]["name"], "kind": p["t"]["cat"], "station": nm(p["sid"]), "ride_min": round(p["ride"], 1),
                 "walk_min": round(p["walk"], 1), "fame": _fame(p["t"]),
                 "path": f"{path(p['chain'], p['ride'])}, then walk {p['walk']:.0f} min"} for p in pl]
    out = {"frame": frame, "count": len(rows), "results": rows[:SHOW], "program": steps}
    if len(rows) > SHOW:
        out["note"] = f"showing {SHOW} of {len(rows)}; narrow with long_tail, exclude, rank, diversify or limit"
    if not rows:
        out["note"] = "no results: loosen a constraint (more minutes, more kinds) or check the stations"
    return out


def discover(steps, request=None):
    return run(steps, request)


# ------------------------------------------------------------------ the retrieval baseline: a search box
STOP = {"near", "with", "from", "that", "this", "some", "place", "places", "good", "best", "quiet", "nice", "the", "and", "for"}


def search(query: str, near=None, max_walk: float = 15):
    """The ranked hits [(relevance, fame, walk, record)] of a search; `near` is a record or None."""
    q = str(query or "").lower()
    words = [w for w in re.findall(r"[a-z]+", q) if w not in STOP]
    want = {c for c in (cat_of(w) for w in words + [" ".join(p) for p in zip(words, words[1:])]) if c}
    toks = [w for w in words if len(w) >= 4]
    anchor, rows = near, []
    for t in G.G()["things"]:
        name = t["name"].lower()
        rel = (2 if t["cat"] in want else 0) + sum(1 for w in toks if w in name)
        if not rel:
            continue
        d = walk_min(anchor, t) if anchor else None
        if anchor and d > float(max_walk):
            continue
        rows.append((rel, _fame(t), d or 0.0, t))
    rows.sort(key=lambda r: (-r[0], -r[1], r[2], r[3]["name"]))
    return rows


def search_places(query: str, near: str | None = None, max_walk: float = 15, limit: int = 10):
    """Keyword search, ranked as a search box ranks: relevance (kind or name match), then prominence, then distance."""
    anchor = None
    if near:
        anchor = station(near) or next(iter(matches(near)), None)
        if not anchor:
            return {"error": f"not found: {near!r}"}
    rows = search(query, anchor, max_walk)
    res = [{"name": t["name"], "kind": t["cat"], "fame": f, **({"walk_min": round(d, 1)} if anchor else {})} for _, f, d, t in rows[: int(limit)]]
    return {"query": query, "near": anchor["name"] if anchor else None, "count": len(rows), "results": res}


TOOLS = {"discover": discover, "search_places": search_places}
TOOL_SCHEMAS = [
    {"name": "discover", "description": (
        "Run a small program over the Bay graph (BART and Caltrain stations linked by riding minutes; places linked to stations by walks) "
        "and get places with the path that reaches each. Steps run left to right: "
        "from {station} | route {from, to} | reach {from: [stations], max_minutes} (stations within that ride of every from) -> stations; "
        "near {kinds: [...], max_walk <= 15} -> places of those kinds near those stations; "
        "long_tail {max_fame: 0} (places without Wikipedia articles) | match {words: [...]} (name or description contains a word: carry the curiosity) | "
        "exclude {names: [...]} or {near_station, max_walk} | "
        "rank {by: walk|ride|total|fame} | diversify {by: station|kind, per} | limit {n}. "
        "For decisions on stations: count_near {kinds, max_walk, as} scores each station; keep {at_least: {<as>: n}} filters; pareto {objectives: {ride|ride_total|<as>: min|max}} keeps "
        "the stations no other beats on every objective. "
        "Kinds include books, public_bookcase, library, gallery, artwork, art_shop, museum, historic, viewpoint, park, community_garden, "
        "trailhead, peak, stage, cinema, bakery, market, cafe, hackerspace, coworking, climbing, bike_shop, observatory. "
        "Kinds may be [\"any\"] (then narrow with match). Optionally state the request, {type: way_home|outing|meet, stations}, and the engine "
        "warns if the program does not encode it. Errors say which step failed and how to fix it. Riding minutes: weekday 07-10 timetable median; walking: straight line x 1.3 at 80 m/min."),
     "input_schema": {"type": "object", "properties": {"steps": {"type": "array", "items": {"type": "object"},
                      "description": "e.g. [{\"op\": \"route\", \"from\": \"Palo Alto Caltrain\", \"to\": \"24th St Mission BART\"}, {\"op\": \"near\", \"kinds\": [\"books\", \"gallery\"], \"max_walk\": 8}, {\"op\": \"long_tail\"}, {\"op\": \"diversify\", \"by\": \"station\", \"per\": 1}]"},
                      "request": {"type": "object", "description": "optional: the request this program serves, e.g. {\"type\": \"meet\", \"stations\": [\"Balboa Park BART\", \"Lake Merritt BART\"]}",
                                  "properties": {"type": {"type": "string", "enum": ["way_home", "outing", "meet"]}, "stations": {"type": "array", "items": {"type": "string"}}}}},
                      "required": ["steps"], "additionalProperties": False}},
    {"name": "search_places", "description": (
        "Search places by words (a kind like 'bookshop' or 'gallery', or part of a name), optionally within a walk of a named place or "
        "station. Ranked like a search box: relevance, then prominence (Wikipedia languages), then distance."),
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}, "near": {"type": "string"},
                      "max_walk": {"type": "number", "default": 15}, "limit": {"type": "integer", "default": 10}},
                      "required": ["query"], "additionalProperties": False}},
]
