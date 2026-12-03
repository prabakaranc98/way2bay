"""San Francisco neighborhood profiles (DataSF Analysis Neighborhoods, 41).

Joins: SFPD incidents (12 months to 2026-11-30), street trees, terrain, and ACS tract metrics
aggregated to neighborhoods (tracts assigned by representative point).
Output: data/interim/sf_neighborhoods.gpkg (OSM liveliness is added in build_site_data.py)
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import geopandas as gpd

from common import INTERIM, RAW

UTM = 26910
VIOLENT = {"Assault", "Robbery", "Homicide", "Rape", "Sex Offense", "Human Trafficking (A), Commercial Sex Acts",
           "Human Trafficking, Commercial Sex Acts", "Human Trafficking (B), Involuntary Servitude"}
PROPERTY = {"Larceny Theft", "Burglary", "Motor Vehicle Theft", "Motor Vehicle Theft?", "Malicious Mischief",
            "Vandalism", "Stolen Property", "Arson"}
DRUG = {"Drug Offense", "Drug Violation"}
CAR_BREAKIN = {"Larceny - From Vehicle", "Theft From Vehicle"}


def main():
    nb = gpd.read_file(RAW / "sf" / "analysis_neighborhoods.geojson").rename(columns={"nhood": "neighborhood"})
    nb = nb.to_crs(4326)
    nbu = nb.to_crs(UTM)
    nb["area_km2"] = (nbu.area / 1e6).round(3)

    # --- SFPD
    tot = pd.DataFrame(json.load(open(RAW / "sf" / "sfpd_incidents_2025-12_2026-11_by_nhood.json")))
    tot = tot.dropna(subset=["analysis_neighborhood"]).rename(columns={"analysis_neighborhood": "neighborhood"})
    tot["incidents"] = tot["n"].astype(int)
    agg = pd.DataFrame(json.load(open(RAW / "sf" / "sfpd_incidents_2025-12_2026-11_agg.json")))
    agg = agg.dropna(subset=["analysis_neighborhood"]).rename(columns={"analysis_neighborhood": "neighborhood"})
    agg["n"] = agg["n"].astype(int)
    agg["hh"] = agg["hh"].astype(int)
    agg["night"] = (agg["hh"] >= 20) | (agg["hh"] < 6)
    g = agg.groupby("neighborhood")
    sub = pd.DataFrame({
        "violent": g.apply(lambda d: d.loc[d.incident_category.isin(VIOLENT), "n"].sum(), include_groups=False),
        "property": g.apply(lambda d: d.loc[d.incident_category.isin(PROPERTY), "n"].sum(), include_groups=False),
        "drug": g.apply(lambda d: d.loc[d.incident_category.isin(DRUG), "n"].sum(), include_groups=False),
        "car_breakins": g.apply(lambda d: d.loc[d.incident_subcategory.isin(CAR_BREAKIN), "n"].sum(), include_groups=False),
        "car_breakins_larceny_from_vehicle": g.apply(lambda d: d.loc[d.incident_subcategory == "Larceny - From Vehicle", "n"].sum(), include_groups=False),
        "night_share": g.apply(lambda d: d.loc[d.night, "n"].sum() / d["n"].sum(), include_groups=False),
    }).reset_index()
    nb = nb.merge(tot[["neighborhood", "incidents"]], on="neighborhood", how="left").merge(sub, on="neighborhood", how="left")
    for c in ["incidents", "violent", "property", "drug", "car_breakins"]:
        nb[f"{c}_per_km2"] = (nb[c] / nb["area_km2"]).round(1)
    nb["night_share"] = nb["night_share"].round(3)

    # --- Street trees
    trees = pd.DataFrame(json.load(open(RAW / "sf" / "street_trees_points.json"))).astype(float)
    tg = gpd.GeoDataFrame(geometry=gpd.points_from_xy(trees.longitude, trees.latitude), crs=4326)
    tj = gpd.sjoin(tg, nb[["neighborhood", "geometry"]], predicate="within")
    nb = nb.merge(tj.groupby("neighborhood").size().rename("street_trees").reset_index(), on="neighborhood", how="left")
    nb["trees_per_km2"] = (nb["street_trees"] / nb["area_km2"]).round(0)

    # --- Terrain
    nb = nb.merge(pd.read_csv(INTERIM / "terrain_sf_neighborhoods.csv"), on="neighborhood", how="left")

    # --- ACS tracts -> neighborhoods (representative point)
    tr = gpd.read_file(INTERIM / "tracts.gpkg")
    tr = tr[tr["county"] == "San Francisco"].copy()
    tt = pd.read_csv(INTERIM / "tract_transit.csv", dtype={"GEOID": str})
    tr = tr.merge(tt, on="GEOID", how="left")
    pts = gpd.GeoDataFrame(tr.drop(columns="geometry"), geometry=gpd.points_from_xy(tr.rep_lon, tr.rep_lat), crs=4326)
    pj = gpd.sjoin(pts, nb[["neighborhood", "geometry"]], predicate="within")
    tract_nb = pj[["GEOID", "neighborhood"]]
    tract_nb.to_csv(INTERIM / "sf_tract_to_neighborhood.csv", index=False)

    def wmean(d, col, w):
        m = d[col].notna() & d[w].notna() & (d[w] > 0)
        return np.average(d.loc[m, col], weights=d.loc[m, w]) if m.any() else np.nan

    def rnd(x, k=None):
        return None if x is None or (isinstance(x, float) and np.isnan(x)) else (round(x) if k is None else round(x, k))

    rows = []
    for name, d in pj.groupby("neighborhood"):
        groups = ["hispanic", "white", "black", "asian", "aian_nhpi", "other", "two_plus"]
        cnt = np.array([d[f"n_{k}"].sum() for k in groups], dtype=float)
        p = cnt / cnt.sum() if cnt.sum() > 0 else np.full(len(groups), np.nan)
        workers = d["n_workers"]
        rows.append({
            "neighborhood": name,
            "n_tracts": len(d),
            "pop": d["pop"].sum(),
            "n_households": d["n_households"].sum(),
            "n_renter_hh": d["n_renter_hh"].sum(),
            "rent_median_wavg": rnd(wmean(d, "rent_median", "n_renter_hh")),
            "rent_capped_tracts": int(d["rent_capped"].sum()),
            "income_median_wavg": rnd(wmean(d, "income_median", "n_households")),
            "median_age_wavg": rnd(wmean(d, "median_age", "pop"), 1),
            "pct_25_34": rnd(wmean(d, "pct_25_34", "pop"), 3),
            "diversity": round(float(1 - (p ** 2).sum()), 3),
            "largest_group": groups[int(np.nanargmax(p))] if cnt.sum() > 0 else None,
            "pct_foreign_born": round(d["n_foreign_born"].sum() / d["n_nativity_total"].sum(), 3),
            "pct_transit": round((d["pct_transit"] * workers).sum() / workers.sum(), 3),
            "pct_bike": round((d["pct_bike"] * workers).sum() / workers.sum(), 3),
            "pct_walk": round((d["pct_walk"] * workers).sum() / workers.sum(), 3),
            "pct_wfh": round((d["pct_wfh"] * workers).sum() / workers.sum(), 3),
            "pct_bachelors_plus": rnd(wmean(d, "pct_bachelors_plus", "pop"), 3),
            "pct_renter": round(d["n_renter_hh"].sum() / d["n_households"].sum(), 3),
            **{f"min_{t}": rnd(wmean(d, f"min_{t}", "pop"), 1) for t in ["stanford", "berkeley", "fidi", "mtv"]},
            **{f"best_{t}": rnd(wmean(d, f"best_{t}", "pop"), 1) for t in ["stanford", "berkeley", "fidi", "mtv"]},
        })
    acs = pd.DataFrame(rows)
    nb = nb.merge(acs, on="neighborhood", how="left")
    nb["pop_density"] = (nb["pop"] / nb["area_km2"]).round(0)
    nb.to_file(INTERIM / "sf_neighborhoods.gpkg", driver="GPKG")
    print(nb[["neighborhood", "incidents_per_km2", "car_breakins", "rent_median_wavg", "diversity",
              "min_stanford", "min_berkeley", "trees_per_km2"]].sort_values("incidents_per_km2", ascending=False).head(12).to_string())
    print("neighborhoods without ACS:", nb["pop"].isna().sum())


if __name__ == "__main__":
    main()
