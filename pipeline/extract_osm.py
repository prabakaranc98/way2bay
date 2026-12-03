"""Extract points of interest from the Geofabrik Northern California extract (ODbL).

Replaces the Overpass queries in fetch_osm.py (public Overpass mirrors timed out on
2026-12-03). Writes data/raw/osm/{culture,outdoors,builders,food}.json in the same
Overpass-like shape ({"elements": [...]}) so build_site_data.py doesn't care which path ran.

Nodes keep their location; ways get the mean of their node locations (a POI marker, not an
exact centroid). Relations (some large parks and campuses) are skipped; the base map still
draws them, and curated places cover the campuses.
"""
from __future__ import annotations

import json
from collections import defaultdict

import osmium

from common import CORE_BBOX, RAW, record

PBF = RAW / "osm" / "norcal-latest.osm.pbf"
W, S, E, N = CORE_BBOX

AMENITY_FOOD = ["restaurant", "cafe", "bar", "pub", "nightclub", "fast_food", "ice_cream"]
THEMES = {
    "culture": [("shop", "books"), ("amenity", "library"), ("tourism", "museum"), ("tourism", "gallery"),
                ("amenity", "arts_centre"), ("amenity", "theatre"), ("amenity", "cinema"), ("amenity", "music_venue")],
    "outdoors": [("tourism", "viewpoint"), ("natural", "peak"), ("highway", "trailhead"), ("leisure", "park"),
                 ("leisure", "nature_reserve")],
    "builders": [("leisure", "hackerspace"), ("amenity", "coworking_space"), ("amenity", "research_institute"),
                 ("amenity", "university"), ("amenity", "community_centre"), ("amenity", "marketplace"),
                 ("office", "coworking"), ("office", "research"), ("sport", "climbing"), ("shop", "bicycle"),
                 ("shop", "music"), ("shop", "art"), ("shop", "craft")],
    "food": [("amenity", v) for v in AMENITY_FOOD],
    # v1
    "everyday": [("shop", "supermarket"), ("shop", "greengrocer"), ("shop", "bakery"), ("shop", "deli"),
                 ("shop", "farm"), ("shop", "health_food")],
    "kindness": [("amenity", "public_bookcase"), ("amenity", "social_facility"), ("leisure", "garden"),
                 ("amenity", "drinking_water")],
    "curiosity": [("tourism", "artwork"), ("tourism", "attraction"), ("amenity", "planetarium"),
                  ("man_made", "observatory")],
    "mobility": [("amenity", "ferry_terminal"), ("amenity", "bicycle_parking")],
}
# second pass: any value for these keys (historic sites, offices, anything linked to Wikidata)
KEY_THEMES = {"historic": "curiosity", "office": "offices", "wikidata": "wikidata"}
PAIRS = {p: theme for theme, ps in THEMES.items() for p in ps}
NAME_REQUIRED = {("natural", "peak"), ("leisure", "park"), ("leisure", "nature_reserve")}


def theme_of(tags) -> str | None:
    for (k, v), theme in PAIRS.items():
        if tags.get(k) == v:
            if (k, v) in NAME_REQUIRED and "name" not in tags:
                continue
            if (k, v) == ("amenity", "social_facility") and tags.get("social_facility") not in ("food_bank", "soup_kitchen"):
                continue
            if (k, v) == ("leisure", "garden") and not (tags.get("garden:type") == "community" or "community" in tags.get("name", "").lower()):
                continue
            if (k, v) == ("amenity", "bicycle_parking"):
                continue  # too many; Bay Wheels GBFS covers bike share
            if (k, v) == ("amenity", "drinking_water"):
                continue  # kept out of v1 (tens of thousands, low value)
            return theme
    return None


def element(o, lon, lat, typ, tags):
    el = {"type": typ, "id": o.id, "tags": tags}
    if typ == "node":
        el["lat"], el["lon"] = round(lat, 7), round(lon, 7)
    else:
        el["center"] = {"lat": round(lat, 7), "lon": round(lon, 7)}
    return el


def locate(o):
    if o.is_node():
        if not o.location.valid():
            return None
        return o.location.lon, o.location.lat, "node"
    pts = {(nd.lon, nd.lat) for nd in o.nodes if nd.location.valid()}
    if not pts:
        return None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts), "way"


def main():
    out = defaultdict(list)
    # pass 1: exact key=value pairs
    flt = osmium.filter.TagFilter(*PAIRS.keys())
    for o in osmium.FileProcessor(str(PBF), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(flt):
        tags = dict(o.tags)
        th = theme_of(tags)
        if th is None:
            continue
        loc = locate(o)
        if loc is None or not (W <= loc[0] <= E and S <= loc[1] <= N):
            continue
        out[th].append(element(o, loc[0], loc[1], loc[2], tags))
    # pass 2: any value of historic / office / wikidata
    flt2 = osmium.filter.KeyFilter(*KEY_THEMES.keys())
    for o in osmium.FileProcessor(str(PBF), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(flt2):
        tags = dict(o.tags)
        loc = None
        for k, th in KEY_THEMES.items():
            if k not in tags:
                continue
            if k == "historic" and (not tags.get("name") or tags["historic"] in ("boundary_stone", "milestone")):
                continue
            if k == "office" and not tags.get("name"):
                continue
            loc = loc or locate(o)
            if loc is None or not (W <= loc[0] <= E and S <= loc[1] <= N):
                break
            out[th].append(element(o, loc[0], loc[1], loc[2], tags))
    for th in list(THEMES) + ["offices", "wikidata"]:
        dest = RAW / "osm" / f"{th}.json"
        dest.write_text(json.dumps({"source": "geofabrik norcal extract", "elements": out[th]}))
        record(f"osm_{th}", "https://download.geofabrik.de/north-america/us/california/norcal-latest.osm.pbf", dest,
               note=f"extracted by pipeline/extract_osm.py, bbox {CORE_BBOX}, {len(out[th])} elements")
        print(f"  {th}: {len(out[th])} elements")


if __name__ == "__main__":
    main()
