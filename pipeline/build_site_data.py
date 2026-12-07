"""Assemble everything into the static files the site loads (site/data/).

Outputs:
  tracts.geojson          Bay Area tracts with ACS, transit, terrain, liveliness, calm
  neighborhoods.geojson   41 SF Analysis Neighborhoods with SFPD, trees, terrain, ACS rollups
  places.geojson          OSM points of interest (categorized) + curated places
  stations.geojson, transit_lines.geojson, manhattan_on_sf.geojson  (written by earlier steps)
  meta.json               sources, vintages, field dictionary, scale facts, owner's snapshot tables
"""
from __future__ import annotations

import csv
import json
from datetime import date

import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
from scipy.spatial import cKDTree

from common import CORE_BBOX, CURATED, INTERIM, RAW, SITE_DATA
import segments

UTM = 26910
BUILD_DATE = date.today().isoformat()

# --- OSM tag -> category -------------------------------------------------------------
def osm_category(t: dict) -> str | None:
    a, s, tour, lei, off = t.get("amenity"), t.get("shop"), t.get("tourism"), t.get("leisure"), t.get("office")
    if s == "books": return "books"
    if a == "library": return "library"
    if tour == "museum": return "museum"
    if tour == "gallery" or a == "arts_centre": return "gallery"
    if a in ("theatre", "music_venue"): return "stage"
    if a == "cinema": return "cinema"
    if a == "cafe": return "cafe"
    if tour == "viewpoint": return "viewpoint"
    if t.get("natural") == "peak": return "peak"
    if t.get("highway") == "trailhead": return "trailhead"
    if lei in ("park", "nature_reserve"): return "park"
    if lei == "hackerspace": return "hackerspace"
    if a == "coworking_space" or off == "coworking": return "coworking"
    if a == "research_institute" or off == "research": return "research"
    if a == "university": return "university"
    if t.get("sport") == "climbing": return "climbing"
    if a == "marketplace": return "market"
    if a == "community_centre": return "community"
    if s == "bicycle": return "bike_shop"
    if s in ("music", "art", "craft"): return "art_shop"
    # v1 categories
    if s in ("supermarket", "greengrocer", "health_food", "farm"): return "grocery"
    if s in ("bakery", "deli"): return "bakery"
    if a == "public_bookcase": return "public_bookcase"
    if a == "social_facility": return "food_bank"
    if lei == "garden": return "community_garden"
    if tour == "artwork": return "artwork"
    if a == "planetarium" or t.get("man_made") == "observatory": return "observatory"
    if a == "ferry_terminal": return "ferry"
    if t.get("historic"): return "historic"
    if tour == "attraction": return "attraction"
    return None


UNNAMED_LABEL = {"viewpoint": "Viewpoint", "trailhead": "Trailhead", "books": "Bookshop (no name in OSM)",
                 "cafe": "Café (no name in OSM)", "artwork": "Public art (no name in OSM)",
                 "public_bookcase": "Little free library", "community_garden": "Community garden",
                 "food_bank": "Food bank", "grocery": "Grocery (no name in OSM)", "bakery": "Bakery (no name in OSM)"}
FOOD = {"restaurant", "cafe", "bar", "pub", "nightclub", "fast_food", "ice_cream"}
CULTURE = {"books", "library", "museum", "gallery", "stage", "cinema"}
NAME_REQUIRED = {"peak", "park", "historic", "attraction", "ferry"}
LANDMARK_MIN_FAME = 12  # Wikipedia language editions; features otherwise uncategorized become "landmark"


def load_fame():
    p = RAW / "wiki" / "wikidata_entities.json"
    return json.loads(p.read_text()) if p.exists() else {}


def brand_qids():
    """A Wikidata item mapped under 3+ different names is a brand or organization (e.g. Amazon
    delivery stations tagged with Amazon's item), not a place. Multi-segment landmarks such as the
    Golden Gate Bridge share one item under one name, so they keep their fame."""
    from collections import defaultdict
    names = defaultdict(set)
    for e in json.loads((RAW / "osm" / "wikidata.json").read_text())["elements"]:
        q = e["tags"].get("wikidata")
        if q:
            names[q].add(e["tags"].get("name", ""))
    return {q for q, n in names.items() if len(n) >= 3}


def load_osm():
    pts, food = [], []
    fame = load_fame()
    brands = brand_qids()
    for name in ["culture", "outdoors", "builders", "food", "everyday", "kindness", "curiosity", "mobility", "wikidata"]:
        p = RAW / "osm" / f"{name}.json"
        if not p.exists():
            print(f"  ! missing OSM {name}"); continue
        for e in json.loads(p.read_text())["elements"]:
            t = e.get("tags", {})
            lat = e.get("lat", e.get("center", {}).get("lat"))
            lon = e.get("lon", e.get("center", {}).get("lon"))
            if lat is None:
                continue
            oid = f"osm:{e['type']}/{e['id']}"
            if t.get("amenity") in FOOD:
                food.append({"id": oid, "lon": lon, "lat": lat, "kind": t["amenity"]})
            cat = osm_category(t)
            wd = {} if t.get("wikidata") in brands or t.get("place") else fame.get(t.get("wikidata", ""), {})
            if cat is None and name == "wikidata" and wd.get("fame", 0) >= LANDMARK_MIN_FAME and t.get("name"):
                cat = "org_hq" if t.get("office") or t.get("building") in ("office", "commercial") else "landmark"
            if cat is None or (not t.get("name") and cat in NAME_REQUIRED):
                continue
            addr = " ".join(x for x in [t.get("addr:housenumber"), t.get("addr:street")] if x)
            pts.append({"id": oid, "name": t.get("name") or UNNAMED_LABEL.get(cat, cat.replace("_", " ").capitalize()), "unnamed": not t.get("name") or None, "cat": cat, "lon": round(lon, 6),
                        "lat": round(lat, 6), "addr": addr or None, "web": t.get("website") or t.get("contact:website"),
                        "hours": t.get("opening_hours"), "src": "osm", "street": t.get("addr:street"),
                        "fame": wd.get("fame"), "wiki": wd.get("enwiki"), "wdesc": wd.get("desc"),
                        "art": t.get("artwork_type"), "wikidata": t.get("wikidata")})
    places = pd.DataFrame(pts).drop_duplicates("id")  # first theme wins; wikidata pass only adds landmarks
    # one point per landmark: segments of one bridge / park share a Wikidata item and a name
    has_wd = places["wikidata"].notna()
    places = pd.concat([places[~has_wd], places[has_wd].drop_duplicates(["wikidata", "name"])]).sort_index()
    food = pd.DataFrame(food).drop_duplicates("id")
    return places, food


def name_key(s) -> str:
    """Lower-case alphanumeric words of a name: the one normalizer for matching names across sources."""
    return " ".join("".join(ch.lower() if ch.isalnum() else " " for ch in str(s)).split())


def load_curated():
    frames = []
    # origin: "owner" = the owner's own notes; "list" = sourced lists built for way2bay (ecosystem, AI companies)
    for f, origin in (("places.csv", "owner"), ("ecosystem.csv", "list")):
        p = CURATED / f
        if p.exists():
            frames.append(pd.DataFrame(list(csv.DictReader(open(p)))).assign(origin=origin))
    ai = CURATED / "ai_companies.csv"  # sourced AI company list with funding (Firecrawl research, 2026-12-03)
    if ai.exists():
        a = pd.DataFrame(list(csv.DictReader(open(ai))))
        a["layer"] = a["category"].map({"frontier_lab": "ai_lab", "neo_lab": "ai_lab", "ai_infra": "ai_infra",
                                        "ai_app": "ai_startup", "ai_research_org": "research"}).fillna("ai_startup")
        a["note"] = ""  # the card shows category, stage and segment; sources live in ai_companies.json
        a["origin"] = "list"
        a["kind"] = "point"
        a["source_id"] = a["coord_source"] if "coord_source" in a else ""
        a["verify_note"] = a["notes"] if "notes" in a else ""
        a["id"] = "ai-" + a["id"].astype(str)
        # Map placement needs a sourced street address (company page or a named OSM element). The list's own
        # `verified` flag (office city + funding total from fetched pages) is kept for the card, not for placement.
        street = a["address_precision"].eq("street") & pd.to_numeric(a["lat"], errors="coerce").notna()
        a["verified"] = np.where(street, "yes", "no")
        frames.append(a)
    if not frames:
        print("  ! no curated places yet"); return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df["id"] = df["id"].astype(str)
    df = df.drop_duplicates("id")
    # one row per organization: funding columns from the AI list fold into an existing curated row with the same name
    FUND = ["total_funding_usd", "total_funding_as_of", "total_funding_source_url", "last_round", "last_round_usd",
            "last_round_date", "last_round_source_url", "notable_investors", "stage", "ai_segment"]
    for c in FUND:
        if c not in df:
            df[c] = None
    df["_key"] = df["name"].map(name_key)
    keep = []
    for _, g in df.groupby("_key", sort=False):
        g = g.copy()
        g["_has_ll"] = pd.to_numeric(g["lat"], errors="coerce").notna() & g["verified"].astype(str).str.lower().eq("yes")
        base = g.sort_values("_has_ll", ascending=False).iloc[0].copy()
        for c in FUND:
            vals = [v for v in g[c].tolist() if isinstance(v, str) and v.strip()]
            if vals:
                base[c] = vals[0]
        keep.append(base)
    df = pd.DataFrame(keep).drop(columns=["_key", "_has_ll"])
    df["verified"] = df["verified"].str.lower().eq("yes")
    for c in ["lat", "lon"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def to_utm(lon, lat):
    g = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs=4326).to_crs(UTM)
    return np.c_[g.x.values, g.y.values]


def pct_rank(s: pd.Series) -> pd.Series:
    return s.rank(pct=True)


def main():
    places, food = load_osm()
    curated = load_curated()
    print(f"  OSM places {len(places)}, food points {len(food)}, curated {len(curated)}")

    # ---------------- tracts
    tr = gpd.read_file(INTERIM / "tracts.gpkg").to_crs(4326)
    tt = pd.read_csv(INTERIM / "tract_transit.csv", dtype={"GEOID": str})
    tz = pd.read_csv(INTERIM / "terrain_tracts.csv", dtype={"GEOID": str})
    tr = tr.merge(tt, on="GEOID", how="left").merge(tz, on="GEOID", how="left")
    # city (Census place) and SF neighborhood by representative point
    plc = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2024_06_place_500k.zip'}").to_crs(4326)[["NAME", "geometry"]]
    rp = gpd.GeoDataFrame(tr[["GEOID"]], geometry=gpd.points_from_xy(tr.rep_lon, tr.rep_lat), crs=4326)
    city = gpd.sjoin(rp, plc, predicate="within").drop_duplicates("GEOID").set_index("GEOID")["NAME"]
    tr["city"] = tr["GEOID"].map(city)
    tr.loc[tr["city"].isna(), "city"] = "Unincorporated " + tr.loc[tr["city"].isna(), "county"] + " County"
    t2n = pd.read_csv(INTERIM / "sf_tract_to_neighborhood.csv", dtype={"GEOID": str}).set_index("GEOID")["neighborhood"]
    tr["neighborhood"] = tr["GEOID"].map(t2n)

    # liveliness: food & drink points per km2 inside each tract; culture within 1 km walk
    W, S, E, N = CORE_BBOX
    in_core = tr.intersects(shapely.box(W, S, E, N))
    fg = gpd.GeoDataFrame(food, geometry=gpd.points_from_xy(food.lon, food.lat), crs=4326)
    fj = gpd.sjoin(fg, tr[["GEOID", "geometry"]], predicate="within")
    tr["n_food"] = tr["GEOID"].map(fj.groupby("GEOID").size()).fillna(0)
    tr["n_cafes"] = tr["GEOID"].map(fj[fj.kind == "cafe"].groupby("GEOID").size()).fillna(0)
    tr.loc[~in_core, ["n_food", "n_cafes"]] = np.nan
    tr["lively"] = (tr["n_food"] / tr["land_km2"].where(tr["land_km2"] > 0)).round(1)
    cult = places[places.cat.isin(CULTURE)]
    cxy = to_utm(cult.lon, cult.lat)
    radius = 1000 / 1.3  # 1 km walk -> straight-line
    cnt = cKDTree(cxy).query_ball_point(tr[["rep_x", "rep_y"]].to_numpy(), radius, return_length=True)
    tr["culture_1km"] = np.where(in_core, cnt, np.nan)
    # calm (tract) = mean pct-rank of (-lively) and (-pop density) over core tracts
    core = in_core & tr["lively"].notna() & tr["pop_density"].notna()
    tr["calm"] = np.nan
    tr.loc[core, "calm"] = ((pct_rank(-tr.loc[core, "lively"]) + pct_rank(-tr.loc[core, "pop_density"])) / 2).round(3)

    # v1: jobs (LODES 2023) and tract types (k-means; pipeline/segments.py)
    jb = pd.read_csv(INTERIM / "tract_jobs.csv", dtype={"GEOID": str})
    tr = tr.merge(jb[["GEOID", "jobs_total", "jobs_tech"]], on="GEOID", how="left")
    tr[["jobs_total", "jobs_tech"]] = tr[["jobs_total", "jobs_tech"]].fillna(0)
    area = tr["land_km2"].where(tr["land_km2"] > 0)
    tr["jobs_per_km2"] = (tr["jobs_total"] / area).round(0)
    tr["tech_per_km2"] = (tr["jobs_tech"] / area).round(0)
    lc = INTERIM / "tract_landcover.csv"
    if lc.exists():
        tr = tr.merge(pd.read_csv(lc, dtype={"GEOID": str}).drop(columns=["lc_pixels"]), on="GEOID", how="left")
    av = pd.read_csv(INTERIM / "tract_av.csv", dtype={"GEOID": str}) if (INTERIM / "tract_av.csv").exists() else None
    if av is not None:
        tr = tr.merge(av, on="GEOID", how="left")
    cand = (in_core & (tr["pop"] >= 500) & (tr["GEOID"].str[5:7] != "98")
            & tr[list(segments.FEATURES)].notna().all(axis=1))
    labels, profiles, diag = segments.tract_types(tr.loc[cand].reset_index(drop=True))
    tr["type"] = np.nan
    tr.loc[cand, "type"] = labels
    tr["type_name"] = tr["type"].map(lambda v: profiles[int(v)]["name"] if v == v else None)
    print(f"  tract types: k={diag['k']} silhouette={diag['silhouette_by_k'][diag['k']]:.3f} ARI vs other seeds {[round(a, 2) for a in diag['ari_vs_other_seeds']]}")
    for i, pr in sorted(profiles.items()):
        print(f"    {i} {pr['name']:34s} n={pr['n']:4d}  {pr['signature']}")

    keep = {
        "GEOID": "id", "NAMELSAD": "name", "county": "county", "city": "city", "neighborhood": "neighborhood",
        "pop": "pop", "pop_density": "pop_density", "median_age": "median_age", "pct_25_34": "pct_25_34",
        "pct_foreign_born": "pct_foreign_born", "n_foreign_born": "n_foreign_born", "diversity": "diversity", "largest_group": "largest_group",
        "pct_bachelors_plus": "pct_bachelors_plus", "pct_grad_degree": "pct_grad_degree",
        "income_median": "income_median", "income_capped": "income_capped",
        "rent_median": "rent_median", "rent_capped": "rent_capped", "rent_moe": "rent_moe",
        "rent_studio": "rent_studio", "rent_studio_capped": "rent_studio_capped", "rent_studio_moe": "rent_studio_moe",
        "rent_1br": "rent_1br", "rent_1br_capped": "rent_1br_capped",
        "pct_renter": "pct_renter", "pct_transit": "pct_transit", "pct_bike": "pct_bike", "pct_walk": "pct_walk",
        "pct_wfh": "pct_wfh",
        "min_stanford": "min_stanford", "best_stanford": "best_stanford", "min_berkeley": "min_berkeley",
        "best_berkeley": "best_berkeley", "min_fidi": "min_fidi", "best_fidi": "best_fidi",
        "min_mtv": "min_mtv", "best_mtv": "best_mtv",
        "walk_bart_min": "walk_bart_min", "nearest_bart": "nearest_bart",
        "walk_caltrain_min": "walk_caltrain_min", "nearest_caltrain": "nearest_caltrain",
        "elev_mean_m": "elev_mean_m", "slope_mean_pct": "slope_mean_pct", "pct_steep": "pct_steep",
        "lively": "lively", "n_cafes": "n_cafes", "culture_1km": "culture_1km", "calm": "calm",
        "rep_lon": "lon", "rep_lat": "lat", "land_km2": "land_km2",
        "jobs_total": "jobs_total", "jobs_tech": "jobs_tech", "jobs_per_km2": "jobs_per_km2", "tech_per_km2": "tech_per_km2",
        "type": "type", "type_name": "type_name", "zoox_pickups": "zoox_pickups",
        "pct_tree": "pct_tree", "pct_grass": "pct_grass", "pct_shrub": "pct_shrub", "pct_wetland": "pct_wetland", "pct_green": "pct_green",
    }
    out = tr[list(keep) + ["geometry"]].rename(columns=keep)
    out["name"] = out["name"].str.replace("Census Tract ", "Tract ", regex=False)
    for c in ["pct_25_34", "pct_foreign_born", "diversity", "pct_bachelors_plus", "pct_grad_degree", "pct_renter",
              "pct_transit", "pct_bike", "pct_walk", "pct_wfh"]:
        out[c] = out[c].round(3)
    for c in ["pop_density", "income_median", "rent_median", "rent_studio", "rent_1br", "rent_moe", "rent_studio_moe"]:
        out[c] = out[c].round(0)
    out["land_km2"] = out["land_km2"].round(3)
    for c in ["income_capped", "rent_capped", "rent_studio_capped", "rent_1br_capped"]:
        out[c] = out[c].astype(bool)
    out["type"] = out["type"].astype("Int64")
    out["geometry"] = out.geometry.simplify(0.00015, preserve_topology=True)
    write_geojson(out, SITE_DATA / "tracts.geojson")

    # ---------------- SF neighborhoods
    nb = gpd.read_file(INTERIM / "sf_neighborhoods.gpkg").to_crs(4326)
    fj2 = gpd.sjoin(fg, nb[["neighborhood", "geometry"]], predicate="within")
    nb["n_food"] = nb["neighborhood"].map(fj2.groupby("neighborhood").size()).fillna(0)
    nb["lively"] = (nb["n_food"] / nb["area_km2"]).round(1)
    # Calm describes places people live: undefined below 2,000 residents/km2 (parks, the Presidio,
    # Treasure Island, Lake Merced). Change logged in DECISIONS.md 2026-12-03 (post-hoc, after eval run 1).
    res = nb["pop_density"] >= 2000
    nb["calm"] = np.nan
    nb.loc[res, "calm"] = ((pct_rank(-nb.loc[res, "incidents_per_km2"]) + pct_rank(-nb.loc[res, "lively"])
                            + pct_rank(-nb.loc[res, "pop_density"])) / 3).round(3)
    pg = gpd.GeoDataFrame(places, geometry=gpd.points_from_xy(places.lon, places.lat), crs=4326)
    pj = gpd.sjoin(pg, nb[["neighborhood", "geometry"]], predicate="within")
    for cat in ["books", "cafe", "museum", "gallery", "library", "park"]:
        nb[f"n_{cat}"] = nb["neighborhood"].map(pj[pj.cat == cat].groupby("neighborhood").size()).fillna(0).astype(int)
    nlc = INTERIM / "nb_landcover.csv"
    if nlc.exists():
        nb = nb.merge(pd.read_csv(nlc).drop(columns=["lc_pixels"]), on="neighborhood", how="left")
    t_nb = tr.dropna(subset=["neighborhood", "type"]).groupby(["neighborhood", "type_name"])["pop"].sum().reset_index()
    t_nb = t_nb.sort_values("pop", ascending=False).drop_duplicates("neighborhood").set_index("neighborhood")["type_name"]
    nb["type_name"] = nb["neighborhood"].map(t_nb)
    nb["wiki"] = nb["neighborhood"].map(neighborhood_wiki(nb))
    sf_union = shapely.union_all(nb.geometry.values)  # unsimplified: used for in_sf tests
    nb["geometry"] = nb.geometry.simplify(0.00008, preserve_topology=True)
    c = nb.to_crs(UTM).representative_point().to_crs(4326)
    nb["lon"], nb["lat"] = c.x.round(6), c.y.round(6)
    write_geojson(nb, SITE_DATA / "neighborhoods.geojson")

    # ---------------- places (OSM + curated)
    places["in_sf"] = shapely.contains_xy(sf_union, places.lon.to_numpy(), places.lat.to_numpy())
    feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [r.lon, r.lat]},
              "properties": {k: v for k, v in r._asdict().items() if k not in ("lon", "lat", "Index") and v is not None and v == v}}
             for r in places.itertuples()]
    cur = curated[curated["verified"] & curated["lat"].notna()] if len(curated) else curated
    # Merge each curated note into the matching OSM place (same name word, <= 120 m) so a shop is
    # never drawn or counted twice; otherwise add it as its own curated point.
    by_id = {f["properties"]["id"]: f for f in feats}
    pxy = places[["lon", "lat"]].to_numpy()
    stop = {"the", "and", "street", "st", "coffee", "cafe", "books", "park", "san", "francisco"}
    words = lambda s: {w for w in name_key(s).split() if len(w) >= 4 and w not in stop}
    merged = 0
    for r in cur.itertuples() if len(cur) else []:
        d = np.hypot((pxy[:, 0] - r.lon) * 88000, (pxy[:, 1] - r.lat) * 111000)
        hit = None
        for i in np.argsort(d)[:8]:
            if d[i] <= 120 and words(r.name) & words(places.iloc[i]["name"]):
                hit = places.iloc[i]["id"]; break
        if hit and r.kind != "area":
            pr = by_id[hit]["properties"]
            pr.update(curated=True, curated_by=r.origin, note=r.note or None, curated_layer=r.layer, curated_name=r.name, **funding(r))
            pr = {k: v for k, v in pr.items() if v is not None}; by_id[hit]["properties"] = pr
            merged += 1
            continue
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(r.lon, 6), round(r.lat, 6)]},
                      "properties": {"id": f"curated:{r.id}", "name": r.name, "cat": r.layer, "note": r.note,
                                     "addr": r.address if isinstance(r.address, str) and r.address else None,
                                     "src": "curated", "source_id": r.source_id, "kind": r.kind,
                                     "in_sf": bool(shapely.contains_xy(sf_union, r.lon, r.lat)), "curated": True,
                                     "curated_by": r.origin, **funding(r)}})
    print(f"  curated: {merged} merged into OSM places, {len(cur) - merged} added as own points")
    (SITE_DATA / "places.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
    write_ai_companies(feats)
    build_corridors(places, food, nb, sf_union, plc)
    # AI-list companies without a street address are listed in ai_companies.json, not here
    unplaced = curated[(~curated["verified"] | curated["lat"].isna()) & ~curated["id"].str.startswith("ai-")][["name", "layer", "verify_note"]].to_dict("records") if len(curated) else []

    # ---------------- meta
    manifest = json.loads((RAW / "MANIFEST.json").read_text())
    meta = {
        "build_date": BUILD_DATE,
        "scale": json.loads((INTERIM / "scale.json").read_text()),
        "sf_highest_point": json.loads((INTERIM / "sf_highest_point.json").read_text()),
        "fields": FIELDS,
        "sources": sources(manifest),
        "snapshot_rents": SNAPSHOT_RENTS,
        "trip_reference": TRIP_REFERENCE,
        "unplaced_curated": unplaced,
        "types": {"profiles": {str(k): v for k, v in profiles.items()}, "diagnostics": diag},
        "rooms_cities": json.loads((INTERIM / "rooms_cities.json").read_text()),
        "av": json.loads((INTERIM / "av_summary.json").read_text()) if (INTERIM / "av_summary.json").exists() else None,
        "counts": {"tracts": len(out), "neighborhoods": len(nb), "places": len(feats),
                   "stations": len(json.loads((SITE_DATA / "stations.geojson").read_text())["features"])},
    }
    (SITE_DATA / "meta.json").write_text(json.dumps(meta, indent=1, default=lambda o: None))
    sizes = {p.name: round(p.stat().st_size / 1e6, 2) for p in SITE_DATA.glob("*") if p.is_file()}
    print("  site/data sizes (MB):", sizes)


def write_ai_companies(feats):
    """Every company in the sourced AI list, placed or not, for the Ecosystem panel and for agents.
    A company without a sourced street address keeps its office city and gets no map point."""
    src = CURATED / "ai_companies.csv"
    if not src.exists():
        return
    rows = pd.DataFrame(list(csv.DictReader(open(src))))
    on_map = {}
    for f in feats:
        p = f["properties"]
        if p.get("curated"):
            on_map.setdefault(name_key(p.get("curated_name") or p["name"]), p["id"])
    out = []
    for r in rows.itertuples():
        s = lambda v: v.strip() if isinstance(v, str) and v.strip() else None
        c = {"id": r.id, "name": r.name, "category": r.category, "city": s(r.bay_office_city),
             "precision": s(r.address_precision), "place_id": on_map.get(name_key(r.name)),
             "address": s(r.address) if r.address_precision == "street" else None,
             "office_src": s(r.address_source_url), "list_source": s(r.list_source),
             "figures_verified": str(r.verified).lower() == "yes", "research_note": s(r.notes),
             **funding(r)}
        c["stage"] = s(r.stage) or "unknown"
        out.append({k: v for k, v in c.items() if v is not None})
    out.sort(key=lambda c: (-(c.get("funding_usd") or 0), c["name"].lower()))
    doc = {"as_of": "2026-12-03", "n": len(out), "n_on_map": sum(1 for c in out if c.get("place_id")),
           "method": "Public sources only (company pages, press releases, reputable news), each figure linked and dated. "
                     "Totals are as stated by the source and can include debt. Stage comes from the last disclosed round "
                     "(Series D or later = growth). Segment is a judgement from the company's own description. "
                     "figures_verified = office city and funding total both read from fetched pages.",
           "companies": out}
    (SITE_DATA / "ai_companies.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"  ai_companies: {len(out)} companies, {doc['n_on_map']} on the map")


def funding(r):
    """Sourced funding fields for AI companies (blank values are omitted)."""
    def num(v):
        return isinstance(v, str) and v.strip().replace(".", "", 1).isdigit()
    out = {}
    v = getattr(r, "total_funding_usd", None)
    if num(v):
        out["funding_usd"] = int(float(v))
        out["funding_as_of"] = getattr(r, "total_funding_as_of", None)
        out["funding_src"] = getattr(r, "total_funding_source_url", None)
        if not (isinstance(out["funding_as_of"], str) and out["funding_as_of"].strip()):
            out["funding_undated"] = 1  # the source page carries no date: shown as such, never guessed
    lr = getattr(r, "last_round", None)
    if isinstance(lr, str) and lr.strip():
        out["last_round"] = lr
        lu = getattr(r, "last_round_usd", None)
        if num(lu):
            out["last_round_usd"] = int(float(lu))
        out["last_round_date"] = getattr(r, "last_round_date", None)
        out["last_round_src"] = getattr(r, "last_round_source_url", None)
    vu = getattr(r, "valuation_usd", None)
    if num(vu):  # recorded only with a stated basis (post-money unless the owner widens it); see ai_companies_log.md
        out["valuation_usd"] = int(float(vu))
        out["valuation_date"] = getattr(r, "valuation_date", None)
        out["valuation_src"] = getattr(r, "valuation_source_url", None)
        out["valuation_basis"] = getattr(r, "valuation_basis", None)
    inv = getattr(r, "notable_investors", None)
    if isinstance(inv, str) and inv.strip():
        out["investors"] = inv
    for k in ("stage", "ai_segment"):
        v = getattr(r, k, None)
        if isinstance(v, str) and v.strip() and v.strip() != "unknown":
            out[k] = v.strip()
    return {k: v for k, v in out.items() if isinstance(v, (int, float)) or (isinstance(v, str) and v)}


def neighborhood_wiki(nb):
    """Match each SF neighborhood to an OSM place node (with a wikidata tag) inside it whose name
    shares a word with the neighborhood name; return its English Wikipedia title."""
    fame = load_fame()
    els = json.loads((RAW / "osm" / "wikidata.json").read_text())["elements"]
    pl = [e for e in els if e["tags"].get("place") in ("neighbourhood", "suburb", "quarter") and e["tags"].get("name")]
    out = {}
    for r in nb.itertuples():
        nw = {w.lower() for w in r.neighborhood.replace("/", " ").split() if len(w) > 3}
        best = None
        for e in pl:
            lon, lat = e.get("lon", e.get("center", {}).get("lon")), e.get("lat", e.get("center", {}).get("lat"))
            if not shapely.contains_xy(r.geometry, lon, lat):
                continue
            ew = {w.lower() for w in e["tags"]["name"].split() if len(w) > 3}
            t = fame.get(e["tags"]["wikidata"], {}).get("enwiki")
            if t and nw & ew:
                best = t
                break
        out[r.neighborhood] = best
    return out


def build_corridors(places, food, nb, sf_union, plc):
    pts = places[places.cat.isin(segments.CORRIDOR_CATS | {"cafe"})][["lon", "lat", "cat", "street", "name"]].copy()
    bars = food[food.kind.isin(["bar", "pub"])][["lon", "lat"]].copy()
    bars["cat"], bars["street"], bars["name"] = "bar", None, None
    cg = segments.corridors(pd.concat([pts, bars], ignore_index=True))
    feats = []
    for i, r in cg.iterrows():
        c = r.geometry.representative_point()
        where = None
        if shapely.contains_xy(sf_union, c.x, c.y):
            hit = nb[nb.contains(c)]
            where = hit.iloc[0]["neighborhood"] if len(hit) else "San Francisco"
        else:
            hit = plc[plc.contains(c)]
            where = hit.iloc[0]["NAME"] if len(hit) else None
        name = " · ".join(x for x in [r.street, where] if x) or f"Corridor {i + 1}"
        feats.append({"type": "Feature", "geometry": json.loads(shapely.to_geojson(shapely.set_precision(r.geometry.simplify(0.00005), 0.00001))),
                      "properties": {"id": f"corridor:{i + 1}", "name": name, "where": where, "street": r.street, "n": int(r.n),
                                     "n_culture": int(r.n_culture), "n_books": int(r.n_books), "n_cafes": int(r.n_cafes),
                                     "area_km2": float(r.area_km2), "examples": list(r.examples),
                                     "lon": round(c.x, 6), "lat": round(c.y, 6)}})
    (SITE_DATA / "corridors.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
    print(f"  corridors: {len(feats)} (largest {max((f['properties']['area_km2'] for f in feats), default=0)} km²): "
          + "; ".join(f["properties"]["name"] for f in feats[:8]))


def write_geojson(gdf, path):
    gdf = gdf.copy()
    feats = []
    for row, geom in zip(gdf.drop(columns="geometry").to_dict("records"), gdf.geometry):
        props = {}
        for k, v in row.items():
            if v is None or (isinstance(v, float) and np.isnan(v)):
                continue
            if isinstance(v, (np.integer,)):
                v = int(v)
            elif isinstance(v, (np.floating,)):
                v = float(v)
            elif isinstance(v, (np.bool_,)):
                v = bool(v)
            props[k] = v
        g = json.loads(shapely.to_geojson(shapely.set_precision(geom, 0.00001)))
        feats.append({"type": "Feature", "geometry": g, "properties": props})
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))


# --- field dictionary: label, unit/format, source key, which direction is "better" for a newcomer
FIELDS = {
    "rent_median": {"label": "Median gross rent (all renters)", "fmt": "usd", "src": "acs", "better": "low", "group": "Live",
                    "note": "All occupied rentals incl. long rent-controlled tenancies: well below today's asking rents. Capped at $3,501+."},
    "rent_studio": {"label": "Median gross rent, studio", "fmt": "usd", "src": "acs", "better": "low", "group": "Live",
                    "note": "Many tracts have too few studios for an estimate."},
    "rent_1br": {"label": "Median gross rent, 1 bedroom", "fmt": "usd", "src": "acs", "better": "low", "group": "Live"},
    "income_median": {"label": "Median household income", "fmt": "usd", "src": "acs", "group": "People"},
    "pct_renter": {"label": "Renter households", "fmt": "pct", "src": "acs", "group": "Live"},
    "min_stanford": {"label": "Transit to Stanford (typical)", "fmt": "min", "src": "gtfs", "better": "low", "group": "Commute",
                     "note": "To Palo Alto Caltrain, arrive 8-10 am weekday; includes walking to the first stop and waiting."},
    "min_berkeley": {"label": "Transit to Berkeley (typical)", "fmt": "min", "src": "gtfs", "better": "low", "group": "Commute",
                     "note": "To Downtown Berkeley BART, arrive 8-10 am weekday."},
    "min_fidi": {"label": "Transit to FiDi (typical)", "fmt": "min", "src": "gtfs", "better": "low", "group": "Commute",
                 "note": "To Montgomery St BART, arrive 8-10 am weekday."},
    "min_mtv": {"label": "Transit to Mountain View (typical)", "fmt": "min", "src": "gtfs", "better": "low", "group": "Commute",
                "note": "To Mountain View Caltrain, arrive 8-10 am weekday."},
    "best_stanford": {"label": "Fastest trip to Stanford", "fmt": "min", "src": "gtfs", "better": "low", "group": "Commute"},
    "best_berkeley": {"label": "Fastest trip to Berkeley", "fmt": "min", "src": "gtfs", "better": "low", "group": "Commute"},
    "walk_caltrain_min": {"label": "Walk to nearest Caltrain", "fmt": "min", "src": "gtfs", "better": "low", "group": "Commute"},
    "walk_bart_min": {"label": "Walk to nearest BART", "fmt": "min", "src": "gtfs", "better": "low", "group": "Commute"},
    "calm": {"label": "Calm index", "fmt": "idx", "src": "derived", "better": "high", "group": "Vibe",
             "note": "Tracts: mean percentile of low food/drink density and low population density. SF neighborhoods also use low incident density, and only neighborhoods with 2,000+ residents per km² get a score."},
    "lively": {"label": "Food & drink places per km²", "fmt": "num", "src": "osm", "group": "Vibe"},
    "culture_1km": {"label": "Bookshops, libraries, museums, galleries, stages within 1 km walk", "fmt": "int", "src": "osm", "better": "high", "group": "Vibe"},
    "n_cafes": {"label": "Cafés in tract", "fmt": "int", "src": "osm", "group": "Vibe"},
    "diversity": {"label": "Diversity (Simpson index)", "fmt": "idx", "src": "acs", "better": "high", "group": "People",
                  "note": "Chance two random residents are in different race/ethnicity groups (7 groups)."},
    "pct_foreign_born": {"label": "Foreign-born residents", "fmt": "pct", "src": "acs", "group": "People"},
    "pct_25_34": {"label": "Residents aged 25-34", "fmt": "pct", "src": "acs", "group": "People"},
    "median_age": {"label": "Median age", "fmt": "num", "src": "acs", "group": "People"},
    "pct_bachelors_plus": {"label": "Adults with a bachelor's or higher", "fmt": "pct", "src": "acs", "group": "People"},
    "pct_grad_degree": {"label": "Adults with a graduate degree", "fmt": "pct", "src": "acs", "group": "People"},
    "pop_density": {"label": "Residents per km²", "fmt": "int", "src": "acs", "group": "People"},
    "pct_transit": {"label": "Commute by transit", "fmt": "pct", "src": "acs", "group": "Getting around"},
    "pct_bike": {"label": "Commute by bike", "fmt": "pct", "src": "acs", "group": "Getting around"},
    "pct_walk": {"label": "Commute on foot", "fmt": "pct", "src": "acs", "group": "Getting around"},
    "pct_wfh": {"label": "Work from home", "fmt": "pct", "src": "acs", "group": "Getting around"},
    "slope_mean_pct": {"label": "Mean slope", "fmt": "pctpt", "src": "terrain", "better": "low", "group": "Terrain"},
    "pct_steep": {"label": "Area steeper than 10%", "fmt": "pct", "src": "terrain", "better": "low", "group": "Terrain"},
    "elev_mean_m": {"label": "Mean elevation", "fmt": "m", "src": "terrain", "group": "Terrain"},
    # neighborhood-only
    "incidents_per_km2": {"label": "Police incident reports per km² (12 mo)", "fmt": "int", "src": "sfpd", "better": "low", "group": "Care"},
    "property_per_km2": {"label": "Property crime reports per km²", "fmt": "int", "src": "sfpd", "better": "low", "group": "Care"},
    "violent_per_km2": {"label": "Violent crime reports per km²", "fmt": "int", "src": "sfpd", "better": "low", "group": "Care"},
    "car_breakins": {"label": "Car break-ins (12 mo)", "fmt": "int", "src": "sfpd", "better": "low", "group": "Care"},
    "car_breakins_per_km2": {"label": "Car break-ins per km²", "fmt": "int", "src": "sfpd", "better": "low", "group": "Care"},
    "drug_per_km2": {"label": "Drug offense reports per km²", "fmt": "int", "src": "sfpd", "better": "low", "group": "Care"},
    "night_share": {"label": "Share of reports 8 pm-6 am", "fmt": "pct", "src": "sfpd", "group": "Care"},
    "trees_per_km2": {"label": "Street trees per km²", "fmt": "int", "src": "trees", "better": "high", "group": "Vibe"},
    "rent_median_wavg": {"label": "Avg. of tract median rents (renter-weighted)", "fmt": "usd", "src": "acs", "better": "low", "group": "Live"},
    # v1
    "jobs_tech": {"label": "Tech jobs (information + professional/technical)", "fmt": "int", "src": "lodes", "group": "Opportunity"},
    "tech_per_km2": {"label": "Tech jobs per km²", "fmt": "int", "src": "lodes", "better": "high", "group": "Opportunity",
                     "note": "LODES 2023, NAICS 51 + 54, counted where people work (not where they live)."},
    "jobs_per_km2": {"label": "All jobs per km²", "fmt": "int", "src": "lodes", "group": "Opportunity"},
    "jobs_total": {"label": "All jobs", "fmt": "int", "src": "lodes", "group": "Opportunity"},
    "pct_tree": {"label": "Tree cover", "fmt": "pct", "src": "worldcover", "better": "high", "group": "Nature",
                 "note": "ESA WorldCover 2021 (10 m). Trees of any density; doesn't separate dense forest from open woodland."},
    "pct_grass": {"label": "Grassland / meadow", "fmt": "pct", "src": "worldcover", "group": "Nature"},
    "pct_shrub": {"label": "Shrubland / chaparral", "fmt": "pct", "src": "worldcover", "group": "Nature"},
    "pct_wetland": {"label": "Wetland / marsh", "fmt": "pct", "src": "worldcover", "group": "Nature"},
    "pct_green": {"label": "All green cover (trees, shrub, grass, wetland)", "fmt": "pct", "src": "worldcover", "better": "high", "group": "Nature"},
    "zoox_pickups": {"label": "Zoox robotaxi pickups (Jul–Sep 2026)", "fmt": "int", "src": "cpuc", "group": "Move",
                     "note": "Zoox trip records filed with the CPUC; about 30% of trips are redacted. Pickups, not service area."},
    "type_name": {"label": "Neighborhood type", "fmt": "text", "src": "derived", "group": "Vibe",
                  "note": "k-means over 9 tract features; see the Types lens for each type's profile."},
}

SOURCE_INFO = {
    "acs": ("U.S. Census Bureau, ACS 5-year 2020-2024, table-based summary files", "Public domain", "acs5y2024_b25064"),
    "tiger": ("U.S. Census Bureau, TIGER/Line cartographic boundaries 2024", "Public domain", "tiger_cb_tracts_ca_2024"),
    "gtfs": ("BART, Caltrain, SFMTA Muni and VTA GTFS schedules; weekday 2026-12-09", "Agency open-data terms (SFMTA license agreement)", "gtfs_bart"),
    "sfpd": ("DataSF / SFPD Police Department Incident Reports 2018-present, 2025-12-01..2026-11-30", "ODC PDDL (DataSF)", "datasf_sfpd_incidents_12mo_by_nhood"),
    "trees": ("DataSF Street Tree List", "ODC PDDL (DataSF)", "datasf_street_trees"),
    "neighborhoods": ("DataSF Analysis Neighborhoods", "ODC PDDL (DataSF)", "datasf_analysis_neighborhoods"),
    "osm": ("OpenStreetMap contributors via Overpass API", "ODbL 1.0", "osm_culture"),
    "terrain": ("AWS Terrain Tiles (Mapzen terrarium; USGS 3DEP in the US)", "Public domain / attribution", None),
    "nyc": ("NYC Open Data, Borough Boundaries", "NYC Open Data terms", "nyc_borough_boundaries"),
    "curated": ("Owner's 'Road to SF' notes, geocoded via OpenStreetMap / Photon", "Owner", None),
    "zumper": ("Zumper rent research pages, hand-read by the owner", "Quoted with attribution, not scraped", None),
    "derived": ("Computed by the way2bay pipeline from the sources above", "-", None),
    "hud": ("HUD Small Area Fair Market Rents FY2027 (by ZIP)", "Public domain", "hud_safmr_fy2027"),
    "lodes": ("Census LEHD LODES8 Workplace Area Characteristics 2023", "Public domain", "lodes8_ca_wac_2023"),
    "zcta": ("Census ZIP Code Tabulation Areas 2020 (cartographic)", "Public domain", "tiger_cb_zcta_2020"),
    "wikidata": ("Wikidata (notability = Wikipedia language editions)", "CC0", "wikidata_entities"),
    "wikipedia": ("Wikipedia page summaries", "CC BY-SA 4.0 (attribution + link)", "wikipedia_summaries"),
    "gbfs": ("Bay Wheels station feed (GBFS 2.3, Lyft)", "Bay Wheels data license (attribution)", "gbfs_baywheels_stations"),
    "mobility_notes": ("Operator and regulator pages, read 2026-12-03 (see each note)", "Quoted with links", None),
    "cpuc": ("California PUC, AV pilot quarterly data Q3 2026 (Zoox driverless trips)", "Public record", None),
    "worldcover": ("ESA WorldCover 2021 v200, 10 m land cover", "CC BY 4.0", "esa_worldcover_2021_N36W123"),
}


def sources(manifest):
    out = {}
    for k, (label, lic, mkey) in SOURCE_INFO.items():
        m = manifest.get(mkey or "", {})
        out[k] = {"label": label, "license": lic, "url": m.get("url"), "retrieved": (m.get("retrieved_utc") or "")[:10] or None}
    return out


SNAPSHOT_RENTS = {
    "source": "Zumper research pages, hand-read by the owner",
    "as_of": "2026-11-28 listing medians; research pages updated 2026-12-03",
    "caveat": "Asking-rent medians move with listings; use them as a band, not a quote.",
    "rows": [
        {"place": "San Francisco (citywide)", "studio": "$2,882-$3,069", "all_beds": 4549, "note": "$2,882 research-page studio snapshot; $3,069 November monthly series."},
        {"place": "The Mission", "studio": 2477, "note": "Among the lower studio medians in the city, on the sunny, busy side."},
        {"place": "Nob Hill", "studio": 2932, "note": "Close to the November citywide studio range, on the hills above downtown."},
        {"place": "SoMa", "studio": 3537, "note": "Newer buildings near offices and Caltrain; a studio premium."},
        {"place": "Pacific Heights", "studio": 3661, "note": "Among the higher neighborhood studio medians."},
        {"place": "Mission Dolores", "studio": 2995, "note": "Studio average on Zumper's neighborhood research page."},
        {"place": "San Mateo", "studio": 2450, "all_beds": 3573, "note": "On Caltrain, often cheaper than Palo Alto."},
        {"place": "Daly City", "all_beds": 2695, "note": "No studio median published (19 listings). Lowest all-beds median here."},
        {"place": "Mountain View", "studio": 2830, "all_beds": 4033, "note": "South of Palo Alto, close to Google."},
        {"place": "Palo Alto", "studio": 3125, "all_beds": 4595, "note": "Next to Stanford; highest all-beds median in this set."},
        {"place": "Berkeley", "studio": 1931, "all_beds": 2695, "note": "Lower than the peninsula core, direct BART to SF."},
    ],
}

TRIP_REFERENCE = [
    {"from": "SF Caltrain (4th and King)", "to": "Palo Alto / Stanford", "how": "Caltrain", "published": "45-75 min",
     "station": "caltrain:san_francisco", "target": "stanford"},
    {"from": "Embarcadero BART", "to": "Downtown Berkeley", "how": "BART, direct", "published": "22-25 min",
     "station": "bart:EMBR", "target": "berkeley"},
    {"from": "San Mateo", "to": "Palo Alto", "how": "Caltrain", "published": "shorter than from SF",
     "station": "caltrain:san_mateo", "target": "stanford"},
    {"from": "Redwood City", "to": "Palo Alto", "how": "Caltrain", "published": "shorter than from SF",
     "station": "caltrain:redwood_city", "target": "stanford"},
    {"from": "Daly City BART", "to": "Palo Alto", "how": "BART + Caltrain at Millbrae", "published": "-",
     "station": "bart:DALY", "target": "stanford"},
    {"from": "Downtown Berkeley", "to": "Stanford", "how": "BART + Caltrain", "published": "longer cross-Bay trip",
     "station": "bart:DBRK", "target": "stanford"},
]


if __name__ == "__main__":
    main()
