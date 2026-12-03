"""Elevation and slope per SF neighborhood (z14, ~7.5 m px) and per Bay tract (z12, ~30 m px).

Source: AWS Terrain Tiles (Mapzen terrarium encoding; USGS 3DEP in the US).
elevation_m = R*256 + G + B/256 - 32768. Slope from finite differences in Web Mercator pixel
space, with pixel size = 156543.034 * cos(lat) / 2^z metres.
Slope values depend on resolution, so tract and neighborhood slopes are not mixed.
Outputs: data/interim/terrain_tracts.csv, data/interim/terrain_sf_neighborhoods.csv,
         data/interim/sf_highest_point.json
"""
from __future__ import annotations

import io
import json
import math

import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
from PIL import Image

from common import CORE_BBOX, INTERIM, RAW, fetch

TILE_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
SF_BBOX = (-122.52, 37.70, -122.35, 37.84)


def lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def mosaic(bbox, z):
    W, S, E, N = bbox
    x0, y0 = lonlat_to_tile(W, N, z)
    x1, y1 = lonlat_to_tile(E, S, z)
    xs, ys = range(int(x0), int(x1) + 1), range(int(y0), int(y1) + 1)
    rows = []
    for ty in ys:
        row = []
        for tx in xs:
            p = fetch(f"terrarium_{z}_{tx}_{ty}", TILE_URL.format(z=z, x=tx, y=ty),
                      RAW / "terrain" / f"{z}" / f"{tx}_{ty}.png")
            a = np.asarray(Image.open(io.BytesIO(p.read_bytes())).convert("RGB"), dtype=np.float64)
            row.append(a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768)
        rows.append(np.hstack(row))
    elev = np.vstack(rows)
    n = 2 ** z
    H, Wd = elev.shape
    px = (np.arange(Wd) + 0.5) / 256 + xs[0]
    py = (np.arange(H) + 0.5) / 256 + ys[0]
    lon = px / n * 360.0 - 180.0
    lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * py / n))))
    return elev, lon, lat


def slope_pct(elev, lat, z):
    res = 156543.03392 * np.cos(np.radians(lat)) / 2 ** z  # metres per pixel, per row
    dzdy, dzdx = np.gradient(elev)
    return 100.0 * np.hypot(dzdx / res[:, None], dzdy / res[:, None])


def zonal(gdf, id_col, elev, slope, lon, lat):
    LON, LAT = np.meshgrid(lon, lat)
    out = []
    for _, r in gdf.iterrows():
        geom = r.geometry
        minx, miny, maxx, maxy = geom.bounds
        ci = np.flatnonzero((lon >= minx) & (lon <= maxx))
        ri = np.flatnonzero((lat >= miny) & (lat <= maxy))
        if len(ci) == 0 or len(ri) == 0:
            out.append({id_col: r[id_col]}); continue
        sub_lon = LON[np.ix_(ri, ci)]; sub_lat = LAT[np.ix_(ri, ci)]
        m = shapely.contains_xy(geom, sub_lon, sub_lat)
        if not m.any():
            out.append({id_col: r[id_col]}); continue
        e = elev[np.ix_(ri, ci)][m]; s = slope[np.ix_(ri, ci)][m]
        out.append({id_col: r[id_col],
                    "elev_mean_m": round(float(e.mean()), 1),
                    "elev_max_m": round(float(e.max()), 1),
                    "slope_mean_pct": round(float(s.mean()), 2),
                    "pct_steep": round(float((s > 10).mean()), 3)})
    return pd.DataFrame(out)


def main():
    # SF neighborhoods at z14
    nb = gpd.read_file(RAW / "sf" / "analysis_neighborhoods.geojson").to_crs(4326)
    nb = nb.rename(columns={"nhood": "neighborhood"})
    elev, lon, lat = mosaic(SF_BBOX, 14)
    elev = np.where(elev < -100, np.nan, elev)
    sl = slope_pct(np.nan_to_num(elev, nan=0.0), lat, 14)
    nbz = zonal(nb, "neighborhood", elev, sl, lon, lat)
    nbz.to_csv(INTERIM / "terrain_sf_neighborhoods.csv", index=False)
    # Highest point inside SF land
    sf_union = shapely.union_all(nb.geometry.values)
    LON, LAT = np.meshgrid(lon, lat)
    inside = shapely.contains_xy(sf_union, LON, LAT)
    e2 = np.where(inside, elev, -np.inf)
    i, j = np.unravel_index(np.nanargmax(e2), e2.shape)
    hp = {"lon": round(float(lon[j]), 5), "lat": round(float(lat[i]), 5), "elev_m": round(float(elev[i, j]), 1),
          "elev_ft": round(float(elev[i, j]) * 3.28084), "zoom": 14}
    (INTERIM / "sf_highest_point.json").write_text(json.dumps(hp))
    print("SF highest pixel:", hp)
    print(nbz.sort_values("slope_mean_pct").to_string())

    # Bay tracts inside the core bbox at z12
    tr = gpd.read_file(INTERIM / "tracts.gpkg")[["GEOID", "geometry"]].to_crs(4326)
    W, S, E, N = CORE_BBOX
    tr = tr[tr.intersects(shapely.box(W, S, E, N))]
    elev, lon, lat = mosaic(CORE_BBOX, 12)
    elev = np.where(elev < -100, np.nan, elev)
    sl = slope_pct(np.nan_to_num(elev, nan=0.0), lat, 12)
    tz = zonal(tr, "GEOID", elev, sl, lon, lat)
    tz.to_csv(INTERIM / "terrain_tracts.csv", index=False)
    print(f"tracts with terrain: {tz['slope_mean_pct'].notna().sum()} / {len(tz)}")


if __name__ == "__main__":
    main()
