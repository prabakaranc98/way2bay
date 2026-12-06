"""References for the v2 data questions (eval/questions_v2.yaml, D01-D05), recomputed from raw files with
code separate from the pipeline (no imports from pipeline/ except paths).

Usage: python eval/reference_v2.py [tests/ux_v2.json]   (D02 reads the essentials the browser showed in T02)
"""
from __future__ import annotations

import csv
import io
import json
import math
import re
import sys
import zipfile
from pathlib import Path

import duckdb
import osmium
import shapely
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
RAW, SITE = ROOT / "data" / "raw", ROOT / "site" / "data"
BBOX = (-122.56, 37.20, -121.75, 37.98)  # core Bay bbox, as frozen


def hav_m(lon1, lat1, lon2, lat2):
    r = math.radians
    a = math.sin(r(lat2 - lat1) / 2) ** 2 + math.cos(r(lat1)) * math.cos(r(lat2)) * math.sin(r(lon2 - lon1) / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def osm_essentials():
    """Own pass: named grocery/pharmacy/laundry/gym elements (nodes; ways by mean node location) in the bbox."""
    want = {("shop", "supermarket"): "grocery", ("shop", "greengrocer"): "grocery", ("amenity", "pharmacy"): "pharmacy",
            ("shop", "laundry"): "laundry", ("shop", "dry_cleaning"): "laundry", ("leisure", "fitness_centre"): "gym"}
    out = []
    fp = osmium.FileProcessor(str(RAW / "osm" / "norcal-latest.osm.pbf"), osmium.osm.NODE | osmium.osm.WAY).with_locations() \
        .with_filter(osmium.filter.TagFilter(*want.keys()))
    for o in fp:
        tags = {t.k: t.v for t in o.tags}
        cat = next((c for (k, v), c in want.items() if tags.get(k) == v), None)
        if not cat or "name" not in tags:
            continue
        if o.is_node():
            lon, lat = o.location.lon, o.location.lat
        else:
            pts = list({(n.lon, n.lat) for n in o.nodes if n.location.valid()})
            if not pts:
                continue
            lon, lat = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        if BBOX[0] <= lon <= BBOX[2] and BBOX[1] <= lat <= BBOX[3]:
            out.append((cat, tags["name"], lon, lat))
    return out


def main():
    ux = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else None
    res = {}
    ess = osm_essentials()

    # D01: counts inside SF (DataSF Analysis Neighborhoods, raw, unsimplified)
    nb = json.loads((RAW / "sf" / "analysis_neighborhoods.geojson").read_text())
    sf = shapely.union_all([shape(f["geometry"]) for f in nb["features"]])
    ref = {c: sum(1 for cat, _, lon, lat in ess if cat == c and shapely.contains_xy(sf, lon, lat)) for c in ("pharmacy", "laundry", "gym")}
    liv = json.loads((SITE / "living.geojson").read_text())["features"]
    site = {c: sum(1 for f in liv if f["properties"]["cat"] == c and f["properties"].get("in_sf")) for c in ("pharmacy", "laundry", "gym")}
    res["D01"] = dict(ok=ref == site, reference=ref, site=site)

    # D02: nearest to 24th St Mission BART (raw BART GTFS stops.txt) vs what the browser showed in T02
    with zipfile.ZipFile(RAW / "gtfs" / "bart.zip") as z:
        name = next(n for n in z.namelist() if n.endswith("stops.txt"))
        stops = list(csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig")))
    st = next(s for s in stops if re.search(r"24th St.*Mission", s["stop_name"]) and s.get("location_type", "0") in ("1", ""))
    slon, slat = float(st["stop_lon"]), float(st["stop_lat"])
    near = {}
    for c in ("grocery", "pharmacy", "laundry", "gym"):
        cat_pts = [(hav_m(slon, slat, lon, lat), n) for cat, n, lon, lat in ess if cat == c]
        d, n = min(cat_pts)
        near[c] = (n, round(d * 1.3 / 80))
    if ux:
        shown = ux["tasks"]["T02"].get("shown", {})
        home = ux["tasks"]["T02"].get("home")
        ok = all(c in shown and shown[c][0] == near[c][0] and abs(shown[c][1] - near[c][1]) <= 1 for c in near)
        res["D02"] = dict(ok=ok, reference=near, site=shown, station=[slon, slat], site_home=home)
    else:
        res["D02"] = dict(ok=None, reference=near, note="pass tests/ux_v2.json to compare")

    # D03: getaways sourced; distances recomputed from City Hall's Wikidata P625; top 5 by reads (amended post-hoc)
    G = json.loads((SITE / "getaways.json").read_text())
    p625 = json.loads((RAW / "wiki" / "getaway_p625.json").read_text())
    living_raw = json.loads((RAW / "osm" / "living.json").read_text())
    hall = p625[living_raw["cityhall"]["tags"]["wikidata"]]
    bad_src = [g["name"] for g in G["getaways"] if not (g["id"].startswith("Q") and (g["coord_src"] == "Wikidata P625" or g["coord_src"].startswith("OSM")))]
    bad_km = [g["name"] for g in G["getaways"] if abs(hav_m(hall[0], hall[1], g["lon"], g["lat"]) / 1000 - g["km"]) > 0.01 * g["km"] + 0.1]
    views = json.loads((RAW / "wiki" / "getaway_pageviews.json").read_text())
    ref_top = [g["name"] for g in sorted(G["getaways"], key=lambda g: (-views.get(g["wiki"], 0), g["km"], g["name"]))[:5]]
    site_top = [g["name"] for g in sorted(G["getaways"], key=lambda g: -g["views"])[:5]]
    res["D03"] = dict(ok=not bad_src and not bad_km and ref_top == site_top, bad_source=bad_src, bad_distance=bad_km, reference_top5=ref_top, site_top5=site_top)

    # D04: Waymo cities from the sourced text (own parse) and evidence tracts from the raw CPUC CSV (csv module)
    notes = json.loads((ROOT / "data" / "curated" / "mobility_notes.json").read_text())
    entries = notes["entries"] if isinstance(notes, dict) else notes
    area = next(e for e in entries if e.get("operator") == "Waymo")["area_text"]
    seg = area.split("map labels ", 1)[1].split(".")[0]
    parts = [c.strip() for c in seg.split(",")]
    parts[-1:] = [x.strip() for x in parts[-1].removeprefix("and ").split(" and ")]  # "... San Jose and Campbell" (no serial comma)
    ref_cities = parts
    with zipfile.ZipFile(RAW / "av" / "cpuc_waymo_deployment_2026q3.zip") as z:
        name = next(n for n in z.namelist() if "Incidents_Location" in n)
        rows = csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig"))
        bay = ("06001", "06013", "06041", "06055", "06075", "06081", "06085", "06095", "06097")
        n_ev = 0
        for r in rows:
            t = (r.get("Tract") or "").zfill(11)
            try:
                c = float(r.get("CollisionsAll") or "x")
            except ValueError:
                continue
            n_ev += t[:5] in bay and c >= 1
    W = json.loads((SITE / "waymo.json").read_text())
    res["D04"] = dict(ok=W["cities"] == ref_cities and len(ref_cities) == 20 and len(W["evidence"]) == n_ev,
                      reference=dict(cities=len(ref_cities), evidence=n_ev), site=dict(cities=len(W["cities"]), evidence=len(W["evidence"])))

    # D05: Parquet (DuckDB) vs JSON: row counts and 5 fixed queries
    P = lambda t: f"'{SITE / 'parquet' / (t + '.parquet')}'"
    con = duckdb.connect()
    ai = json.loads((SITE / "ai_companies.json").read_text())["companies"]
    rooms = [f["properties"] for f in json.loads((SITE / "rooms.geojson").read_text())["features"]]
    berk = sorted(r["hud_0br"] for r in rooms if r.get("city") == "Berkeley" and r.get("hud_0br") is not None)
    med = (berk[len(berk) // 2] + berk[(len(berk) - 1) // 2]) / 2 if berk else None
    qs = {
        "seed AI companies": (con.execute(f"SELECT count(*) FROM {P('ai_companies')} WHERE stage = 'seed'").fetchone()[0], sum(c["stage"] == "seed" for c in ai)),
        "pharmacies in SF": (con.execute(f"SELECT count(*) FROM {P('living')} WHERE cat = 'pharmacy' AND in_sf").fetchone()[0], site["pharmacy"]),
        "day-trip getaways": (con.execute(f"SELECT count(*) FROM {P('getaways')} WHERE trip = 'day'").fetchone()[0], sum(g["trip"] == "day" for g in G["getaways"])),
        "median HUD studio, Berkeley ZIPs": (con.execute(f"SELECT median(hud_0br) FROM {P('rooms')} WHERE city = 'Berkeley'").fetchone()[0], med),
        "Waymo cities": (con.execute(f"SELECT count(*) FROM {P('waymo_cities')}").fetchone()[0], len(W["cities"])),
    }
    counts = {t: (con.execute(f"SELECT count(*) FROM {P(t)}").fetchone()[0], n) for t, n in
              [("places", len(json.loads((SITE / "places.geojson").read_text())["features"])), ("living", len(liv)), ("getaways", len(G["getaways"])), ("ai_companies", len(ai))]}
    res["D05"] = dict(ok=all(a == b for a, b in qs.values()) and all(a == b for a, b in counts.values()), queries=qs, row_counts=counts)

    for k, v in res.items():
        print(f"{k} {'PASS' if v['ok'] else 'FAIL' if v['ok'] is False else '----'}  " + json.dumps({kk: vv for kk, vv in v.items() if kk != 'ok'})[:400])
    out = ROOT / "eval" / "results" / "v2_data.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(f"V2 data: {sum(1 for v in res.values() if v['ok'])}/{len(res)}")


if __name__ == "__main__":
    main()
