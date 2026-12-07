"""way2bay's symbolic planner (C04): give it constraints, it searches the published data and returns plans.

The agent translates a request into a spec; `solve(spec)` does the search; the eval's checkers (lab/evals/verify.py)
grade the answer independently. Exposed to agents as the MCP tool `solve`. Names resolve leniently (any record with
the name). Walking minutes = straight line × 1.3 at 80 m/min, as everywhere in way2bay.

Spec (JSON), by goal:
  walk       anchor, kinds[], leg_max_min, total_max_min          a walk from the anchor through one place of each kind
  nearby     anchor, kinds[], within_min, exclude[]               one place of each kind within a walk (not in exclude)
  weekend    anchor, kinds[], fame_min, radius_km                  famous places, each in a different SF neighborhood
  companies  stages[], system (bart|caltrain), within_min, count   AI companies at a stage near a station
  home_city  stanford_days, berkeley_days, max_hud_studio, exclude[]  cities ranked by weekly transit minutes
"""
from __future__ import annotations

import itertools
import re
from functools import lru_cache

import duckdb

import geo

WALK = geo.WALK  # (1.3, 80.0): detour factor, metres per minute

KINDS = {  # words an agent may use -> (table kind, category)
    "bookshop": ("place", "books"), "bookstore": ("place", "books"), "books": ("place", "books"),
    "cafe": ("place", "cafe"), "café": ("place", "cafe"), "coffee": ("place", "cafe"), "park": ("place", "park"),
    "museum": ("place", "museum"), "art gallery": ("place", "gallery"), "gallery": ("place", "gallery"),
    "library": ("place", "library"), "bakery": ("place", "bakery"), "viewpoint": ("place", "viewpoint"),
    "historic site": ("place", "historic"), "historic": ("place", "historic"), "public art": ("place", "artwork"),
    "piece of public art": ("place", "artwork"), "artwork": ("place", "artwork"), "theater": ("place", "stage"),
    "theater or music venue": ("place", "stage"), "music venue": ("place", "stage"), "stage": ("place", "stage"),
    "landmark": ("place", "landmark"), "grocery": ("essential", "grocery"), "grocery store": ("essential", "grocery"),
    "supermarket": ("essential", "grocery"), "pharmacy": ("essential", "pharmacy"), "laundromat": ("essential", "laundry"),
    "laundry": ("essential", "laundry"), "gym": ("essential", "gym"),
}
EXPERIENCE = ["museum", "gallery", "park", "viewpoint", "landmark", "attraction", "historic", "library", "stage", "books", "artwork", "peak", "observatory"]
GENERIC = {"viewpoint", "park", "mural", "playground", "statue", "garden", "plaque", "artwork", "sculpture", "monument", "memorial",
           "library", "cafe", "café", "bakery", "museum", "gallery", "bookstore", "bookshop", "vista point", "overlook", "view"}


def walk_min(a, b) -> float:
    return geo.haversine(a["lon"], a["lat"], b["lon"], b["lat"]) * WALK[0] / WALK[1]


def good_name(r) -> bool:
    """A place a person could look up: not a bare category word, not a lowercase tag, not unnamed, not a bar."""
    n = (r.get("name") or "").strip()
    bad = re.search(r"no name|unnamed|\blounge\b|\bbar\b|\bclub\b", n, re.I)
    return len(n) >= 4 and n.lower() not in GENERIC and not n.islower() and any(ch.isalpha() for ch in n) and not bad


@lru_cache(maxsize=1)
def index():
    """Every nameable thing: places, essentials, stations, AI companies (at their office), getaways, cities."""
    con = duckdb.connect()
    P = (geo.DATA / "parquet").as_posix()
    rows = []
    q = lambda s: con.execute(s).fetchall()  # noqa: E731
    for i, n, cn, cat, cl, fame, lon, lat in q(f"SELECT id, name, curated_name, cat, curated_layer, fame, lon, lat FROM '{P}/places.parquet' WHERE coalesce(curated_name, name) IS NOT NULL"):
        rows.append({"id": i, "name": cn or n, "kind": "place", "cat": cl or cat, "fame": fame or 0, "lon": lon, "lat": lat})
    for i, n, cat, lon, lat in q(f"SELECT id, name, cat, lon, lat FROM '{P}/living.parquet' WHERE name IS NOT NULL"):
        rows.append({"id": i, "name": n, "kind": "essential", "cat": cat, "fame": 0, "lon": lon, "lat": lat})
    for i, n, sysm, lon, lat in q(f"SELECT id, name, system, lon, lat FROM '{P}/stations.parquet'"):
        label = f"{n} {'BART' if sysm == 'bart' else 'Caltrain'}"
        rows.append({"id": i, "name": label, "alias": n, "kind": "station", "cat": sysm, "fame": 0, "lon": lon, "lat": lat})
    for i, n, stage, seg, lon, lat in q(f"""SELECT a.id, a.name, a.stage, a.ai_segment, p.lon, p.lat FROM '{P}/ai_companies.parquet' a
                                           JOIN '{P}/places.parquet' p ON p.id = a.place_id"""):
        rows.append({"id": i, "name": n, "kind": "ai_company", "cat": "ai_company", "stage": stage, "segment": seg, "fame": 0, "lon": lon, "lat": lat})
    for i, n, kind, km, trip, lon, lat in q(f"SELECT id, name, kind, km, trip, lon, lat FROM '{P}/getaways.parquet'"):
        rows.append({"id": i, "name": n, "kind": "getaway", "cat": kind, "km": km, "trip": trip, "fame": 0, "lon": lon, "lat": lat})
    by_name, by_id = {}, {}
    for r in rows:
        for nm in {r["name"], r.get("alias") or r["name"]}:
            by_name.setdefault(geo.norm(nm), []).append(r)
        by_id[str(r["id"])] = r
    cities = {geo.norm(c): dict(zip(("city", "hud_0br", "min_stanford", "min_berkeley", "walk15"), (c, h, s, b, w)))
              for c, h, s, b, w in q(f"SELECT city, hud_0br, min_stanford, min_berkeley, walk15 FROM '{P}/cities.parquet'")}
    return by_name, by_id, cities


def matches(ref) -> list[dict]:
    """All records a {name, id} (or a bare string) may refer to."""
    by_name, by_id, _ = index()
    if isinstance(ref, dict):
        if ref.get("id") is not None and str(ref["id"]) in by_id:
            return [by_id[str(ref["id"])]]
        ref = ref.get("name")
    if not ref:
        return []
    q = geo.norm(re.sub(r"\(.*?\)", "", str(ref)))
    if q in by_name:
        return by_name[q]
    q2 = re.sub(r"\b(bart|caltrain|station)\b", "", q).strip()
    return by_name.get(q2, []) or [r for k, v in by_name.items() if len(q) > 5 and (k.startswith(q) or q in k) for r in v][:50]


@lru_cache(maxsize=1)
def _all():
    by_name, _, _ = index()
    seen, out = set(), []
    for rs in by_name.values():
        for r in rs:
            if id(r) not in seen:
                seen.add(id(r)); out.append(r)
    return out


def records(kind=None, cat=None):
    return [r for r in _all() if (kind is None or r["kind"] == kind) and (cat is None or r["cat"] == cat)]


def anchor_of(name):
    ms = matches(name)
    return next((m for m in ms if m["kind"] == "station"), ms[0] if ms else None)


def kind_of(word):
    w = geo.norm(word).replace("cafe", "cafe")
    return KINDS.get(w) or KINDS.get(str(word).lower().strip()) or (None, None)


def _stop(r, **extra):
    return {"name": r["name"], "id": r["id"], **{k: round(v, 1) if isinstance(v, float) else v for k, v in extra.items()}}


def _pool(kind, cat, near, limit_min, n=25):
    return sorted([r for r in records(kind, cat) if good_name(r) and walk_min(near, r) <= limit_min], key=lambda r: walk_min(near, r))[:n]


# ------------------------------------------------------------------ goals
def walk(spec):
    a = anchor_of(spec.get("anchor"))
    if not a:
        return {"error": f"anchor not found: {spec.get('anchor')}"}
    kinds = [kind_of(k) for k in spec.get("kinds", [])]
    if not kinds or any(k[0] is None for k in kinds):
        return {"error": f"unknown kind in {spec.get('kinds')}; known: {sorted(KINDS)}"}
    leg, total = float(spec.get("leg_max_min", 15)), float(spec.get("total_max_min", 60))
    pools = {c: _pool(k, c, a, leg * len(kinds)) for k, c in kinds}
    plans = []
    for order in itertools.permutations([c for _, c in kinds]):
        def dfs(prev, i, path, spent):
            if i == len(order):
                return path
            for p in sorted(pools[order[i]], key=lambda p: walk_min(prev, p))[:6]:
                w = walk_min(prev, p)
                if w <= leg and spent + w <= total and p not in path:
                    r = dfs(p, i + 1, path + [p], spent + w)
                    if r:
                        return r
            return None
        sol = dfs(a, 0, [], 0.0)
        if sol:
            legs, prev = [], a
            for p in sol:
                legs.append(walk_min(prev, p)); prev = p
            plans.append({"stops": [_stop(p, kind=p["cat"], walk_min=l) for p, l in zip(sol, legs)], "total_walk_min": round(sum(legs), 1)})
    plans.sort(key=lambda p: p["total_walk_min"])
    return {"anchor": a["name"], "plans": plans[:3]} if plans else {"anchor": a["name"], "plans": [], "note": "no walk satisfies these limits"}


def nearby(spec):
    a = anchor_of(spec.get("anchor"))
    if not a:
        return {"error": f"anchor not found: {spec.get('anchor')}"}
    ex = {geo.norm(x) for x in spec.get("exclude", [])}
    lim = float(spec.get("within_min", 10))
    stops, missing = [], []
    for word in spec.get("kinds", []):
        k, c = kind_of(word)
        if k is None:
            return {"error": f"unknown kind {word!r}; known: {sorted(KINDS)}"}
        pool = [r for r in records(k, c) + (records("place", c) if k == "essential" else []) if good_name(r)
                and geo.norm(r["name"]) not in ex and walk_min(a, r) <= lim]
        if pool:
            best = sorted(pool, key=lambda r: walk_min(a, r))[:3]
            stops.append({"kind": word, "options": [_stop(r, walk_min=walk_min(a, r)) for r in best]})
        else:
            missing.append(word)
    return {"anchor": a["name"], "found": stops, "missing": missing}


def weekend(spec):
    a = anchor_of(spec.get("anchor"))
    if not a:
        return {"error": f"anchor not found: {spec.get('anchor')}"}
    fame_min, radius = float(spec.get("fame_min", 1)), float(spec.get("radius_km", 5))
    kinds = [kind_of(k)[1] for k in spec.get("kinds", [])] or EXPERIENCE
    if None in kinds:
        return {"error": f"unknown kind in {spec.get('kinds')}"}
    near = lambda r: geo.haversine(a["lon"], a["lat"], r["lon"], r["lat"])  # noqa: E731
    pools = {c: sorted([r for r in records("place", c) if good_name(r) and (r["fame"] or 0) >= fame_min and near(r) <= radius * 1000],
                       key=near)[:15] for c in kinds}
    picks, nbs = [], set()
    for c in kinds if spec.get("kinds") else []:
        pick = next((p for p in pools[c] if (nb := geo.neighborhood_of(p["lon"], p["lat"])) and nb not in nbs), None)
        if not pick:
            return {"anchor": a["name"], "plans": [], "note": f"no {c} meets fame ≥ {fame_min} within {radius} km in a new neighborhood"}
        nb = geo.neighborhood_of(pick["lon"], pick["lat"]); nbs.add(nb)
        picks.append(_stop(pick, kind=c, fame=pick["fame"], neighborhood=nb, km=near(pick) / 1000))
    if not spec.get("kinds"):
        for p in sorted([r for c in kinds for r in pools[c]], key=lambda r: -(r["fame"] or 0)):
            nb = geo.neighborhood_of(p["lon"], p["lat"])
            if nb and nb not in nbs and len(picks) < int(spec.get("count", 3)):
                nbs.add(nb); picks.append(_stop(p, kind=p["cat"], fame=p["fame"], neighborhood=nb, km=near(p) / 1000))
    return {"anchor": a["name"], "plans": [{"stops": picks}]}


def companies(spec):
    stages, system = spec.get("stages", []), (spec.get("system") or "").lower()
    lim, k = float(spec.get("within_min", 15)), int(spec.get("count", 3))
    stations = [s for s in records("station") if not system or s["cat"] == system]
    pairs = []
    for c in records("ai_company"):
        if not stages or c["stage"] in stages:
            s = min(stations, key=lambda s: walk_min(s, c))
            if walk_min(s, c) <= lim:
                pairs.append({"company": c["name"], "stage": c["stage"], "station": s["name"], "walk_min": round(walk_min(s, c), 1)})
    pairs.sort(key=lambda p: p["walk_min"])
    seen, out = set(), []
    for p in pairs:
        if p["company"] not in seen:
            seen.add(p["company"]); out.append(p)
    return {"matches": out[: max(k, 10)], "count_requested": k, "note": None if len(out) >= k else f"only {len(out)} match"}


def home_city(spec):
    _, _, cities = index()
    sd, bd = int(spec.get("stanford_days", 0)), int(spec.get("berkeley_days", 0))
    budget, ex = spec.get("max_hud_studio"), set(spec.get("exclude", []))
    rows = []
    for c in cities.values():
        if c["city"] in ex or not c["min_stanford"] or not c["min_berkeley"] or not c["hud_0br"]:
            continue
        if budget is not None and c["hud_0br"] > float(budget):
            continue
        rows.append({"city": c["city"], "weekly_minutes": round(2 * (sd * c["min_stanford"] + bd * c["min_berkeley"])),
                     "hud_studio": c["hud_0br"], "min_stanford": c["min_stanford"], "min_berkeley": c["min_berkeley"]})
    rows.sort(key=lambda r: r["weekly_minutes"])
    return {"ranked": rows[:5], "definition": "weekly_minutes = 2 × (stanford_days × min_stanford + berkeley_days × min_berkeley), city typical minutes"}


GOALS = {"walk": walk, "nearby": nearby, "weekend": weekend, "companies": companies, "home_city": home_city}


def solve(spec: dict):
    g = (spec or {}).get("goal")
    if g not in GOALS:
        return {"error": f"goal must be one of {sorted(GOALS)}"}
    return GOALS[g](spec)


TOOL_SCHEMA = {
    "name": "solve",
    "description": ("Plan with constraints over way2bay's data. Give a JSON spec; it searches every place, essential, station, AI company "
                    "and city and returns plans that satisfy the constraints, with walking minutes (straight line × 1.3 at 80 m/min). "
                    "Goals: walk (anchor, kinds, leg_max_min, total_max_min), nearby (anchor, kinds, within_min, exclude), weekend "
                    "(anchor, kinds, fame_min, radius_km; each place in a different SF neighborhood), companies (stages, system "
                    "bart|caltrain, within_min, count), home_city (stanford_days, berkeley_days, max_hud_studio, exclude). Kinds are "
                    "plain words: bookshop, café, park, museum, art gallery, library, bakery, viewpoint, historic site, public art, "
                    "theater, landmark, grocery store, pharmacy, laundromat, gym."),
    "input_schema": {"type": "object", "properties": {
        "goal": {"type": "string", "enum": ["companies", "home_city", "nearby", "walk", "weekend"]}, "anchor": {"type": "string"}, "kinds": {"type": "array", "items": {"type": "string"}},
        "leg_max_min": {"type": "number"}, "total_max_min": {"type": "number"}, "within_min": {"type": "number"},
        "exclude": {"type": "array", "items": {"type": "string"}}, "fame_min": {"type": "number"}, "radius_km": {"type": "number"},
        "count": {"type": "integer"}, "stages": {"type": "array", "items": {"type": "string", "enum": ["pre_seed", "seed", "series_a", "series_b",
                                                                                                     "series_c_plus", "growth", "public", "acquired"]}},
        "system": {"type": "string", "enum": ["bart", "caltrain"]}, "stanford_days": {"type": "integer"}, "berkeley_days": {"type": "integer"},
        "max_hud_studio": {"type": "number"}}, "required": ["goal"], "additionalProperties": False},
}
