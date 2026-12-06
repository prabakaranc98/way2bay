"""Everyday essentials for someone living alone (definitions frozen in eval/questions_v2.yaml).

Reads data/raw/osm/living.json (extract_v2.py) and writes site/data/living.geojson, which the site
loads only when a home base is set or the Everyday lens asks for it. Cafés and bookshops stay in
places.geojson; this file adds groceries (supermarket, greengrocer), pharmacies, laundries, gyms,
hardware stores, post offices, restaurants and shopping (malls, department stores, electronics,
outdoor gear).
"""
from __future__ import annotations

import json

import geopandas as gpd
import shapely

from common import INTERIM, RAW, SITE_DATA


def main():
    els = json.loads((RAW / "osm" / "living.json").read_text())["elements"]
    sf = shapely.union_all(gpd.read_file(INTERIM / "sf_neighborhoods.gpkg").to_crs(4326).geometry.values)  # unsimplified
    feats = []
    for e in els:
        t = e["tags"]
        lat = e.get("lat", e.get("center", {}).get("lat")); lon = e.get("lon", e.get("center", {}).get("lon"))
        cat = e["category"]
        sub = (t.get("cuisine", "").split(";")[0].replace("_", " ") if cat == "restaurant"
               else t.get("shop") if cat in ("shopping", "laundry", "hardware") else None)
        addr = " ".join(x for x in (t.get("addr:housenumber"), t.get("addr:street")) if x) or None
        p = {"id": f"osm:{e['type']}/{e['id']}", "name": t["name"], "cat": cat, "sub": sub or None, "addr": addr,
             "hours": t.get("opening_hours"), "in_sf": bool(shapely.contains_xy(sf, lon, lat))}
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
                      "properties": {k: v for k, v in p.items() if v is not None}})
    (SITE_DATA / "living.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
    from collections import Counter
    print(f"  living: {len(feats)} essentials; in SF: {dict(Counter(f['properties']['cat'] for f in feats if f['properties']['in_sf']))}")


if __name__ == "__main__":
    main()
