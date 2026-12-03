"""ACS 2020-2024 5-year tract metrics + 2024 cartographic tract geometry -> data/interim/tracts.gpkg

Column meanings were checked against ACS20245YR_Table_Shells.txt (2026-12-03).
ACS sentinels: negative estimates mean "not available"; a median whose MOE is -333333333 is
top- or bottom-coded (e.g. rent reported as 3501 means "$3,501 or more").
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import geopandas as gpd

from common import BAY_COUNTIES, INTERIM, RAW

ACS = RAW / "census"
UTM = 26910  # NAD83 / UTM 10N, metres, good across the Bay Area


def read_table(table: str) -> pd.DataFrame:
    df = pd.read_csv(ACS / f"acs5y2024_{table}_bay_tracts.psv", sep="|", dtype=str)
    df["GEOID"] = df["GEO_ID"].str[-11:]
    df = df.set_index("GEOID").drop(columns="GEO_ID")
    return df.apply(pd.to_numeric, errors="coerce")


def est(df: pd.DataFrame, table: str, line: int) -> pd.Series:
    s = df[f"{table.upper()}_E{line:03d}"].astype(float)
    return s.where(s >= 0)


def median_with_flag(df, table, line):
    e = df[f"{table.upper()}_E{line:03d}"].astype(float)
    m = df[f"{table.upper()}_M{line:03d}"].astype(float)
    capped = (m == -333333333) & (e >= 0)
    return e.where(e >= 0), capped, m.where(m >= 0)


def main() -> gpd.GeoDataFrame:
    t = {k: read_table(k) for k in ["b01001", "b01002", "b01003", "b03002", "b05012", "b08301",
                                     "b15003", "b19013", "b25003", "b25031", "b25064"]}
    out = pd.DataFrame(index=t["b01003"].index)
    out["pop"] = est(t["b01003"], "b01003", 1)
    out["median_age"] = est(t["b01002"], "b01002", 1)
    a = t["b01001"]
    out["pct_25_34"] = (est(a, "b01001", 11) + est(a, "b01001", 12) + est(a, "b01001", 35)
                        + est(a, "b01001", 36)) / est(a, "b01001", 1)

    r = t["b03002"]
    groups = {
        "hispanic": est(r, "b03002", 12),
        "white": est(r, "b03002", 3),
        "black": est(r, "b03002", 4),
        "asian": est(r, "b03002", 6),
        "aian_nhpi": est(r, "b03002", 5) + est(r, "b03002", 7),
        "other": est(r, "b03002", 8),
        "two_plus": est(r, "b03002", 9),
    }
    tot = est(r, "b03002", 1)
    for g, v in groups.items():
        out[f"n_{g}"] = v
    shares = pd.DataFrame({g: v / tot for g, v in groups.items()})
    out["diversity"] = 1 - (shares ** 2).sum(axis=1, min_count=1)
    has = shares.notna().any(axis=1) & (tot > 0)
    out["largest_group"] = None
    out.loc[has, "largest_group"] = shares[has].idxmax(axis=1)
    out.loc[~has, "diversity"] = np.nan
    out["n_race_total"] = tot

    n = t["b05012"]
    out["n_nativity_total"] = est(n, "b05012", 1)
    out["n_foreign_born"] = est(n, "b05012", 3)
    out["pct_foreign_born"] = out["n_foreign_born"] / out["n_nativity_total"]

    w = t["b08301"]
    workers = est(w, "b08301", 1)
    out["n_workers"] = workers
    out["pct_transit"] = est(w, "b08301", 10) / workers
    out["pct_bike"] = est(w, "b08301", 18) / workers
    out["pct_walk"] = est(w, "b08301", 19) / workers
    out["pct_wfh"] = est(w, "b08301", 21) / workers

    e = t["b15003"]
    adults = est(e, "b15003", 1)
    out["pct_bachelors_plus"] = sum(est(e, "b15003", i) for i in (22, 23, 24, 25)) / adults
    out["pct_grad_degree"] = sum(est(e, "b15003", i) for i in (23, 24, 25)) / adults

    out["income_median"], out["income_capped"], out["income_moe"] = median_with_flag(
        t["b19013"], "b19013", 1)

    h = t["b25003"]
    out["n_households"] = est(h, "b25003", 1)
    out["n_renter_hh"] = est(h, "b25003", 3)
    out["pct_renter"] = out["n_renter_hh"] / out["n_households"]

    out["rent_median"], out["rent_capped"], out["rent_moe"] = median_with_flag(
        t["b25064"], "b25064", 1)
    out["rent_studio"], out["rent_studio_capped"], out["rent_studio_moe"] = median_with_flag(
        t["b25031"], "b25031", 2)
    out["rent_1br"], out["rent_1br_capped"], out["rent_1br_moe"] = median_with_flag(
        t["b25031"], "b25031", 3)

    # Geometry: 2024 cartographic boundary tracts (same vintage as ACS 2020-2024 tables).
    g = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2024_06_tract_500k.zip'}")
    g = g[g["COUNTYFP"].isin(BAY_COUNTIES)].copy()
    g["county"] = g["COUNTYFP"].map(BAY_COUNTIES)
    g = g[["GEOID", "NAMELSAD", "COUNTYFP", "county", "ALAND", "AWATER", "geometry"]]
    g = g.merge(out, left_on="GEOID", right_index=True, how="left")
    g["land_km2"] = g["ALAND"] / 1e6
    g["pop_density"] = g["pop"] / g["land_km2"].where(g["land_km2"] > 0)
    # Representative point (always inside the polygon), used for walk and transit distances.
    gu = g.to_crs(UTM)
    rp = gu.representative_point()
    g["rep_x"], g["rep_y"] = rp.x.values, rp.y.values
    rp_ll = gpd.GeoSeries(rp, crs=UTM).to_crs(4326)
    g["rep_lon"], g["rep_lat"] = rp_ll.x.round(6).values, rp_ll.y.round(6).values

    missing = g["pop"].isna().sum()
    print(f"tracts: {len(g)} geometries, {len(out)} ACS rows, {missing} without ACS pop")
    print(f"  rent top-coded ($3,501+): {int(g['rent_capped'].sum())} tracts; "
          f"rent missing: {int(g['rent_median'].isna().sum())}")
    g.to_file(INTERIM / "tracts.gpkg", driver="GPKG")
    return g


if __name__ == "__main__":
    main()
