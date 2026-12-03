"""Robotaxi trips from regulator data: Zoox driverless trip records, CPUC quarterly report Q3 2026.

Source: data/raw/av/cpuc_av_pilot_2026q3.zip (see data/raw/av/README.md). One row per trip with
pickup / drop-off census tract. About 30% of rows are fully REDACTED and dropped. No operator
publishes a service-area boundary, so this is the only official geography available.
Outputs: data/interim/tract_av.csv (zoox_pickups, zoox_dropoffs per tract),
         site/data/av_flows.geojson (top tract-to-tract flows), data/interim/av_summary.json
"""
from __future__ import annotations

import io
import json
import zipfile

import pandas as pd
import geopandas as gpd

from common import INTERIM, RAW, SITE_DATA

TOP_FLOWS = 60


def main():
    z = zipfile.ZipFile(RAW / "av" / "cpuc_av_pilot_2026q3.zip")
    name = [n for n in z.namelist() if "Zoox" in n and "Driverless" in n and "Trip-Level" in n][0]
    df = pd.read_csv(io.BytesIO(z.read(name)), dtype=str, usecols=["PickUpTract", "DropOffTract", "TripFulfilled", "FaredRide"])
    n_all = len(df)
    df = df[(df.PickUpTract != "REDACTED") & df.PickUpTract.notna()].copy()
    df["pu"] = df.PickUpTract.str.replace(r"\.0$", "", regex=True).str.zfill(11)
    df["do"] = df.DropOffTract.str.replace(r"\.0$", "", regex=True).str.zfill(11)
    tr = gpd.read_file(INTERIM / "tracts.gpkg", ignore_geometry=True)[["GEOID", "NAMELSAD", "county", "rep_lon", "rep_lat"]]
    t2n = pd.read_csv(INTERIM / "sf_tract_to_neighborhood.csv", dtype={"GEOID": str}).set_index("GEOID")["neighborhood"]
    known = set(tr.GEOID)
    pu = df.groupby("pu").size().rename("zoox_pickups")
    do = df.groupby("do").size().rename("zoox_dropoffs")
    out = pd.concat([pu, do], axis=1).fillna(0).astype(int)
    out.index.name = "GEOID"
    out = out[out.index.isin(known)]
    out.to_csv(INTERIM / "tract_av.csv")
    od = df[df.pu.isin(known) & df["do"].isin(known) & (df.pu != df["do"])].groupby(["pu", "do"]).size().sort_values(ascending=False)
    pos = tr.set_index("GEOID")
    feats = []
    for (a, b), n in od.head(TOP_FLOWS).items():
        na, nb = t2n.get(a, pos.loc[a, "NAMELSAD"]), t2n.get(b, pos.loc[b, "NAMELSAD"])
        feats.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": [
            [round(pos.loc[a, "rep_lon"], 5), round(pos.loc[a, "rep_lat"], 5)], [round(pos.loc[b, "rep_lon"], 5), round(pos.loc[b, "rep_lat"], 5)]]},
            "properties": {"from": a, "to": b, "from_name": na, "to_name": nb, "trips": int(n)}})
    (SITE_DATA / "av_flows.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
    top_nb = pd.Series({g: t2n.get(g) for g in pu.index}).dropna()
    by_nb = pu[pu.index.isin(top_nb.index)].groupby(top_nb).sum().sort_values(ascending=False)
    summary = {"operator": "Zoox", "period": "2026-07-01..2026-09-30", "rows": n_all, "usable": len(df),
               "redacted_share": round(1 - len(df) / n_all, 3), "tracts_with_pickups": int((out.zoox_pickups > 0).sum()),
               "top_pickup_neighborhoods": {k: int(v) for k, v in by_nb.head(5).items()},
               "summary": (f"Zoox filed {n_all:,} driverless trips for Jul–Sep 2026 with the CPUC; {len(df):,} have a pickup tract "
                           f"({1 - len(df) / n_all:.0%} redacted). Most pickups: " + ", ".join(by_nb.head(3).index) + ".")}
    (INTERIM / "av_summary.json").write_text(json.dumps(summary, indent=1))
    print("  " + summary["summary"])
    print(f"  flows: {len(feats)} (top {feats[0]['properties']['from_name']} → {feats[0]['properties']['to_name']}: {feats[0]['properties']['trips']})")


if __name__ == "__main__":
    main()
