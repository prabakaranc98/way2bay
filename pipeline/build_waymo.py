"""Waymo layers (definitions frozen in eval/questions_v2.yaml). No operator publishes a service-area
boundary as data, so this draws only what sources support:

1. Cities Waymo's own service-area map labels (sourced text in data/curated/mobility_notes.json),
   drawn as Census place polygons. A city on the list is not served street by street.
2. Evidence of operation: Bay tracts with at least one Waymo collision in CPUC Q3 2026 deployment
   data. Trip locations are redacted; a collision shows a Waymo drove there, nothing more.
3. Pickup points Waymo names (SFO, SJC, Berryessa BART), located from OSM elements by name.

Writes site/data/waymo.json.
"""
from __future__ import annotations

import io
import json
import re
import zipfile

import geopandas as gpd
import osmium
import pandas as pd
import shapely

from common import RAW, ROOT, SITE_DATA
from extract_osm import PBF, locate

BAY = ("06001", "06013", "06041", "06055", "06075", "06081", "06085", "06095", "06097")
ZIP = RAW / "av" / "cpuc_waymo_deployment_2026q3.zip"
LOC = "Waymo Deployment 2026Q3/Driverless Deployment/PSG0038152_2026_11_AV_Incidents_Location_Part0-Deployment-Public.csv"


def waymo_entry():
    notes = json.loads((ROOT / "data" / "curated" / "mobility_notes.json").read_text())
    entries = notes["entries"] if isinstance(notes, dict) else notes
    return next(e for e in entries if e.get("operator") == "Waymo")


def cities_from_text(area_text):
    m = re.search(r"map labels (.+?)\. ", area_text)
    names = re.split(r", | and ", m.group(1).replace(", and ", ", "))
    return [n.strip() for n in names if n.strip()]


def airport_points():
    """SFO and SJC terminals, rental car centres and the Grand Hyatt at SFO, found by name near each airport in OSM."""
    want = {
        "SFO": [("International Terminal", "SFO International Terminal (Waymo pickup and dropoff)"),
                ("Rental Car Center", "SFO Rental Car Center (Waymo pickup and dropoff)"),
                ("Grand Hyatt", "Grand Hyatt at SFO (Waymo pickup and dropoff)")],
        "SJC": [("Terminal A", "SJC Terminal A, Stop 9 (Waymo pickup)"), ("Terminal B", "SJC Terminal B, Stop 7 (Waymo pickup)")],
    }
    airports, cands = {}, []
    flt = osmium.filter.TagFilter(("aeroway", "aerodrome"), ("aeroway", "terminal"), ("tourism", "hotel"), ("amenity", "car_rental"),
                                  ("building", "parking"), ("amenity", "parking"))
    for o in osmium.FileProcessor(str(PBF), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(flt):
        t = dict(o.tags)
        loc = locate(o)
        if not loc:
            continue
        if t.get("aeroway") == "aerodrome" and t.get("iata") in want:
            airports[t["iata"]] = loc[:2]
        elif t.get("name"):
            cands.append((t["name"], loc[0], loc[1], f"osm:{loc[2]}/{o.id}", t.get("aeroway") == "terminal"))
    out = []
    for iata, items in want.items():
        ax, ay = airports[iata]
        for needle, label in items:
            near = [c for c in cands if needle.lower() in c[0].lower() and abs(c[1] - ax) < 0.03 and abs(c[2] - ay) < 0.03]
            if near:
                c = min(near, key=lambda c: (not c[4], (c[1] - ax) ** 2 + (c[2] - ay) ** 2))  # a terminal element beats a garage
                out.append({"name": label, "lon": round(c[1], 6), "lat": round(c[2], 6), "src": c[3], "osm_name": c[0]})
            else:
                print(f"  ! not found in OSM near {iata}: {needle}")
    return out


def main():
    w = waymo_entry()
    cities = cities_from_text(w["area_text"])
    plc = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2024_06_place_500k.zip'}").to_crs(4326)
    sel = plc[plc["NAME"].isin(cities)].dissolve(by="NAME", as_index=False)[["NAME", "geometry"]]
    missing = sorted(set(cities) - set(sel["NAME"]))
    sel["geometry"] = sel.geometry.simplify(0.0003, preserve_topology=True)
    geo = json.loads(sel.rename(columns={"NAME": "name"}).to_json(drop_id=True))
    for f in geo["features"]:
        f["geometry"] = json.loads(json.dumps(f["geometry"]), parse_float=lambda x: round(float(x), 5))

    with zipfile.ZipFile(ZIP) as z:
        loc = pd.read_csv(io.BytesIO(z.read(LOC)), dtype=str)
    loc["GEOID"] = loc["Tract"].str.zfill(11)
    loc["n"] = pd.to_numeric(loc["CollisionsAll"], errors="coerce")
    ev = loc[loc["GEOID"].str[:5].isin(BAY) & (loc["n"] >= 1)]
    evidence = {g: int(n) for g, n in zip(ev["GEOID"], ev["n"])}

    st = {f["properties"]["name"]: f for f in json.loads((SITE_DATA / "stations.geojson").read_text())["features"]}
    b = st["Berryessa / North San Jose"]
    hubs = airport_points() + [{"name": "Berryessa BART station (Waymo transit connection)", "lon": b["geometry"]["coordinates"][0],
                                "lat": b["geometry"]["coordinates"][1], "src": f"BART GTFS {b['properties']['id']}"}]
    doc = {"as_of": "2026-12-03", "mobility_entry": w["id"], "cities": cities, "cities_missing_in_census": missing,
           "city_geo": geo, "evidence": evidence, "evidence_note": "Bay census tracts with at least one Waymo collision reported to the CPUC "
           "for Jul-Sep 2026 (deployment data, Incidents_Location). Trip locations are redacted, so this proves where Waymo drove, "
           "not where it picks up.", "hubs": hubs,
           "sources": {"cities": "https://support.google.com/waymo/answer/9059119?hl=en",
                       "evidence": "https://www.cpuc.ca.gov/regulatory-services/licensing/transportation-licensing-and-analysis-branch/autonomous-vehicle-programs/quarterly-reporting"}}
    (SITE_DATA / "waymo.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"  waymo: {len(cities)} cities ({len(sel)} matched, missing {missing}); evidence tracts {len(evidence)}; hubs {len(hubs)}")


if __name__ == "__main__":
    main()
