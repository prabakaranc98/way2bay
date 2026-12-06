"""Parquet copies of the site's tables, for agents and analysts who speak SQL.

GitHub Pages serves files with HTTP range requests and CORS open (checked 2026-12-06), so DuckDB can
query them in place without downloading whole files:

    SELECT name, km FROM 'https://pracha.me/way2bay/site/data/parquet/getaways.parquet' WHERE trip = 'day' ORDER BY views DESC;

Attributes plus lon/lat only; polygons stay in the GeoJSON files. Writes site/data/parquet/*.parquet.
"""
from __future__ import annotations

import json

import duckdb
import pandas as pd

from common import SITE_DATA

OUT = SITE_DATA / "parquet"


def points(fc):
    rows = []
    for f in fc["features"]:
        p = dict(f["properties"])
        g = f.get("geometry") or {}
        if g.get("type") == "Point":
            p["lon"], p["lat"] = g["coordinates"]
        rows.append(p)
    return rows


def frame(rows):
    df = pd.DataFrame(rows)
    for c in df.columns:  # nested values (lists, dicts) become JSON text so every column has one type
        if df[c].map(lambda v: isinstance(v, (list, dict))).any():
            df[c] = df[c].map(lambda v: json.dumps(v) if isinstance(v, (list, dict)) else v)
        if df[c].dtype == object:
            df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and v != v) else v)
            kinds = {type(v) for v in df[c] if v is not None}
            if len(kinds) > 1:
                df[c] = df[c].map(lambda v: None if v is None else str(v))
    return df


def main():
    load = lambda f: json.loads((SITE_DATA / f).read_text())
    ai = load("ai_companies.json")["companies"]
    w = load("waymo.json")
    tables = {
        "places": points(load("places.geojson")),
        "tracts": [f["properties"] for f in load("tracts.geojson")["features"]],
        "neighborhoods": [f["properties"] for f in load("neighborhoods.geojson")["features"]],
        "stations": points(load("stations.geojson")),
        "rooms": [f["properties"] for f in load("rooms.geojson")["features"]],
        "living": points(load("living.geojson")),
        "getaways": load("getaways.json")["getaways"],
        "ai_companies": ai,
        "waymo_cities": [{"city": c} for c in w["cities"]],
        "waymo_evidence": [{"tract": k, "collisions": v} for k, v in w["evidence"].items()],
        "waymo_hubs": w["hubs"],
        "cities": [{"city": k, **{kk: vv for kk, vv in v.items() if kk != "pct"}, **{f"pctile_{kk}": vv for kk, vv in v["pct"].items()}}
                   for k, v in load("cities.json")["cities"].items()],
        "quakes": load("quakes.json")["quakes"],
    }
    OUT.mkdir(exist_ok=True)
    for name, rows in tables.items():
        df = frame(rows)
        con = duckdb.connect()  # one connection per table keeps results from overlapping
        con.register("df", df)
        con.execute(f"COPY (SELECT * FROM df) TO '{OUT / (name + '.parquet')}' (FORMAT parquet, COMPRESSION zstd)").fetchall()
        n = con.execute(f"SELECT count(*) FROM '{OUT / (name + '.parquet')}'").fetchone()[0]
        con.close()
        assert n == len(rows), name
        print(f"  {name}: {n} rows, {(OUT / (name + '.parquet')).stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
