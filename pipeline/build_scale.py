"""Manhattan moved onto San Francisco at true scale, plus land areas for the scale comparison.

Method: project Manhattan into an azimuthal equidistant projection centred on its own centroid,
then read the same x/y back in an azimuthal equidistant projection centred on SF's centroid.
Distances from the centre are preserved, so the outline keeps its true size and shape near the
centre. Geodesic areas of the source and moved outlines are both reported (they should match).
Outputs: site/data/manhattan_on_sf.geojson, data/interim/scale.json
"""
from __future__ import annotations

import json

import geopandas as gpd
import numpy as np
import shapely
from pyproj import CRS, Geod, Transformer

from common import INTERIM, RAW, SITE_DATA

GEOD = Geod(ellps="WGS84")


def geodesic_km2(geom) -> float:
    return abs(GEOD.geometry_area_perimeter(geom)[0]) / 1e6


def aeqd(lon, lat):
    return CRS.from_proj4(f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m")


def main():
    bor = gpd.read_file(RAW / "nyc" / "borough_boundaries.geojson").to_crs(4326)
    name_col = "boroname" if "boroname" in bor.columns else [c for c in bor.columns if "name" in c.lower()][0]
    man = shapely.union_all(bor[bor[name_col].str.lower() == "manhattan"].geometry.values)
    sf_nb = gpd.read_file(RAW / "sf" / "analysis_neighborhoods.geojson").to_crs(4326)
    sf = shapely.union_all(sf_nb.geometry.values)
    # SF mainland outline only (drop Treasure Island / Yerba Buena) for the visual anchor
    sf_main = max(sf.geoms, key=lambda g: g.area) if sf.geom_type == "MultiPolygon" else sf
    mc, sc = man.centroid, sf_main.centroid
    to_xy = Transformer.from_crs(4326, aeqd(mc.x, mc.y), always_xy=True).transform
    to_ll = Transformer.from_crs(aeqd(sc.x, sc.y), 4326, always_xy=True).transform
    def apply(fn):
        return lambda c: np.column_stack(fn(c[:, 0], c[:, 1]))

    moved = shapely.transform(shapely.transform(man, apply(to_xy)), apply(to_ll))
    out = {
        "sf_land_km2_neighborhoods": round(geodesic_km2(sf), 2),
        "manhattan_km2_source": round(geodesic_km2(man), 2),
        "manhattan_km2_moved": round(geodesic_km2(moved), 2),
    }
    # Official land areas (TIGER 2024 county ALAND) for comparison
    co = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2024_us_county_500k.zip'}")
    for geoid, key in [("06075", "sf_aland_km2"), ("36061", "manhattan_aland_km2")]:
        out[key] = round(float(co.loc[co.GEOID == geoid, "ALAND"].iloc[0]) / 1e6, 2)
    out["sq_mi"] = {k: round(v / 2.589988, 1) for k, v in out.items() if isinstance(v, float)}
    (INTERIM / "scale.json").write_text(json.dumps(out, indent=2))
    feat = {"type": "FeatureCollection", "features": [{
        "type": "Feature", "geometry": shapely.geometry.mapping(moved.simplify(0.0001)),
        "properties": {"name": "Manhattan, moved onto SF at true scale", "center": [round(sc.x, 6), round(sc.y, 6)], **{k: v for k, v in out.items() if k != "sq_mi"}}}]}
    (SITE_DATA / "manhattan_on_sf.geojson").write_text(json.dumps(feat))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
