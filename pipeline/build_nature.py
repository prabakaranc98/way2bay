"""Nature lens: land cover (ESA WorldCover 2021, 10 m, CC BY 4.0), named creeks and trails (OSM, ODbL).

Land cover classes kept: tree cover, shrubland (chaparral, coastal scrub), grassland (meadows,
grassy hills), cropland, bare/sparse, herbaceous wetland (marsh). Built-up and open water are left
transparent: the base map already draws them. WorldCover marks tree cover, not forest density.

Outputs:
  site/data/landcover.png + landcover.json   overlay (Web Mercator, 30 m), palette, Bay-wide shares
  site/data/creeks.geojson, trails.geojson   named waterways and named trails (lazy-loaded by the page)
  data/interim/tract_landcover.csv, nb_landcover.csv   class shares per tract / SF neighborhood (10 m grid)
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import geopandas as gpd
import osmium
import rasterio
import shapely
from PIL import Image
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.warp import calculate_default_transform, reproject
from rasterio.windows import from_bounds
from shapely.geometry import LineString, mapping

from common import CORE_BBOX, INTERIM, RAW, SITE_DATA, fetch, record

TILE = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N36W123_Map.tif"
CLASSES = {  # WorldCover code -> (key, label, colour)
    10: ("tree", "Tree cover", (63, 122, 58)),
    20: ("shrub", "Shrubland / chaparral", (160, 138, 78)),
    30: ("grass", "Grassland / meadow", (217, 207, 122)),
    40: ("crop", "Cropland", (224, 169, 109)),
    60: ("bare", "Bare / sparse", (203, 191, 174)),
    90: ("wetland", "Wetland / marsh", (95, 158, 160)),
}
HIDDEN = {50: "Built-up", 80: "Open water", 0: "No data"}


def landcover():
    tif = fetch("esa_worldcover_2021_N36W123", TILE, RAW / "landcover" / "ESA_WorldCover_10m_2021_v200_N36W123_Map.tif",
                timeout=900, note="ESA WorldCover 10 m 2021 v200 (CC BY 4.0)")
    W, S, E, N = CORE_BBOX
    with rasterio.open(tif) as src:
        win = from_bounds(W, S, E, N, src.transform)
        arr = src.read(1, window=win)
        tr = src.window_transform(win)
        crs = src.crs
    print(f"  worldcover window {arr.shape}")
    # Bay-wide shares on the native grid, excluding no-data
    valid = arr > 0
    counts = {int(k): int(v) for k, v in zip(*np.unique(arr[valid], return_counts=True))}
    total = sum(counts.values())
    shares = {CLASSES[k][0] if k in CLASSES else HIDDEN.get(k, str(k)).lower().replace(" ", "_").replace("-", ""): round(v / total, 4)
              for k, v in counts.items()}
    # zonal shares: tracts (core) and SF neighborhoods, rasterized onto the 10 m grid
    def zonal(gdf, key):
        gdf = gdf.to_crs(crs).reset_index(drop=True)
        lab = rasterize(((g, i + 1) for i, g in enumerate(gdf.geometry)), out_shape=arr.shape, transform=tr, fill=0, dtype="int32")
        m = (lab > 0) & valid
        idx, cls = lab[m] - 1, arr[m]
        rows = []
        for i in range(len(gdf)):
            sel = cls[idx == i]
            n = len(sel)
            row = {key: gdf.iloc[i][key], "lc_pixels": n}
            for code, (k, _, _) in CLASSES.items():
                row[f"pct_{k}"] = round(float((sel == code).sum()) / n, 3) if n else None
            row["pct_green"] = round(sum(row[f"pct_{k}"] or 0 for k in ("tree", "shrub", "grass", "wetland")), 3) if n else None
            rows.append(row)
        return pd.DataFrame(rows)
    tracts = gpd.read_file(INTERIM / "tracts.gpkg")[["GEOID", "geometry"]].to_crs(4326)
    tracts = tracts[tracts.intersects(shapely.box(W, S, E, N))]
    zonal(tracts, "GEOID").to_csv(INTERIM / "tract_landcover.csv", index=False)
    nb = gpd.read_file(RAW / "sf" / "analysis_neighborhoods.geojson").rename(columns={"nhood": "neighborhood"})[["neighborhood", "geometry"]]
    znb = zonal(nb, "neighborhood")
    znb.to_csv(INTERIM / "nb_landcover.csv", index=False)
    print("  most tree cover (SF):", znb.sort_values("pct_tree", ascending=False).head(3)[["neighborhood", "pct_tree"]].values.tolist())
    # overlay: reproject to Web Mercator at ~30 m (mode resampling keeps classes crisp), palette PNG
    dst_crs = "EPSG:3857"
    t2, w2, h2 = calculate_default_transform(crs, dst_crs, arr.shape[1], arr.shape[0], *rasterio.transform.array_bounds(arr.shape[0], arr.shape[1], tr), resolution=30)
    out = np.zeros((h2, w2), dtype="uint8")
    reproject(arr, out, src_transform=tr, src_crs=crs, dst_transform=t2, dst_crs=dst_crs, resampling=Resampling.mode)
    pal = np.zeros((256, 4), dtype="uint8")
    for code, (_, _, rgb) in CLASSES.items():
        pal[code] = (*rgb, 255)
    rgba = pal[out]
    Image.fromarray(rgba, "RGBA").save(SITE_DATA / "landcover.png", optimize=True)
    # corner coordinates for MapLibre's image source: [top-left, top-right, bottom-right, bottom-left] in lon/lat
    from pyproj import Transformer
    inv = Transformer.from_crs(dst_crs, 4326, always_xy=True).transform
    x0, y0 = t2 * (0, 0)
    x1, y1 = t2 * (w2, h2)
    corners = [inv(x0, y0), inv(x1, y0), inv(x1, y1), inv(x0, y1)]
    meta = {"source": "ESA WorldCover 2021 v200, 10 m (CC BY 4.0)", "url": TILE, "coordinates": [[round(a, 6), round(b, 6)] for a, b in corners],
            "classes": [{"code": c, "key": k, "label": l, "color": "#%02x%02x%02x" % rgb} for c, (k, l, rgb) in CLASSES.items()],
            "hidden": HIDDEN, "bay_shares": shares, "bbox": CORE_BBOX,
            "note": "Tree cover marks trees of any density; it doesn't separate dense forest from open woodland."}
    (SITE_DATA / "landcover.json").write_text(json.dumps(meta, indent=1))
    print(f"  overlay {w2}x{h2}px, {(SITE_DATA / 'landcover.png').stat().st_size / 1e6:.2f} MB; Bay shares {shares}")


def lines():
    W, S, E, N = CORE_BBOX
    pbf = RAW / "osm" / "norcal-latest.osm.pbf"
    flt = osmium.filter.TagFilter(("waterway", "stream"), ("waterway", "river"), ("highway", "path"), ("highway", "bridleway"), ("highway", "track"))
    creeks, trails = [], []
    for o in osmium.FileProcessor(str(pbf), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(flt):
        if not o.is_way():
            continue
        t = dict(o.tags)
        if not t.get("name"):
            continue
        pts = [(n.lon, n.lat) for n in o.nodes if n.location.valid()]
        if len(pts) < 2 or not any(W <= x <= E and S <= y <= N for x, y in pts):
            continue
        ls = LineString(pts)
        if t.get("waterway") in ("stream", "river"):
            creeks.append({"geometry": ls, "id": f"osm:way/{o.id}", "name": t["name"], "kind": t["waterway"],
                           "seasonal": t.get("intermittent") == "yes" or t.get("seasonal") == "yes",
                           "culvert": t.get("tunnel") in ("culvert", "yes") or t.get("layer", "0").startswith("-")})
        elif t.get("highway") in ("path", "bridleway", "track") and t.get("footway") != "sidewalk":
            trails.append({"geometry": ls, "id": f"osm:way/{o.id}", "name": t["name"], "kind": t["highway"],
                           "sac_scale": t.get("sac_scale"), "surface": t.get("surface"),
                           "paved": t.get("surface") in ("asphalt", "concrete", "paved", "paving_stones")})
    for name, rows in (("creeks", creeks), ("trails", trails)):
        g = gpd.GeoDataFrame(rows, crs=4326)
        g["length_m"] = g.to_crs(26910).length.round(0)
        g["geometry"] = g.geometry.simplify(0.00004)
        feats = [{"type": "Feature", "geometry": mapping(r.geometry),
                  "properties": {k: (bool(v) if isinstance(v, (np.bool_, bool)) else v) for k, v in r._asdict().items()
                                 if k not in ("geometry", "Index") and v is not None and v == v}} for r in g.itertuples()]
        for f in feats:
            f["geometry"]["coordinates"] = [[round(x, 5), round(y, 5)] for x, y in f["geometry"]["coordinates"]]
        dest = SITE_DATA / f"{name}.geojson"
        dest.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
        print(f"  {name}: {len(feats)} named ways, {g.name.nunique()} names, {dest.stat().st_size / 1e6:.2f} MB")
    record("osm_creeks_trails", "https://download.geofabrik.de/north-america/us/california/norcal-latest.osm.pbf", SITE_DATA / "creeks.geojson",
           note="named waterway=stream|river and highway=path|bridleway|track, extracted by pipeline/build_nature.py")


if __name__ == "__main__":
    import sys
    if "lines" not in sys.argv[1:]:
        landcover()
    lines()
