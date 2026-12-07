"""Deterministic geo functions over way2bay's site data. Used three ways, so they stay identical:
1. lab/bench.py computes gold answers with them,
2. the MCP server (lab/mcp/server.py) serves them to agents as tools,
3. the 'tools oracle' baseline calls them directly (an upper bound that checks the plumbing).
"""
from __future__ import annotations

import json
import math
import os
from functools import lru_cache
from pathlib import Path

import shapely
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
# WAY2BAY_DATA points the tools at another copy of site/data (the standalone MCP server downloads one).
DATA = Path(os.environ["WAY2BAY_DATA"]) if os.environ.get("WAY2BAY_DATA") else ROOT / "site" / "data"
WALK = (1.3, 80.0)  # detour factor, metres per minute (same as the site)
COMPASS = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]


def _fc(name):
    return json.loads((DATA / name).read_text())


@lru_cache(maxsize=1)
def data():
    nbs = _fc("neighborhoods.geojson")["features"]
    places = [{**f["properties"], "lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1]}
              for f in _fc("places.geojson")["features"]]
    stations = [{**f["properties"], "lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1]}
                for f in _fc("stations.geojson")["features"]]
    tracts = [f["properties"] for f in _fc("tracts.geojson")["features"]]
    meta = json.loads((DATA / "meta.json").read_text())
    mob = json.loads((DATA / "mobility.json").read_text()) if (DATA / "mobility.json").exists() else {"entries": []}
    nb_geom = {f["properties"]["neighborhood"]: shape(f["geometry"]) for f in nbs}
    return {"nbs": {f["properties"]["neighborhood"]: f["properties"] for f in nbs}, "nb_geom": nb_geom,
            "places": places, "stations": stations, "tracts": tracts, "meta": meta, "mobility": mob}


def norm(s):
    return " ".join("".join(ch.lower() if ch.isalnum() else " " for ch in str(s)).split())


def haversine(lon1, lat1, lon2, lat2):
    r = math.pi / 180
    a = math.sin((lat2 - lat1) * r / 2) ** 2 + math.cos(lat1 * r) * math.cos(lat2 * r) * math.sin((lon2 - lon1) * r / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def bearing(lon1, lat1, lon2, lat2):
    r = math.pi / 180
    y = math.sin((lon2 - lon1) * r) * math.cos(lat2 * r)
    x = math.cos(lat1 * r) * math.sin(lat2 * r) - math.sin(lat1 * r) * math.cos(lat2 * r) * math.cos((lon2 - lon1) * r)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def station_label(s):
    return f"{s['name']} {'BART' if s['system'] == 'bart' else 'Caltrain'}"


# ------------------------------------------------------------------ lookups
def find_place(name: str, limit: int = 5):
    """Fuzzy name lookup over places, stations, SF neighborhoods. Exact/prefix matches first; famous first."""
    D, q = data(), norm(name)
    out = []
    for s in D["stations"]:
        for nm in (station_label(s), s["name"]):
            n = norm(nm)
            if n == q or n.startswith(q) or q in n:
                out.append((0 if n == q else 1, -999, {"name": station_label(s), "kind": "station", "lon": s["lon"], "lat": s["lat"], "id": s["id"]}))
                break
    for nb in D["nbs"]:
        n = norm(nb)
        if n == q or q in n:
            g = D["nb_geom"][nb].representative_point()
            out.append((0 if n == q else 1, -998, {"name": nb, "kind": "sf_neighborhood", "lon": g.x, "lat": g.y}))
    for p in D["places"]:
        n = norm(p.get("curated_name") or p["name"])
        if n == q or (len(q) > 3 and (n.startswith(q) or q in n)):
            out.append((0 if n == q else 1, -(p.get("fame") or 0), {"name": p.get("curated_name") or p["name"], "kind": "place",
                        "category": p.get("curated_layer") or p["cat"], "lon": p["lon"], "lat": p["lat"], "fame": p.get("fame"), "id": p["id"]}))
    out.sort(key=lambda x: (x[0], x[1]))
    res = [o[2] for o in out[:limit]]
    for r in res:
        r["sf_neighborhood"] = neighborhood_of(r["lon"], r["lat"])
    return res


def neighborhood_of(lon, lat):
    for nb, g in data()["nb_geom"].items():
        if shapely.contains_xy(g, lon, lat):
            return nb
    return None


def resolve(name):
    hits = find_place(name, 1)
    return hits[0] if hits else None


def geo_relation(a: str, b: str):
    pa, pb = resolve(a), resolve(b)
    if not pa or not pb:
        return {"error": f"not found: {a if not pa else b}"}
    d = haversine(pa["lon"], pa["lat"], pb["lon"], pb["lat"])
    br = bearing(pa["lon"], pa["lat"], pb["lon"], pb["lat"])
    return {"from": pa["name"], "to": pb["name"], "straight_line_m": round(d), "walk_min": round(d * WALK[0] / WALK[1], 1),
            "bearing_deg": round(br), "direction_of_b_from_a": COMPASS[int(((br + 22.5) % 360) // 45)]}


def nearest_station(name: str):
    p = resolve(name)
    if not p:
        return {"error": f"not found: {name}"}
    best = min(data()["stations"], key=lambda s: haversine(p["lon"], p["lat"], s["lon"], s["lat"]))
    d = haversine(p["lon"], p["lat"], best["lon"], best["lat"])
    return {"place": p["name"], "station": station_label(best), "walk_min": round(d * WALK[0] / WALK[1], 1)}


def transit_minutes(station: str, target: str):
    target = target.lower()
    if target not in ("stanford", "berkeley", "fidi", "mtv"):
        return {"error": "target must be stanford, berkeley, fidi or mtv"}
    q = norm(station)
    for s in data()["stations"]:
        if norm(station_label(s)) == q or norm(s["name"]) == q:
            return {"station": station_label(s), "target": target, "typical_min": s.get(f"min_{target}"), "fastest_min": s.get(f"best_{target}"),
                    "definition": "weekday arrival 8-10 am; typical includes waiting; BART+Caltrain+Muni+VTA timetables"}
    return {"error": f"station not found: {station}"}


AREA_FIELDS = ["rent_median_wavg", "slope_mean_pct", "incidents_per_km2", "diversity", "pct_foreign_born", "lively", "calm",
               "trees_per_km2", "pop_density", "type_name", "min_stanford", "min_berkeley"]


def area_profile(neighborhood: str):
    q = norm(neighborhood)
    for nb, p in data()["nbs"].items():
        if norm(nb) == q or q in norm(nb).split(" / "):
            return {"neighborhood": nb, **{k: p.get(k) for k in AREA_FIELDS}}
    return {"error": f"not an SF Analysis Neighborhood: {neighborhood}"}


def count_nearby(category: str, place: str, walk_min: float):
    p = resolve(place)
    if not p:
        return {"error": f"not found: {place}"}
    maxm = walk_min * WALK[1] / WALK[0]
    hits = [x for x in data()["places"] if x.get("src") == "osm" and x["cat"] == category and haversine(p["lon"], p["lat"], x["lon"], x["lat"]) <= maxm]
    return {"anchor": p["name"], "category": category, "walk_min": walk_min, "count": len(hits), "examples": [h["name"] for h in hits[:8]]}


def place_fame(name: str):
    p = resolve(name)
    if not p or p.get("kind") != "place":
        return {"error": f"not found: {name}"}
    return {"name": p["name"], "wikipedia_languages": p.get("fame") or 0}


def mobility_status(operator: str):
    q = norm(operator)
    for e in data()["mobility"].get("entries", []):
        if q in norm(e.get("operator", "")):
            return {"operator": e["operator"], "status": e.get("status"), "area": e.get("area_text"), "since": e.get("since"),
                    "as_of": data()["mobility"].get("retrieved"), "facts": [f["text"] for f in e.get("facts", [])[:4]]}
    return {"error": f"no notes for {operator}"}


TOOLS = {
    "find_place": find_place, "geo_relation": geo_relation, "nearest_station": nearest_station, "transit_minutes": transit_minutes,
    "area_profile": area_profile, "count_nearby": count_nearby, "place_fame": place_fame, "mobility_status": mobility_status,
}

TOOL_SCHEMAS = [
    {"name": "find_place", "description": "Look up a place, BART/Caltrain station or San Francisco neighborhood by name. Returns coordinates, category and the SF neighborhood it lies in (null outside SF).",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"], "additionalProperties": False}},
    {"name": "geo_relation", "description": "Straight-line distance, walking minutes (straight line x 1.3 at 80 m/min), bearing and compass direction of b as seen from a.",
     "input_schema": {"type": "object", "properties": {"a": {"type": "string"}, "b": {"type": "string"}}, "required": ["a", "b"], "additionalProperties": False}},
    {"name": "nearest_station", "description": "Nearest BART or Caltrain station to a named place, with walking minutes.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"], "additionalProperties": False}},
    {"name": "transit_minutes", "description": "Weekday-morning transit minutes from a BART/Caltrain station to stanford (Palo Alto Caltrain), berkeley (Downtown Berkeley BART), fidi (Montgomery St BART) or mtv (Mountain View Caltrain).",
     "input_schema": {"type": "object", "properties": {"station": {"type": "string"}, "target": {"type": "string", "enum": ["stanford", "berkeley", "fidi", "mtv"]}}, "required": ["station", "target"], "additionalProperties": False}},
    {"name": "area_profile", "description": "Profile of a San Francisco Analysis Neighborhood: average Census rent, mean slope, police reports per km2, diversity, liveliness, neighborhood type, transit minutes.",
     "input_schema": {"type": "object", "properties": {"neighborhood": {"type": "string"}}, "required": ["neighborhood"], "additionalProperties": False}},
    {"name": "count_nearby", "description": "Count OpenStreetMap places of a category (books, cafe, library, museum, gallery, grocery, artwork, park, ...) within N walking minutes of a named place.",
     "input_schema": {"type": "object", "properties": {"category": {"type": "string"}, "place": {"type": "string"}, "walk_min": {"type": "number"}}, "required": ["category", "place", "walk_min"], "additionalProperties": False}},
    {"name": "place_fame", "description": "How many Wikipedia language editions have an article on a place (from Wikidata).",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"], "additionalProperties": False}},
    {"name": "mobility_status", "description": "Sourced, dated notes on an autonomous-vehicle or mobility operator in the Bay Area (Waymo, Zoox, Nuro, Tesla, Cruise, ...).",
     "input_schema": {"type": "object", "properties": {"operator": {"type": "string"}}, "required": ["operator"], "additionalProperties": False}},
]
