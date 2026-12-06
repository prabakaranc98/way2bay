"""References for the v3 data questions (eval/questions_v3.yaml, E01-E05), recomputed from raw files with code
separate from the pipeline. Usage: python eval/reference_v3.py [eval/results/ux_v3.json]
"""
from __future__ import annotations

import csv
import io
import json
import math
import sys
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW, SITE = ROOT / "data" / "raw", ROOT / "site" / "data"
UA = {"User-Agent": "Mozilla/5.0 (compatible; way2bay-pipeline/0.1; open-data map build)"}
J = lambda f: json.loads((SITE / f).read_text())


def hav(lon1, lat1, lon2, lat2):
    r = math.radians
    a = math.sin(r(lat2 - lat1) / 2) ** 2 + math.cos(r(lat1)) * math.cos(r(lat2)) * math.sin(r(lon2 - lon1) / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def e01():
    """Marina and Mission Bay: overlay of the raw USGS polygons (2006 map, 2000 map outside its coverage)."""
    new = gpd.read_file(f"zip://{RAW / 'hazards' / 'of06-1037_4b.shp.zip'}!sfq2py.shp").set_crs(4267).to_crs(3310)
    old = gpd.read_file(RAW / "hazards" / "of00-444_4c" / "sf-qpys.shp").set_crs(4267).to_crs(3310)
    nb = gpd.read_file(RAW / "sf" / "analysis_neighborhoods.geojson").to_crs(3310)
    nb = nb[nb["nhood"].isin(["Marina", "Mission Bay"])][["nhood", "geometry"]]
    out = {}
    for _, row in nb.iterrows():
        area = gpd.GeoDataFrame(geometry=[row.geometry], crs=3310)
        a_new = gpd.overlay(new[["PTYPE", "LIQ", "geometry"]].assign(geometry=new.geometry.make_valid()), area, how="intersection", keep_geom_type=True)
        covered_new = a_new.union_all() if len(a_new) else None
        rest = area if covered_new is None else gpd.GeoDataFrame(geometry=[row.geometry.difference(covered_new)], crs=3310)
        a_old = gpd.overlay(old[["PTYPE", "LIQ", "geometry"]].assign(geometry=old.geometry.make_valid()), rest, how="intersection", keep_geom_type=True)
        allp = pd.concat([a_new, a_old], ignore_index=True)
        land = allp[(allp["PTYPE"].astype(str) != "H2O") & (allp["LIQ"].astype(str) != "W")]
        la = land.area.sum()
        out[row["nhood"]] = {"pct_liq_high": land[land["LIQ"].astype(str).isin(["VH", "H"])].area.sum() / la,
                             "pct_fill": land[land["PTYPE"].astype(str).isin(["af", "afem", "afbm"])].area.sum() / la}
    site = {f["properties"]["neighborhood"]: f["properties"] for f in J("neighborhoods.geojson")["features"]}
    ok = all(abs(out[n][k] - site[n][k]) <= 0.01 for n in out for k in ("pct_liq_high", "pct_fill"))
    return dict(ok=ok, reference={n: {k: round(v, 3) for k, v in d.items()} for n, d in out.items()},
                site={n: {k: site[n][k] for k in ("pct_liq_high", "pct_fill")} for n in out})


def e02():
    base = "https://gis.conservation.ca.gov/server/rest/services"
    core = "-122.56,37.2,-121.75,37.98"
    def count(path, bbox, where="1=1"):
        r = requests.get(f"{base}/{path}/query", headers=UA, timeout=60, params={"where": where, "geometry": bbox, "geometryType": "esriGeometryEnvelope",
                         "inSR": 4326, "spatialRel": "esriSpatialRelIntersects", "returnCountOnly": "true", "f": "json"})
        r.raise_for_status(); return r.json()["count"]
    ref = {"faults": count("CGS_Earthquake_Hazard_Zones/SHP_Fault_Traces/MapServer/0", core),
           "tsunami": count("CGS/IW_Tsunami_Hazard_Area/MapServer/0", core, "Evacuate LIKE 'Yes%'"),
           "quakes": count("CGS/CA_HistEQs_M5_5Plus/MapServer/0", "-123.6,36.6,-120.9,38.9")}
    site = {"faults": len(J("faults.geojson")["features"]), "tsunami": len(J("tsunami.geojson")["features"]), "quakes": len(J("quakes.json")["quakes"])}
    return dict(ok=ref == site, reference=ref, site=site)


def e03():
    """Own GTFS pass: departures (not the trip's last stop) between 08:00 and 10:00, and the latest departure."""
    day, dow = "20261209", "wednesday"
    want = {"bart": ["Glen Park", "24th St Mission", "Millbrae"], "caltrain": ["Palo Alto", "Millbrae"]}
    site = {(f["properties"]["system"], f["properties"]["name"]): f["properties"] for f in J("stations.geojson")["features"]}
    res, ok = {}, True
    for feed, names in want.items():
        z = zipfile.ZipFile(RAW / "gtfs" / f"{feed}.zip")
        rd = lambda n: list(csv.DictReader(io.TextIOWrapper(z.open(n), encoding="utf-8-sig")))
        svc = {c["service_id"] for c in rd("calendar.txt") if c[dow] == "1" and c["start_date"] <= day <= c["end_date"]} if "calendar.txt" in z.namelist() else set()
        if "calendar_dates.txt" in z.namelist():
            for c in rd("calendar_dates.txt"):
                if c["date"] == day:
                    (svc.add if c["exception_type"] == "1" else svc.discard)(c["service_id"])
        trips = {t["trip_id"] for t in rd("trips.txt") if t["service_id"] in svc}
        stops = rd("stops.txt")
        parent = {s["stop_id"]: (s.get("parent_station") or s["stop_id"]) for s in stops}
        sname = {s["stop_id"]: s["stop_name"] for s in stops}
        last_seq = {}
        rows = [r for r in rd("stop_times.txt") if r["trip_id"] in trips]
        for r in rows:
            last_seq[r["trip_id"]] = max(last_seq.get(r["trip_id"], 0), int(r["stop_sequence"]))
        sec = lambda t: (lambda h, m, s: h * 3600 + m * 60 + s)(*map(int, t.split(":")))
        for nm in names:
            pid = {parent[s["stop_id"]] for s in stops if nm.lower().replace("st ", "street / ").replace("24th street / mission", "24th street / mission") in sname[s["stop_id"]].lower()
                   or sname[s["stop_id"]].lower().startswith(nm.lower())}
            deps = [sec(r["departure_time"] or r["arrival_time"]) for r in rows if parent.get(r["stop_id"]) in pid and int(r["stop_sequence"]) < last_seq[r["trip_id"]]]
            if not deps:
                ok = False; res[f"{feed}:{nm}"] = "not found"; continue
            tph = round(sum(1 for d in deps if 8 * 3600 <= d < 10 * 3600) / 2, 1)
            last = max(deps); last_s = f"{(last // 3600) % 24:02d}:{(last % 3600) // 60:02d}"
            key = next((k for k in site if k[0] == feed and k[1].lower().replace(" / ", " ").startswith(nm.lower().replace("st ", "street ").split()[0])
                        and nm.split()[-1].lower() in k[1].lower()), None)
            sp = site.get(key, {})
            same = sp.get("tph_am") == tph and sp.get("last_dep") == last_s
            ok &= same
            res[f"{feed}:{nm}"] = {"reference": [tph, last_s], "site": [sp.get("tph_am"), sp.get("last_dep")], "site_station": key}
    return dict(ok=ok, stations=res)


def e04():
    def acs(t):
        df = pd.read_csv(RAW / "census" / f"acs5y2024_{t}_bay_tracts.psv", sep="|", dtype=str)
        df.index = df["GEO_ID"].str[-11:]; return df
    b35, b34 = acs("b25035"), acs("b25034")
    tr = {f["properties"]["id"]: f["properties"] for f in J("tracts.geojson")["features"]}
    ids = ["06075012601", "06075020700", "06001422800", "06085511302", "06081608001"]
    ids = [i for i in ids if i in tr and i in b35.index][:5] or list(b35.index[:5])
    res, ok = {}, True
    for i in ids:
        yb = int(b35.loc[i, "B25035_E001"]); tot = int(b34.loc[i, "B25034_E001"]); pre = int(b34.loc[i, "B25034_E011"])
        ref = [yb if yb > 0 else None, round(pre / tot, 3) if tot > 0 else None]
        site = [tr[i].get("year_built_median"), tr[i].get("pct_pre1940")]
        ok &= ref[0] == site[0] and (ref[1] is None and site[1] is None or abs(ref[1] - site[1]) < 0.001)
        res[i] = {"reference": ref, "site": site}
    return dict(ok=ok, tracts=res)


def e05(ux):
    """15-minute score from the raw OSM extracts (own category rules), and the 4 cities' values."""
    pts = {c: [] for c in ("grocery", "pharmacy", "laundry", "gym", "restaurant", "cafe", "library", "park")}
    for e in json.loads((RAW / "osm" / "living.json").read_text())["elements"]:
        if e["category"] in pts:
            pts[e["category"]].append((e.get("lon", e.get("center", {}).get("lon")), e.get("lat", e.get("center", {}).get("lat"))))
    for th, key, val, cat in [("food", "amenity", "cafe", "cafe"), ("culture", "amenity", "library", "library"), ("outdoors", "leisure", "park", "park")]:
        for e in json.loads((RAW / "osm" / f"{th}.json").read_text())["elements"]:
            if e["tags"].get(key) == val and e["tags"].get("name"):
                pts[cat].append((e.get("lon", e.get("center", {}).get("lon")), e.get("lat", e.get("center", {}).get("lat"))))
    tr = [f["properties"] for f in J("tracts.geojson")["features"]]
    sample = [t for t in tr if t.get("pop", 0) >= 500][::170][:10]
    res, ok = {}, True
    for t in sample:
        score = sum(1 for c, ps in pts.items() if any(hav(t["lon"], t["lat"], x, y) <= 15 * 80 / 1.3 for x, y in ps))
        res[t["id"]] = [score, t.get("walk15")]; ok &= score == t.get("walk15")
    # cities (H03): renter-weighted rent from raw ACS renters, population-weighted minutes / score / shares
    ren = pd.read_csv(RAW / "census" / "acs5y2024_b25003_bay_tracts.psv", sep="|", dtype=str)
    ren = dict(zip(ren["GEO_ID"].str[-11:], pd.to_numeric(ren["B25003_E003"], errors="coerce")))
    city_ref = {}
    for name in ("San Francisco", "Oakland", "Berkeley", "Palo Alto"):
        g = [t for t in tr if t.get("city") == name]
        def pw(k):
            h = [(t[k], t["pop"]) for t in g if t.get(k) is not None and t.get("pop")]
            return sum(v * w for v, w in h) / sum(w for _, w in h)
        rr = [(t["rent_median"], ren.get(t["id"])) for t in g if t.get("rent_median") is not None and ren.get(t["id"]) and ren.get(t["id"]) > 0]
        city_ref[name] = {"rent_median": sum(v * w for v, w in rr) / sum(w for _, w in rr), "min_stanford": pw("min_stanford"), "walk15": pw("walk15"),
                          "pct_liq_high": pw("pct_liq_high"), "pct_pre1940": pw("pct_pre1940")}
    city_site = J("cities.json")["cities"]
    tol = {"rent_median": 1, "min_stanford": 0.1, "walk15": 0.1, "pct_liq_high": 0.001, "pct_pre1940": 0.001}
    cok = all(abs(city_ref[n][k] - city_site[n][k]) <= tol[k] for n in city_ref for k in tol)
    shown_ok = None
    if ux and ux["tasks"].get("H03", {}).get("values"):
        v = ux["tasks"]["H03"]["values"]
        shown_ok = all(abs(v[k][i] - city_ref[n][k]) <= tol[k] for i, n in enumerate(city_ref) for k in tol if k in v)
    return dict(ok=ok and cok and shown_ok is not False, walk15_sample=res,
                cities_reference={n: {k: round(x, 3) for k, x in d.items()} for n, d in city_ref.items()},
                cities_site={n: {k: city_site[n][k] for k in tol} for n in city_ref}, shown_in_browser_match=shown_ok)


def main():
    ux = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else None
    res = {"E01": e01(), "E02": e02(), "E03": e03(), "E04": e04(), "E05": e05(ux)}
    for k, v in res.items():
        print(f"{k} {'PASS' if v['ok'] else 'FAIL'}  " + json.dumps({kk: vv for kk, vv in v.items() if kk != 'ok'}, default=str)[:420])
    (ROOT / "eval" / "results" / "v3_data.json").write_text(json.dumps(res, indent=1, default=str))
    print(f"V3 data: {sum(1 for v in res.values() if v['ok'])}/{len(res)}")


if __name__ == "__main__":
    main()
