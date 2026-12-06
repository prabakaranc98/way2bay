"""Ground and earthquake layers (definitions frozen in eval/questions_v3.yaml).

- Liquefaction susceptibility and artificial fill: USGS Open-File Report 2006-1037 (Witter et al. 2006),
  NAD27 geographic -> WGS84 (PROJ NAD27-to-WGS84, no grid, ~10 m).
- Alquist-Priolo fault traces, tsunami hazard areas, historic M5.5+ earthquakes: California Geological
  Survey map services (fetched as GeoJSON, recorded in the MANIFEST).

Writes site/data/{liquefaction,faults,tsunami}.geojson, site/data/quakes.json and the per-area shares
data/interim/{tract,nb}_hazards.csv (merged into tracts and neighborhoods by build_site_data.py).
These are susceptibility maps, not predictions: the building matters more than the ground.
"""
from __future__ import annotations

import json

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
import shapely

from common import CORE_BBOX, INTERIM, RAW, SITE_DATA, UA, record

HZ = RAW / "hazards"
CGS = "https://gis.conservation.ca.gov/server/rest/services"
LAYERS = {
    "faults": ("CGS_Earthquake_Hazard_Zones/SHP_Fault_Traces/MapServer/0", CORE_BBOX),
    "tsunami": ("CGS/IW_Tsunami_Hazard_Area/MapServer/0", CORE_BBOX),
    "quakes": ("CGS/CA_HistEQs_M5_5Plus/MapServer/0", (-123.6, 36.6, -120.9, 38.9)),
}
ALBERS = 3310
HIGH, FILL = ("VH", "H"), ("af", "afem", "afbm")  # afbm (2000 map) = afem (2006 map): artificial fill over Bay mud


def cgs_geojson(name, path, bbox):
    """Page through an ArcGIS MapServer layer as GeoJSON (outSR 4326)."""
    dest = HZ / f"cgs_{name}.geojson"
    if dest.exists():
        return json.loads(dest.read_text())
    feats, offset = [], 0
    while True:
        r = requests.get(f"{CGS}/{path}/query", headers=UA, timeout=120, params={
            "where": "1=1", "geometry": ",".join(map(str, bbox)), "geometryType": "esriGeometryEnvelope", "inSR": 4326,
            "spatialRel": "esriSpatialRelIntersects", "outFields": "*", "outSR": 4326, "f": "geojson",
            "resultOffset": offset, "resultRecordCount": 1000})
        r.raise_for_status()
        page = r.json().get("features", [])
        feats += page
        if len(page) < 1000:
            break
        offset += len(page)
    fc = {"type": "FeatureCollection", "features": feats}
    dest.write_text(json.dumps(fc))
    record(f"cgs_{name}", f"{CGS}/{path}/query", dest, note=f"{len(feats)} features in bbox {bbox} (GeoJSON, outSR 4326)")
    return fc


def shares(areas: gpd.GeoDataFrame, key: str, cover, land, high, fill, tsu):
    a = areas.to_crs(ALBERS)
    g = a.geometry.values
    tot = shapely.area(g)
    land_a = shapely.area(shapely.intersection(g, land))
    cov_a = shapely.area(shapely.intersection(g, cover))
    out = pd.DataFrame({key: a[key].values})
    ok = (cov_a / np.maximum(tot, 1) >= 0.5) & (land_a > 0)
    out["pct_liq_high"] = np.where(ok, shapely.area(shapely.intersection(g, high)) / np.maximum(land_a, 1), np.nan)
    out["pct_fill"] = np.where(ok, shapely.area(shapely.intersection(g, fill)) / np.maximum(land_a, 1), np.nan)
    out["pct_tsunami"] = shapely.area(shapely.intersection(g, tsu)) / np.maximum(tot, 1)
    return out


def main():
    HZ.mkdir(exist_ok=True)
    # ---- CGS layers
    fc = {k: cgs_geojson(k, p, b) for k, (p, b) in LAYERS.items()}

    # ---- USGS liquefaction (NAD27 -> WGS84). The 2006 map (OFR 2006-1037) supersedes the 2000 nine-county map
    # (OFR 00-444) for the urban core but leaves out northern San Francisco; the 2000 map fills the rest.
    # Both are NAD27 geographic (water polygons overlap with IoU 0.91 unshifted, 0.77 shifted 0.001 deg).
    new = gpd.read_file(f"zip://{HZ / 'of06-1037_4b.shp.zip'}!sfq2py.shp").set_crs(4267).to_crs(4326)[["PTYPE", "LIQ", "geometry"]]
    old = gpd.read_file(HZ / "of00-444_4c" / "sf-qpys.shp").set_crs(4267).to_crs(4326)[["PTYPE", "LIQ", "geometry"]]
    new, old = new.dropna(subset=["geometry"]), old.dropna(subset=["geometry"])
    for g in (new, old):
        g["geometry"] = shapely.make_valid(g.geometry.values)
        g["PTYPE"] = g["PTYPE"].astype(str); g["LIQ"] = g["LIQ"].astype(str)
    new_cov = shapely.union_all(new.geometry.values)
    old = old[~old.geometry.within(new_cov)].copy()
    old["geometry"] = shapely.difference(old.geometry.values, new_cov)
    old = old[~old.geometry.is_empty]
    liq = pd.concat([new.assign(src="USGS OFR 2006-1037"), old.assign(src="USGS OFR 00-444")], ignore_index=True)
    liq = gpd.GeoDataFrame(liq, geometry="geometry", crs=4326)
    liq = liq[liq.geom_type.isin(["Polygon", "MultiPolygon"]) | liq.geometry.map(lambda g: g.geom_type == "GeometryCollection")]
    liq["geometry"] = [shapely.union_all([p for p in getattr(g, "geoms", [g]) if p.geom_type in ("Polygon", "MultiPolygon")]) for g in liq.geometry]
    liq = liq[~liq.geometry.is_empty]
    water = liq["PTYPE"].eq("H2O") | liq["LIQ"].eq("W")
    la = liq.to_crs(ALBERS)
    la["geometry"] = shapely.make_valid(la.geometry.values)
    U = lambda gs: shapely.union_all(shapely.make_valid(gs), grid_size=1)  # 1 m grid: robust unions, far finer than the maps
    cover = U(la.geometry.values)
    land = U(la[~water].geometry.values)
    high = U(la[la["LIQ"].isin(HIGH)].geometry.values)
    fill = U(la[la["PTYPE"].isin(FILL)].geometry.values)
    # the CGS layer holds both "Yes, Tsunami Hazard Area" and "No, Outside Hazard Area" polygons: keep Yes only
    fc["tsunami"]["features"] = [f for f in fc["tsunami"]["features"] if str(f["properties"].get("Evacuate", "")).startswith("Yes")]
    tsu_g = gpd.GeoDataFrame(geometry=gpd.GeoDataFrame.from_features(fc["tsunami"]["features"], crs=4326).geometry, crs=4326).to_crs(ALBERS)
    tsu = U(tsu_g.geometry.values)

    tr = gpd.read_file(INTERIM / "tracts.gpkg")[["GEOID", "geometry"]]
    nb = gpd.read_file(INTERIM / "sf_neighborhoods.gpkg")[["neighborhood", "geometry"]]
    st = shares(tr, "GEOID", cover, land, high, fill, tsu)
    sn = shares(nb, "neighborhood", cover, land, high, fill, tsu)
    # distance from each tract's representative point to the nearest Alquist-Priolo trace
    fl = gpd.GeoDataFrame.from_features(fc["faults"]["features"], crs=4326).to_crs(ALBERS)
    flu = shapely.union_all(fl.geometry.values)
    rp = tr.to_crs(ALBERS).representative_point()
    st["fault_km"] = np.round(shapely.distance(rp.values, flu) / 1000, 2)
    st.to_csv(INTERIM / "tract_hazards.csv", index=False)
    sn.to_csv(INTERIM / "nb_hazards.csv", index=False)

    # ---- site files (display geometry simplified ~15 m)
    # display: moderate to very high only (low and very low are the unshaded default), ~25 m simplification
    disp = liq[~water & liq["LIQ"].isin(["VH", "H", "M"])].dissolve(by="LIQ", as_index=False)[["LIQ", "geometry"]]
    # observed ground failure in historic earthquakes (OFR 00-444 part 5): sand boils, lateral spreads, settlement
    ge = []
    for f in ("sf-epts", "sf-elns", "sf-hpys", "sf-lpys"):
        g = gpd.read_file(HZ / "of00-444_5b" / f"{f}.shp").set_crs(4267).to_crs(4326)
        g = g[g["ABS"].fillna(0).astype(int) == 0]  # drop "no damage reported" records
        for r in g.itertuples():
            ge.append({"type": "Feature", "geometry": shapely.geometry.mapping(r.geometry.simplify(0.00005)),
                       "properties": {"eqk": str(r.EQK), "effects": str(r.EFFECTS or ""), "what": str(r.FIELD or r.COMM or "").strip("' ") or None, "src": str(r.SRC)}})
    import re as _re
    (SITE_DATA / "ground_effects.geojson").write_text(_re.sub(r"(-?\d+\.\d{5})\d+", r"\1", json.dumps({"type": "FeatureCollection", "features": ge}, separators=(",", ":"))))
    disp["geometry"] = disp.geometry.simplify(0.00025, preserve_topology=True)
    fills = liq[liq["PTYPE"].isin(FILL)].dissolve()[["geometry"]].assign(fill=True)
    fills["geometry"] = fills.geometry.simplify(0.00025, preserve_topology=True)
    out = pd.concat([disp.rename(columns={"LIQ": "liq"}), fills], ignore_index=True)
    gj = json.loads(gpd.GeoDataFrame(out, crs=4326).to_json(drop_id=True))
    for f in gj["features"]:
        f["properties"] = {k: v for k, v in f["properties"].items() if v is not None and v == v}
    (SITE_DATA / "liquefaction.geojson").write_text(json.dumps(gj, separators=(",", ":"), default=float).replace("NaN", "null"))
    # round coordinates to 5 decimals (~1 m) to keep the file small
    txt = json.dumps(gj, separators=(",", ":"))
    import re
    txt = re.sub(r"(-?\d+\.\d{5})\d+", r"\1", txt)
    (SITE_DATA / "liquefaction.geojson").write_text(txt)

    def slim(features, keep, nd=5):
        out = []
        for f in features:
            if not f.get("geometry"):
                continue
            g = shapely.geometry.shape(f["geometry"]).simplify(0.0001, preserve_topology=True)
            out.append({"type": "Feature", "geometry": shapely.geometry.mapping(g), "properties": {k: f["properties"].get(k) for k in keep}})
        return re.sub(r"(-?\d+\.\d{%d})\d+" % nd, r"\1", json.dumps({"type": "FeatureCollection", "features": out}, separators=(",", ":")))
    fkeys = [k for k in ("FaultName", "FAULT_NAME", "Name", "NAME", "Fault_Name") if fc["faults"]["features"] and k in fc["faults"]["features"][0]["properties"]]
    (SITE_DATA / "faults.geojson").write_text(slim(fc["faults"]["features"], fkeys))
    (SITE_DATA / "tsunami.geojson").write_text(slim(fc["tsunami"]["features"], []))
    q = [{"mag": f["properties"].get("mag"), "place": f["properties"].get("place"), "url": f["properties"].get("url"),
          "time": f["properties"].get("dtevent"), "lon": round(f["geometry"]["coordinates"][0], 4), "lat": round(f["geometry"]["coordinates"][1], 4)}
         for f in fc["quakes"]["features"] if f.get("geometry")]
    (SITE_DATA / "quakes.json").write_text(json.dumps({"source": "CGS CA_HistEQs_M5_5Plus (USGS ComCat events)", "quakes": q}, separators=(",", ":")))
    sizes = {p: round((SITE_DATA / p).stat().st_size / 1e6, 2) for p in ("liquefaction.geojson", "faults.geojson", "tsunami.geojson", "quakes.json")}
    print(f"  hazards: faults {len(fc['faults']['features'])}, tsunami {len(fc['tsunami']['features'])}, quakes {len(q)}; sizes MB {sizes}")
    print(f"  tracts with liquefaction coverage: {st['pct_liq_high'].notna().sum()} of {len(st)}; fault name keys {fkeys}")
    print(sn.set_index("neighborhood").loc[["Marina", "Mission Bay", "Noe Valley"]].round(3).to_string())


if __name__ == "__main__":
    main()
