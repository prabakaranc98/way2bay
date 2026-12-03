"""Score v1 answers (eval/results/answers_v1.json) against references recomputed from raw sources.

Independence: references read data/raw (HUD xlsx, LODES csv, ZCTA/place zips, OSM extract JSON,
Wikidata cache, DataSF neighborhoods) and the curated CSVs; nothing imports the pipeline.
V05 refits k-means itself on the shipped tract features. V14 is checked by tests/smoke_browser.py.
"""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
import yaml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
A = json.loads((ROOT / "eval" / "results" / "answers_v1.json").read_text())
Q = {q["id"]: q for q in yaml.safe_load((ROOT / "eval" / "questions_v1.yaml").read_text())}
R = {}
BAY = ["001", "013", "041", "055", "075", "081", "085", "095", "097"]
TARGETS = ["San Francisco", "Berkeley", "Oakland", "Daly City", "San Mateo", "Redwood City", "Palo Alto", "Mountain View", "Los Altos", "Los Gatos"]


def check(qid, ok, detail):
    R[qid] = {"pass": bool(ok), "detail": detail}


def hav(lon1, lat1, lon2, lat2):
    r = math.pi / 180
    a = math.sin((lat2 - lat1) * r / 2) ** 2 + math.cos(lat1 * r) * math.cos(lat2 * r) * math.sin((lon2 - lon1) * r / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def osm(theme):
    return json.loads((RAW / "osm" / f"{theme}.json").read_text())["elements"]


def ll(e):
    return e.get("lon", e.get("center", {}).get("lon")), e.get("lat", e.get("center", {}).get("lat"))


def station(feed, parent):
    import zipfile, io
    s = pd.read_csv(io.BytesIO(zipfile.ZipFile(RAW / "gtfs" / f"{feed}.zip").read("stops.txt")), dtype=str).set_index("stop_id")
    return float(s.loc[parent, "stop_lon"]), float(s.loc[parent, "stop_lat"])


def hud_city_table():
    h = pd.read_excel(RAW / "hud" / "FY27_safmrs.xlsx")
    h.columns = [c.replace("\n", " ").strip() for c in h.columns]
    h["zip"] = h["ZIP Code"].astype(str).str.zfill(5)
    h = h.drop_duplicates("zip").set_index("zip")
    z = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2020_us_zcta520_500k.zip'}", bbox=(-123.6, 36.85, -121.2, 38.9)).to_crs(26910)
    rp = z.representative_point().to_crs(4326)
    plc = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2024_06_place_500k.zip'}").to_crs(4326)
    out = {}
    for c in TARGETS:
        poly = shapely.union_all(plc[plc.NAME == c].geometry.values)
        zips = z.loc[shapely.contains_xy(poly, rp.x.values, rp.y.values), "ZCTA5CE20"]
        sub = h.loc[h.index.intersection(zips)]
        out[c] = {"0": float(sub["SAFMR 0BR"].median()) if len(sub) else None, "1": float(sub["SAFMR 1BR"].median()) if len(sub) else None}
    return out


def v01_v02():
    ref = hud_city_table()
    rows = {r["city"]: r for r in A["questions"]["V01"]["answer"]["value"]}
    ok = all(rows.get(c) and abs(rows[c]["hud_0br"] - ref[c]["0"]) <= 1 for c in ["Berkeley", "San Mateo"])
    check("V01", ok, f"Berkeley site {rows.get('Berkeley', {}).get('hud_0br')} ref {ref['Berkeley']['0']}; San Mateo site {rows.get('San Mateo', {}).get('hud_0br')} ref {ref['San Mateo']['0']}")
    rows = {r["city"]: r for r in A["questions"]["V02"]["answer"]["value"]}
    missing = [c for c in TARGETS if c not in rows or rows[c]["hud_0br"] is None or rows[c]["hud_1br"] is None or rows[c]["acs_1br"] is None]
    bad = [c for c in TARGETS if c in rows and rows[c]["hud_0br"] is not None and (abs(rows[c]["hud_0br"] - ref[c]["0"]) > 1 or abs(rows[c]["hud_1br"] - ref[c]["1"]) > 1)]
    check("V02", not missing and not bad, f"{len(rows)} cities; missing values {missing}; HUD mismatches {bad}")


def v03_v04():
    w = pd.read_csv(RAW / "lodes" / "ca_wac_S000_JT00_2023.csv.gz", dtype={"w_geocode": str}, usecols=["w_geocode", "CNS09", "CNS12"])
    w["tract"] = w.w_geocode.str[:11]
    w = w[w.tract.str[2:5].isin(BAY)]
    t = (w.CNS09 + w.CNS12).groupby(w.tract).sum().sort_values(ascending=False)
    ref5, site5 = set(t.index[:5]), set(A["questions"]["V03"]["answer"]["ids"][:5])
    check("V03", ref5 == site5, f"reference top 5 {sorted(ref5)}; site {sorted(site5)}")
    tot = {"San Francisco": int(t[t.index.str[2:5] == "075"].sum()), "Santa Clara County": int(t[t.index.str[2:5] == "085"].sum())}
    site = {r["place"]: r["tech_jobs"] for r in A["questions"]["V04"]["answer"]["value"]}
    check("V04", all(site.get(k) == v for k, v in tot.items()), f"reference {tot}; site {site}")


def v05():
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score
    meta = json.loads((ROOT / "site" / "data" / "meta.json").read_text())
    diag = meta["types"]["diagnostics"]
    tr = pd.DataFrame([f["properties"] for f in json.loads((ROOT / "site" / "data" / "tracts.geojson").read_text())["features"]])
    tr = tr[tr["type"].notna()]
    feats = diag["features"]
    logf = {"pop_density", "lively", "culture_1km", "jobs_per_km2", "slope_mean_pct"}
    X = np.column_stack([np.log1p(tr[f].astype(float)) if f in logf else tr[f].astype(float) for f in feats])
    X = (X - X.mean(0)) / X.std(0)
    aris = [adjusted_rand_score(tr["type"].astype(int), KMeans(n_clusters=diag["k"], n_init=20, random_state=s).fit(X).labels_) for s in (3, 5, 13, 77, 999)]
    shown = A["questions"]["V05"].get("type_shown")
    check("V05", shown is not None and min(aris) >= 0.8, f"Inner Sunset type shown: {shown}; refit ARI vs shipped labels {[round(a, 3) for a in aris]} (note: tract features are rounded in the shipped file)")


def v06():
    ent = json.loads((RAW / "wiki" / "wikidata_entities.json").read_text())
    nb = gpd.read_file(RAW / "sf" / "analysis_neighborhoods.geojson").to_crs(4326)
    poly = nb.loc[nb.nhood == "North Beach", "geometry"].iloc[0]
    best = {}
    for theme in ["culture", "outdoors", "builders", "food", "everyday", "kindness", "curiosity", "mobility", "wikidata"]:
        for e in osm(theme):
            q = e.get("tags", {}).get("wikidata")
            if not q or q not in ent or ent[q]["fame"] < 1:
                continue
            lon, lat = ll(e)
            if shapely.contains_xy(poly, lon, lat):
                best[f"osm:{e['type']}/{e['id']}"] = (ent[q]["fame"], e["tags"].get("name"))
    ref = sorted(best.items(), key=lambda kv: -kv[1][0])[:3]
    site = A["questions"]["V06"]["answer"]["rows"][:3]
    ok = [r[0] for r in ref] == [s["id"] for s in site] or [r[1][0] for r in ref] == [s["fame"] for s in site]
    check("V06", ok, f"reference {[(r[1][1], r[1][0]) for r in ref]}; site {[(s['name'], s['fame']) for s in site]}")


def v07_v09():
    lon0, lat0 = station("bart", "GLEN")
    ref = {f"osm:{e['type']}/{e['id']}" for e in osm("kindness") if e["tags"].get("amenity") == "public_bookcase" and hav(lon0, lat0, *ll(e)) <= 15 * 80 / 1.3}
    site = {i for i in A["questions"]["V07"]["answer"]["ids"] if i.startswith("osm:")}
    check("V07", ref == site, f"reference {len(ref)}, site {len(site)}; only-ref {sorted(ref - site)}; only-site {sorted(site - ref)}")
    lon0, lat0 = station("bart", "DBRK")
    ref = {f"osm:{e['type']}/{e['id']}" for e in osm("everyday") if e["tags"].get("shop") in ("supermarket", "greengrocer") and hav(lon0, lat0, *ll(e)) <= 10 * 80 / 1.3}
    site = {i for i in A["questions"]["V09"]["answer"]["ids"] if i.startswith("osm:")}
    check("V09", ref == site, f"reference {len(ref)}, site {len(site)}; only-ref {sorted(ref - site)}; only-site {sorted(site - ref)} (the site's grocery also includes health-food and farm shops)")


def v08():
    nb = gpd.read_file(RAW / "sf" / "analysis_neighborhoods.geojson").to_crs(4326)
    poly = nb.loc[nb.nhood == "Mission", "geometry"].iloc[0]
    els = [e for e in osm("curiosity") if e["tags"].get("tourism") == "artwork"]
    ref = sum(1 for e in els if shapely.contains_xy(poly, *ll(e)))
    check("V08", ref == A["questions"]["V08"]["answer"]["n"], f"reference {ref}; site {A['questions']['V08']['answer']['n']}")


def v10():
    cor = json.loads((ROOT / "site" / "data" / "corridors.geojson").read_text())["features"]
    polys = [shapely.geometry.shape(f["geometry"]) for f in cor]
    pl = pd.read_csv(ROOT / "data" / "curated" / "places.csv")
    eco = pd.read_csv(ROOT / "data" / "curated" / "ecosystem.csv")
    pts = pd.concat([pl, eco])
    inside = {}
    for name in ["City Lights", "Dog Eared Books", "Moe's Books"]:
        r = pts[pts.name.str.contains(name.split(" (")[0], regex=False, na=False)].dropna(subset=["lat"])
        inside[name] = bool(len(r)) and any(p.contains(shapely.Point(r.iloc[0].lon, r.iloc[0].lat)) for p in polys)
    max_area = max(f["properties"]["area_km2"] for f in cor) if cor else 0
    check("V10", sum(inside.values()) >= 2 and max_area <= 3, f"{inside}; {len(cor)} corridors, largest {max_area} km²")


def v11():
    m = json.loads((ROOT / "site" / "data" / "mobility.json").read_text())
    facts = [f for e in m["entries"] for f in e.get("facts", [])]
    no_src = [f["text"][:50] for f in facts if not f.get("source_url")]
    dated = bool(m.get("retrieved"))
    drawn = (ROOT / "site" / "data" / "av_service_areas.geojson").exists()
    official = any(e.get("geodata", {}).get("official") and e.get("geodata", {}).get("file", "") and "area" in (e.get("geodata", {}).get("note") or "").lower() for e in m["entries"])
    check("V11", not no_src and dated and (not drawn or official), f"{len(m['entries'])} operators, {len(facts)} facts, {len(no_src)} without a source; retrieved {m.get('retrieved')}; polygons drawn: {drawn}")


def v12():
    st = json.loads((ROOT / "site" / "data" / "stories.json").read_text())
    meta = json.loads((ROOT / "site" / "data" / "meta.json").read_text())
    facts = st["facts"]
    bad = [f["id"] for f in facts if f["source"] not in meta["sources"] and not str(f["source"]).startswith("http")]
    check("V12", len(facts) >= 20 and not bad, f"{len(facts)} facts; unsourced {bad}")


def v13():
    tools = A["tools"]
    ok = [t for t in tools if t["ok"] and t["has_schema"]]
    intents = {"rank_areas", "find_places", "count_places", "trip", "plan", "lookup", "search"}
    names = {t["name"] for t in tools}
    check("V13", len(ok) == len(tools) and intents <= names, f"{len(ok)}/{len(tools)} tools run with a schema; missing intents {sorted(intents - names)}; failures {[t for t in tools if not t['ok']]}")


ALIAS = {"north beach": "nb:North Beach", "glen park": "bart:GLEN", "downtown berkeley": "bart:DBRK"}


def parser_score():
    ok, fails = 0, {}
    for qid, q in Q.items():
        got, exp = A["questions"][qid]["parsed"], q["parse"]
        good = got.get("intent") == exp.get("intent")
        for k, v in exp.items():
            if not good or k == "intent":
                continue
            g = got.get(k)
            if k == "near":
                good = ALIAS.get(str(v).lower(), v) == g
            elif k in ("places",):
                good = g is not None and {x.lower() for x in v} == {x.lower() for x in g}
            elif k == "category":
                good = g is not None and set([v] if isinstance(v, str) else v) == set([g] if isinstance(g, str) else g)
            elif k == "q":
                good = g is not None and v.lower() in g.lower()
            else:
                good = v == g
            if not good:
                fails[qid] = f"{k}: got {g!r}, expected {v!r}"
        if got.get("intent") != exp.get("intent"):
            fails[qid] = f"intent {got.get('intent')} != {exp.get('intent')}"
            good = False
        ok += good
    return {"correct": ok, "n": len(Q), "failures": fails}


def main():
    for fn in (v01_v02, v03_v04, v05, v06, v07_v09, v08, v10, v11, v12, v13):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            check(fn.__name__.upper()[:3], False, f"reference error: {e!r}")
    check("V14", None, "browser smoke test (tests/smoke_browser.py)")
    scored = {k: v for k, v in R.items() if v["pass"] is not None and k != "V14"}
    ps = parser_score()
    out = {"date": date.today().isoformat(), "passed": sum(v["pass"] for v in scored.values()), "of_scored_here": len(scored),
           "checks": dict(sorted(R.items())), "parser": ps}
    (ROOT / "eval" / "results" / f"{date.today().isoformat()}_v1.json").write_text(json.dumps(out, indent=1, default=str))
    for k, v in sorted(R.items()):
        print(f"{k} {'PASS' if v['pass'] else ('----' if v['pass'] is None else 'FAIL')}  {v['detail']}")
    print(f"\nV1: {out['passed']}/{len(scored)} scored here (+ V14 in the browser test)")
    print(f"PARSER v1: {ps['correct']}/{ps['n']}", ps["failures"])


if __name__ == "__main__":
    main()
