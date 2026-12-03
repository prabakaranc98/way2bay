"""Score v1.1 (Nature) answers against references recomputed from raw sources.

N01/N04: a separate pyosmium pass over the raw Geofabrik extract (no pipeline code).
N02/N03: rasterio.mask over the raw WorldCover tile (a different code path from the pipeline's
rasterize + bincount).
"""
from __future__ import annotations

import io
import json
import math
import zipfile
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import osmium
import pandas as pd
import rasterio
import rasterio.mask
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
A = json.loads((ROOT / "eval" / "results" / "answers_v1_1.json").read_text())
BBOX = (-122.56, 37.20, -121.75, 37.98)


def hav(lon1, lat1, lon2, lat2):
    r = math.pi / 180
    a = math.sin((lat2 - lat1) * r / 2) ** 2 + math.cos(lat1 * r) * math.cos(lat2 * r) * math.sin((lon2 - lon1) * r / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def glen_park():
    s = pd.read_csv(io.BytesIO(zipfile.ZipFile(RAW / "gtfs" / "bart.zip").read("stops.txt")), dtype=str).set_index("stop_id")
    return float(s.loc["GLEN", "stop_lon"]), float(s.loc["GLEN", "stop_lat"])


def osm_names_near(lon0, lat0, radius_m, kind):
    flt = osmium.filter.KeyFilter("waterway", "highway")
    names = set()
    for o in osmium.FileProcessor(str(RAW / "osm" / "norcal-latest.osm.pbf"), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(flt):
        if not o.is_way():
            continue
        t = o.tags
        name = t.get("name")
        if not name:
            continue
        if kind == "creek" and t.get("waterway") not in ("stream", "river"):
            continue
        if kind == "trail" and (t.get("highway") not in ("path", "bridleway", "track") or t.get("footway") == "sidewalk"):
            continue
        for n in o.nodes:
            if n.location.valid() and hav(lon0, lat0, n.lon, n.lat) <= radius_m:
                names.add(name)
                break
    return names


def main():
    R = {}
    lon0, lat0 = glen_park()
    ref = osm_names_near(lon0, lat0, 1500, "creek")
    site = set(A["N01"]["names"])
    R["N01"] = {"pass": ref == site, "detail": f"reference {sorted(ref)}; site {sorted(site)}"}
    ref = osm_names_near(lon0, lat0, 15 * 80 / 1.3, "trail")
    site = set(A["N04"]["names"])
    R["N04"] = {"pass": ref == site, "detail": f"reference {len(ref)}, site {len(site)}; only-ref {sorted(ref - site)}; only-site {sorted(site - ref)}"}
    tif = RAW / "landcover" / "ESA_WorldCover_10m_2021_v200_N36W123_Map.tif"
    nb = gpd.read_file(RAW / "sf" / "analysis_neighborhoods.geojson")
    with rasterio.open(tif) as src:
        nb = nb.to_crs(src.crs)
        shares = {}
        for r in nb.itertuples():
            arr, _ = rasterio.mask.mask(src, [r.geometry], crop=True, nodata=0, filled=True)
            v = arr[0][arr[0] > 0]
            shares[r.nhood] = float((v == 10).mean()) if v.size else 0
        top = max(shares, key=shares.get)
        R["N02"] = {"pass": top == A["N02"]["top"], "detail": f"reference {top} ({shares[top]:.3f}); site {A['N02']['top3']}"}
        win = from_bounds(*BBOX, src.transform)
        arr = src.read(1, window=win)
    v = arr[arr > 0]
    ref = {"tree": float((v == 10).mean()), "grass": float((v == 30).mean()), "shrub": float((v == 20).mean())}
    diffs = {k: abs(ref[k] - A["N03"]["shares"][k]) for k in ref}
    R["N03"] = {"pass": all(d <= 0.005 for d in diffs.values()), "detail": f"reference {{{', '.join(f'{k}: {v:.4f}' for k, v in ref.items())}}}; site {A['N03']['shares']}"}
    parse_ok = {"N01": A["N01"]["parsed"].get("category") == "creek" and A["N01"]["parsed"].get("near") == "bart:GLEN",
                "N04": A["N04"]["parsed"].get("category") == "trail" and A["N04"]["parsed"].get("near") == "bart:GLEN" and A["N04"]["parsed"].get("walk_min") == 15}
    out = {"date": date.today().isoformat(), "passed": sum(r["pass"] for r in R.values()), "of": len(R), "checks": R, "parser": parse_ok}
    (ROOT / "eval" / "results" / f"{date.today().isoformat()}_v1_1.json").write_text(json.dumps(out, indent=1))
    for k, r in sorted(R.items()):
        print(f"{k} {'PASS' if r['pass'] else 'FAIL'}  {r['detail'][:300]}")
    print(f"V1.1: {out['passed']}/{out['of']}; parser {parse_ok}")


if __name__ == "__main__":
    main()
