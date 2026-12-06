"""v3 enrich step (definitions frozen in eval/questions_v3.yaml). Runs after build_site_data, build_living
and build_hazards, and adds to the site files in place:

- tracts:        pct_liq_high, pct_fill, pct_tsunami, fault_km (build_hazards), year_built_median,
                 pct_pre1940 (ACS B25035, B25034), walk15 (0-8 everyday categories within 15 walk minutes)
- neighborhoods: the same, aggregated from tracts (population-weighted) or overlaid directly (hazards)
- stations:      tph_am (trains per hour, 8-10 am), first_dep, last_dep (scheduled, service day 2026-12-09)
- meta.json:     field docs for all of the above
- cities.json:   city values and Bay percentiles for side-by-side comparison
"""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

from common import INTERIM, RAW, SITE_DATA

ACS = RAW / "census"
WALK15_M = 15 * 80 / 1.3  # 923 m straight line = 15 walk minutes in the v0 walk model
CATS15 = ["grocery", "pharmacy", "laundry", "gym", "restaurant", "cafe", "library", "park"]
FIELDS_V3 = {
    "pct_liq_high": {"label": "Ground with high liquefaction susceptibility", "fmt": "pct", "src": "usgs_liq", "better": "low", "group": "Ground",
                     "note": "Share of land mapped high or very high (USGS OFR 2006-1037; OFR 00-444 where the 2006 map has no coverage). Susceptibility, not a prediction: the building matters more than the ground."},
    "pct_fill": {"label": "Built on artificial fill", "fmt": "pct", "src": "usgs_liq", "better": "low", "group": "Ground",
                 "note": "Share of land on artificial fill, including fill over Bay mud (units af, afem, afbm)."},
    "pct_tsunami": {"label": "Area in a tsunami hazard zone", "fmt": "pct", "src": "cgs", "better": "low", "group": "Ground",
                    "note": "California Geological Survey tsunami hazard area (evacuation planning)."},
    "fault_km": {"label": "Distance to nearest mapped active fault", "fmt": "num", "src": "cgs", "group": "Ground",
                 "note": "Straight line from the area's centre to the nearest Alquist-Priolo fault trace, km."},
    "year_built_median": {"label": "Median year built", "fmt": "year", "src": "acs", "group": "Homes",
                          "note": "ACS B25035. The Census codes 'built 1939 or earlier' as 1938; shown as 1939 or earlier."},
    "pct_pre1940": {"label": "Homes built before 1940", "fmt": "pct", "src": "acs", "group": "Homes", "note": "ACS B25034."},
    "walk15": {"label": "Everyday life within 15 minutes (of 8)", "fmt": "int", "src": "derived", "better": "high", "group": "Everyday",
               "note": "How many of grocery, pharmacy, laundry, gym, restaurant, café, library and park have a named place within a 15-minute walk (923 m straight line)."},
    "tph_am": {"label": "Trains per hour, 8-10 am", "fmt": "num", "src": "gtfs", "better": "high", "group": "Transit"},
    "first_dep": {"label": "First train", "fmt": "text", "src": "gtfs", "group": "Transit"},
    "last_dep": {"label": "Last train", "fmt": "text", "src": "gtfs", "group": "Transit"},
}


def acs(table):
    df = pd.read_csv(ACS / f"acs5y2024_{table}_bay_tracts.psv", sep="|", dtype=str)
    df["GEOID"] = df["GEO_ID"].str[-11:]
    return df.set_index("GEOID")


def num(s):
    v = pd.to_numeric(s, errors="coerce")
    return v.where(v >= 0)


def hav(lon1, lat1, lon2, lat2):
    r = math.pi / 180
    a = np.sin((lat2 - lat1) * r / 2) ** 2 + np.cos(lat1 * r) * np.cos(lat2 * r) * np.sin((lon2 - lon1) * r / 2) ** 2
    return 2 * 6371008.8 * np.arcsin(np.sqrt(a))


def walk15(tr, places, living):
    pts = {c: np.empty((0, 2)) for c in CATS15}
    named = lambda p: p.get("name") and not p.get("unnamed")  # unnamed OSM places carry a generic label ("Library") and the flag
    for f in living:
        p = f["properties"]
        if p["cat"] in pts:
            pts[p["cat"]] = np.vstack([pts[p["cat"]], f["geometry"]["coordinates"]])
    for f in places:
        p = f["properties"]
        if p.get("cat") in ("cafe", "library", "park") and named(p):
            pts[p["cat"]] = np.vstack([pts[p["cat"]], f["geometry"]["coordinates"]])
    score, missing = [], []
    for lon, lat in zip(tr["lon"], tr["lat"]):
        have = [c for c in CATS15 if len(pts[c]) and hav(lon, lat, pts[c][:, 0], pts[c][:, 1]).min() <= WALK15_M]
        score.append(len(have)); missing.append(",".join(c for c in CATS15 if c not in have))
    return score, missing


def fmt_time(s):
    s = int(s)
    return f"{(s // 3600) % 24:02d}:{(s % 3600) // 60:02d}"


def station_frequency():
    from build_transit import load_feed
    out = {}
    for feed in ("bart", "caltrain"):
        z, st, trips, routes, stt = load_feed(feed)
        sid = dict(zip(st["key"], st["station_id"]))
        stt = stt.copy()
        last_seq = stt.groupby("trip")["seq"].transform("max")
        dep = stt[stt["seq"] < last_seq]  # a train leaves the station (not its final stop)
        dep = dep.assign(station=feed + ":" + dep["key"].map(sid))
        for s, g in dep.groupby("station"):
            d = g["dep"].to_numpy()
            out[s] = {"tph_am": round(((d >= 8 * 3600) & (d < 10 * 3600)).sum() / 2, 1), "first_dep": fmt_time(d.min()), "last_dep": fmt_time(d.max()),
                      "last_dep_s": int(d.max())}
    return out


def main():
    load = lambda f: json.loads((SITE_DATA / f).read_text())
    T, N, S, P, L, M = (load(f) for f in ("tracts.geojson", "neighborhoods.geojson", "stations.geojson", "places.geojson", "living.geojson", "meta.json"))
    tr = pd.DataFrame([f["properties"] for f in T["features"]])
    tr = tr.drop(columns=[c for c in ("pct_liq_high", "pct_fill", "pct_tsunami", "fault_km", "year_built_median", "pct_pre1940", "walk15", "walk15_missing") if c in tr])  # idempotent re-runs

    # building age (ACS)
    b35, b34 = acs("b25035"), acs("b25034")
    yb = num(b35["B25035_E001"]).rename("year_built_median")
    pre = (num(b34["B25034_E011"]) / num(b34["B25034_E001"]).replace(0, np.nan)).rename("pct_pre1940")
    tr = tr.merge(yb, left_on="id", right_index=True, how="left").merge(pre, left_on="id", right_index=True, how="left")
    # hazards
    hz = pd.read_csv(INTERIM / "tract_hazards.csv", dtype={"GEOID": str}).rename(columns={"GEOID": "id"})
    tr = tr.drop(columns=[c for c in hz.columns if c != "id" and c in tr], errors="ignore").merge(hz, on="id", how="left")
    # 15-minute score
    tr["walk15"], tr["walk15_missing"] = walk15(tr, P["features"], L["features"])

    add = ["pct_liq_high", "pct_fill", "pct_tsunami", "fault_km", "year_built_median", "pct_pre1940", "walk15", "walk15_missing"]
    by = tr.set_index("id")
    for f in T["features"]:
        p, r = f["properties"], by.loc[f["properties"]["id"]]
        for k in add:
            v = r[k]
            p[k] = None if (isinstance(v, float) and math.isnan(v)) else (int(v) if k in ("walk15", "year_built_median") else round(float(v), 3) if isinstance(v, (float, np.floating)) else v)
    (SITE_DATA / "tracts.geojson").write_text(json.dumps(T, separators=(",", ":")))

    # neighborhoods: hazards overlaid directly; the rest population-weighted from tracts
    nh = pd.read_csv(INTERIM / "nb_hazards.csv").set_index("neighborhood")
    sfmap = pd.read_csv(INTERIM / "sf_tract_to_neighborhood.csv", dtype={"GEOID": str})
    key = "GEOID" if "GEOID" in sfmap else sfmap.columns[0]
    nbcol = "neighborhood" if "neighborhood" in sfmap else sfmap.columns[1]
    tw = tr.merge(sfmap[[key, nbcol]].rename(columns={key: "id", nbcol: "nb"}), on="id", how="inner")
    def wmean(g, c):
        g = g.dropna(subset=[c]); w = g["pop"].fillna(0)
        return float((g[c] * w).sum() / w.sum()) if w.sum() > 0 else None
    for f in N["features"]:
        p = f["properties"]; n = p["neighborhood"]; g = tw[tw["nb"] == n]
        for c in ("pct_liq_high", "pct_fill", "pct_tsunami"):
            v = nh.loc[n, c] if n in nh.index else None
            p[c] = None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), 3)
        for c in ("walk15", "pct_pre1940"):
            v = wmean(g, c) if len(g) else None
            p[c] = None if v is None else round(v, 2 if c == "walk15" else 3)
    (SITE_DATA / "neighborhoods.geojson").write_text(json.dumps(N, separators=(",", ":")))

    # stations: frequency and first/last trains
    fq = station_frequency()
    miss = 0
    for f in S["features"]:
        x = fq.get(f["properties"]["id"])
        if x:
            f["properties"].update({k: v for k, v in x.items() if k != "last_dep_s"})
        else:
            miss += 1
    (SITE_DATA / "stations.geojson").write_text(json.dumps(S, separators=(",", ":")))

    # meta: field docs and sources
    M["fields"].update(FIELDS_V3)
    M.setdefault("sources", {})
    M["sources"]["usgs_liq"] = {"label": "USGS Open-File Reports 2006-1037 (Witter et al.) and 00-444 (Knudsen et al.): Quaternary deposits and liquefaction susceptibility; 2000 map used where the 2006 map has no coverage",
                                "url": "https://pubs.usgs.gov/of/2006/1037/", "license": "Public domain", "retrieved": "2026-12-06"}
    M["sources"]["cgs"] = {"label": "California Geological Survey: Alquist-Priolo fault traces, tsunami hazard areas, historic earthquakes M5.5+ (USGS ComCat)",
                           "url": "https://gis.conservation.ca.gov/server/rest/services", "license": "Public (State of California)", "retrieved": "2026-12-06"}
    (SITE_DATA / "meta.json").write_text(json.dumps(M, indent=1, default=lambda o: None))

    # cities: values and Bay percentiles (tracts with population >= 500 are the reference set)
    renters = num(acs("b25003")["B25003_E003"]).rename("renters")
    tr = tr.merge(renters, left_on="id", right_index=True, how="left")
    ref = tr[(tr["pop"] >= 500) & (tr["id"].str[5:7] != "98")]
    rooms = pd.DataFrame([f["properties"] for f in load("rooms.geojson")["features"]])
    W = load("waymo.json"); AI = load("ai_companies.json")["companies"]
    metrics = {"rent_median": "rent", "min_stanford": "min", "min_berkeley": "min", "walk15": "mean", "pct_liq_high": "mean", "pct_fill": "mean",
               "pct_pre1940": "mean", "pop_density": "mean", "pct_foreign_born": "mean", "pct_tree": "mean", "slope_mean_pct": "mean"}
    def pctile(col, v):
        s = ref[col].dropna()
        return None if v is None or not len(s) else round(float((s < v).mean()), 3)
    cities = {}
    for name, g in tr.dropna(subset=["city"]).groupby("city"):
        if name.startswith("Unincorporated") or g["pop"].sum() < 5000:
            continue
        c = {"pop": int(g["pop"].sum()), "county": g["county"].mode().iloc[0], "n_tracts": int(len(g))}
        for col, how in metrics.items():
            if how == "rent":
                h = g.dropna(subset=[col, "renters"]); v = float((h[col] * h["renters"]).sum() / h["renters"].sum()) if h["renters"].sum() > 0 else None
            else:
                v = wmean(g, col)
            c[col] = None if v is None else round(v, 3 if col.startswith("pct") else 1)
        z = rooms[rooms.get("city") == name]["hud_0br"].dropna() if "city" in rooms else pd.Series(dtype=float)
        c["hud_0br"] = float(z.median()) if len(z) else None
        c["year_built_median"] = int(round(np.average(g["year_built_median"].dropna(), weights=g.loc[g["year_built_median"].notna(), "pop"].fillna(0) + 1e-9))) if g["year_built_median"].notna().any() else None
        c["jobs_tech"] = int(g["jobs_tech"].fillna(0).sum())
        c["waymo"] = name in W["cities"]
        c["ai_companies"] = sum(1 for a in AI if a.get("city") == name)
        c["pct"] = {col: pctile(col, c[col]) for col in metrics}
        cities[name] = c
    doc = {"as_of": "2026-12-06", "reference": "Bay tracts with population >= 500 (special-use tracts excluded)",
           "rules": {"shares, minutes, 15-minute score": "population-weighted mean of the city's tracts", "rent_median": "renter-weighted mean of tract medians (ACS B25003 renters)",
                     "hud_0br": "median of the city's ZIPs (HUD FY2027)", "year_built_median": "population-weighted mean of tract medians",
                     "percentile": "share of reference tracts with a lower value"}, "cities": cities}
    (SITE_DATA / "cities.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"  v3: tracts enriched ({tr['walk15'].mean():.2f} mean walk15), stations with frequency {len(S['features']) - miss}/{len(S['features'])}, cities {len(cities)}")
    for n in ("San Francisco", "Oakland", "Berkeley", "Palo Alto"):
        c = cities.get(n, {})
        print(f"    {n}: rent {c.get('rent_median')} hud {c.get('hud_0br')} stanford {c.get('min_stanford')} walk15 {c.get('walk15')} liq {c.get('pct_liq_high')} pre1940 {c.get('pct_pre1940')} yb {c.get('year_built_median')}")


if __name__ == "__main__":
    main()
