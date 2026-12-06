"""v2 extraction from the Geofabrik NorCal extract (ODbL): everyday essentials and getaway candidates.

Pass 1 (core Bay bbox, named elements only): the "living alone" essentials frozen in
eval/questions_v2.yaml, plus San Francisco City Hall (the reference point for getaway distances).
Pass 2 (whole extract): elements with a wikidata tag that are parks, protected areas, nature
reserves, beaches, peaks, lakes or towns. Relations carry no location here; their coordinates
come from Wikidata P625 later (build_getaways.py). Nothing is typed in by hand.

Writes data/raw/osm/living.json and data/raw/osm/getaway_candidates.json (Overpass-like shape).
"""
from __future__ import annotations

import json

import osmium

from common import CORE_BBOX, RAW, record
from extract_osm import PBF, element, locate

W, S, E, N = CORE_BBOX

# essentials: (key, value) -> category (definitions frozen in eval/questions_v2.yaml)
LIVING = {
    ("shop", "supermarket"): "grocery", ("shop", "greengrocer"): "grocery",
    ("amenity", "pharmacy"): "pharmacy",
    ("shop", "laundry"): "laundry", ("shop", "dry_cleaning"): "laundry",
    ("leisure", "fitness_centre"): "gym",
    ("shop", "hardware"): "hardware", ("shop", "doityourself"): "hardware",
    ("amenity", "post_office"): "post",
    ("amenity", "restaurant"): "restaurant",
    ("shop", "mall"): "shopping", ("shop", "department_store"): "shopping",
    ("shop", "electronics"): "shopping", ("shop", "outdoor"): "shopping",
}


def living_category(tags) -> str | None:
    for (k, v), cat in LIVING.items():
        if tags.get(k) == v:
            return cat
    return None


def getaway_kind(tags) -> str | None:
    """Frozen kinds: national/state parks, protected areas, nature reserves, beaches, peaks, lakes, towns."""
    name = tags.get("name", "")
    if tags.get("boundary") == "national_park":
        return "National or state park"
    if tags.get("boundary") == "protected_area" or tags.get("leisure") == "nature_reserve":
        if "State Park" in name or "National" in name or "State Beach" in name:
            return "National or state park"
        return "Protected area" if tags.get("boundary") == "protected_area" else "Nature reserve"
    if tags.get("leisure") == "park" and ("State Park" in name or "National" in name):
        return "National or state park"
    if tags.get("natural") == "beach":
        return "Beach"
    if tags.get("natural") == "peak":
        return "Peak"
    if tags.get("natural") == "water" and (tags.get("water") in ("lake", "reservoir") or name.startswith("Lake ") or name.endswith(" Lake")):
        return "Lake"
    if tags.get("place") in ("town", "village"):
        return "Town"
    return None


def main():
    living, cityhall = [], None
    flt = osmium.filter.TagFilter(*LIVING.keys(), ("amenity", "townhall"))
    for o in osmium.FileProcessor(str(PBF), osmium.osm.NODE | osmium.osm.WAY | osmium.osm.RELATION).with_locations().with_filter(flt):
        tags = dict(o.tags)
        if tags.get("amenity") == "townhall":
            # SF City Hall is mapped as a relation (no location here): its coordinates come from Wikidata P625
            if tags.get("name") == "San Francisco City Hall" and cityhall is None:
                cityhall = {"type": o.type_str(), "id": o.id, "tags": tags}
            continue
        if o.is_relation():
            continue
        cat = living_category(tags)
        if not cat or not tags.get("name"):
            continue
        loc = locate(o)
        if loc is None or not (W <= loc[0] <= E and S <= loc[1] <= N):
            continue
        el = element(o, loc[0], loc[1], loc[2], tags)
        el["category"] = cat
        living.append(el)
    assert cityhall, "San Francisco City Hall not found in the extract"

    cands = []
    flt2 = osmium.filter.KeyFilter("wikidata")
    for o in osmium.FileProcessor(str(PBF), osmium.osm.NODE | osmium.osm.WAY | osmium.osm.RELATION).with_locations().with_filter(flt2):
        tags = dict(o.tags)
        kind = getaway_kind(tags)
        if not kind or not tags.get("name") or not tags.get("wikidata", "").startswith("Q"):
            continue
        if o.is_relation():
            el = {"type": "relation", "id": o.id, "tags": tags}
        else:
            loc = locate(o)
            el = element(o, loc[0], loc[1], loc[2], tags) if loc else {"type": "way", "id": o.id, "tags": tags}
        el["kind"] = kind
        cands.append(el)

    url = "https://download.geofabrik.de/north-america/us/california/norcal-latest.osm.pbf"
    dest = RAW / "osm" / "living.json"
    dest.write_text(json.dumps({"source": "geofabrik norcal extract", "cityhall": cityhall, "elements": living}))
    record("osm_living", url, dest, note=f"extract_v2.py pass 1: {len(living)} named essentials in bbox {CORE_BBOX} + SF City Hall")
    dest = RAW / "osm" / "getaway_candidates.json"
    dest.write_text(json.dumps({"source": "geofabrik norcal extract", "elements": cands}))
    record("osm_getaway_candidates", url, dest, note=f"extract_v2.py pass 2: {len(cands)} wikidata-tagged parks, beaches, peaks, lakes, towns")
    from collections import Counter
    print(f"  living: {len(living)} {dict(Counter(e['category'] for e in living))}")
    print(f"  city hall: {cityhall['type']}/{cityhall['id']} wikidata {cityhall['tags'].get('wikidata')}")
    print(f"  getaway candidates: {len(cands)} {dict(Counter(e['kind'] for e in cands))}")


if __name__ == "__main__":
    main()
