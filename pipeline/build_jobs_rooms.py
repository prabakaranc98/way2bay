"""v1: jobs per tract (LEHD LODES 2023) and studio / 1BR rents (HUD FY2027 Small Area FMRs).

tech jobs = CNS09 (Information) + CNS12 (Professional, Scientific, and Technical Services).
HUD SAFMR = 40th-percentile gross rent for recent movers, by ZIP; closer to what a newcomer
pays than ACS medians (all renters), but still below many listing medians.
Outputs: data/interim/tract_jobs.csv, site/data/rooms.geojson, data/interim/rooms_cities.json
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import geopandas as gpd
import shapely

from common import BAY_COUNTIES, INTERIM, RAW, SITE_DATA

UTM = 26910
TARGET_CITIES = ["San Francisco", "Berkeley", "Oakland", "Daly City", "San Mateo", "Redwood City",
                 "Palo Alto", "Mountain View", "Los Altos", "Los Gatos"]


def jobs():
    w = pd.read_csv(RAW / "lodes" / "ca_wac_S000_JT00_2023.csv.gz", dtype={"w_geocode": str})
    w["tract"] = w["w_geocode"].str[:11]
    w = w[w["tract"].str[2:5].isin(BAY_COUNTIES)]
    g = w.groupby("tract").agg(jobs_total=("C000", "sum"), jobs_info=("CNS09", "sum"), jobs_prof=("CNS12", "sum"),
                               jobs_finance=("CNS10", "sum"), jobs_edu=("CNS15", "sum"), jobs_health=("CNS16", "sum"),
                               jobs_arts=("CNS17", "sum"), jobs_food=("CNS18", "sum"))
    g["jobs_tech"] = g["jobs_info"] + g["jobs_prof"]
    g.index.name = "GEOID"
    g.to_csv(INTERIM / "tract_jobs.csv")
    print(f"  LODES: {len(g)} Bay tracts with jobs; total {int(g.jobs_total.sum()):,}, tech {int(g.jobs_tech.sum()):,}")


def rooms():
    h = pd.read_excel(RAW / "hud" / "FY27_safmrs.xlsx")
    h.columns = [c.replace("\n", " ").strip() for c in h.columns]
    h = h.rename(columns={"ZIP Code": "zip", "HUD Fair Market Rent Area Name": "hud_area", "SAFMR 0BR": "hud_0br",
                          "SAFMR 1BR": "hud_1br", "SAFMR 2BR": "hud_2br"})
    h["zip"] = h["zip"].astype(str).str.zfill(5)
    h = h.drop_duplicates("zip")[["zip", "hud_area", "hud_0br", "hud_1br", "hud_2br"]]
    z = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2020_us_zcta520_500k.zip'}", bbox=(-123.6, 36.85, -121.2, 38.9))
    z = z.rename(columns={"ZCTA5CE20": "zip"})[["zip", "geometry"]].to_crs(4326)
    co = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2024_us_county_500k.zip'}")
    bay = shapely.union_all(co[(co.STATEFP == "06") & co.COUNTYFP.isin(BAY_COUNTIES)].to_crs(4326).geometry.values)
    rp = z.to_crs(UTM).representative_point().to_crs(4326)
    z = z[shapely.contains_xy(bay, rp.x.values, rp.y.values)].copy()
    rp = z.to_crs(UTM).representative_point().to_crs(4326)
    z["lon"], z["lat"] = rp.x.round(6).values, rp.y.round(6).values
    plc = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2024_06_place_500k.zip'}").to_crs(4326)[["NAME", "geometry"]]
    pts = gpd.GeoDataFrame(z[["zip"]], geometry=gpd.points_from_xy(z.lon, z.lat), crs=4326)
    city = gpd.sjoin(pts, plc, predicate="within").drop_duplicates("zip").set_index("zip")["NAME"]
    z["city"] = z["zip"].map(city)
    z = z.merge(h, on="zip", how="left")
    z["geometry"] = z.geometry.simplify(0.0004, preserve_topology=True)
    feats = []
    for r in z.itertuples():
        props = {"zip": r.zip, "city": r.city if isinstance(r.city, str) else None, "hud_area": r.hud_area if isinstance(r.hud_area, str) else None,
                 "hud_0br": None if pd.isna(r.hud_0br) else int(r.hud_0br), "hud_1br": None if pd.isna(r.hud_1br) else int(r.hud_1br),
                 "hud_2br": None if pd.isna(r.hud_2br) else int(r.hud_2br), "lon": r.lon, "lat": r.lat}
        feats.append({"type": "Feature", "geometry": json.loads(shapely.to_geojson(shapely.set_precision(r.geometry, 0.00001))),
                      "properties": {k: v for k, v in props.items() if v is not None}})
    (SITE_DATA / "rooms.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
    # target-city table: HUD median over the city's ZIPs; ACS renter-weighted mean of tract medians
    tr = gpd.read_file(INTERIM / "tracts.gpkg", ignore_geometry=True)
    trp = gpd.GeoDataFrame(tr[["GEOID"]], geometry=gpd.points_from_xy(tr.rep_lon, tr.rep_lat), crs=4326)
    tcity = gpd.sjoin(trp, plc, predicate="within").drop_duplicates("GEOID").set_index("GEOID")["NAME"]
    tr["city"] = tr["GEOID"].map(tcity)
    rows = []
    for c in TARGET_CITIES:
        zc = z[z.city == c]
        tc = tr[tr.city == c]

        def wavg(col):
            m = tc[col].notna() & (tc["n_renter_hh"] > 0)
            return round(float(np.average(tc.loc[m, col], weights=tc.loc[m, "n_renter_hh"]))) if m.any() else None
        rows.append({"city": c, "zips": sorted(zc.zip.tolist()),
                     "hud_0br": None if zc.hud_0br.dropna().empty else float(zc.hud_0br.median()),
                     "hud_1br": None if zc.hud_1br.dropna().empty else float(zc.hud_1br.median()),
                     "hud_0br_range": [int(zc.hud_0br.min()), int(zc.hud_0br.max())] if zc.hud_0br.notna().any() else None,
                     "acs_studio": wavg("rent_studio"), "acs_1br": wavg("rent_1br"),
                     "acs_studio_tracts": int(tc.rent_studio.notna().sum()), "acs_tracts": len(tc)})
    (INTERIM / "rooms_cities.json").write_text(json.dumps(rows, indent=1))
    print(f"  rooms: {len(feats)} Bay ZIPs; target cities:")
    for r in rows:
        print(f"    {r['city']:14s} HUD studio {r['hud_0br']}  1BR {r['hud_1br']}  ACS studio {r['acs_studio']}  1BR {r['acs_1br']}  ({len(r['zips'])} ZIPs)")


if __name__ == "__main__":
    jobs()
    rooms()
