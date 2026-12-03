"""One read-only SQL tool over all of way2bay's data (DuckDB, in memory).

The FreeHand-style harness gives the model this single general tool instead of eight bespoke
ones. Safety: tables are loaded from the shipped JSON, then external access (files, network,
extensions) is disabled and the configuration is locked, so a query can only read these tables.
Each query has a timeout and a row/character cap.
"""
from __future__ import annotations

import json
import threading

import duckdb
import pandas as pd
import shapely
from shapely.geometry import shape
from shapely.strtree import STRtree

from lab_paths import DATA

ROW_CAP, CHAR_CAP, TIMEOUT_S = 60, 6000, 10

SCHEMA_DOC = """Tables (WGS84 lon/lat; data built 2026-12-03 from public sources):
- places(id, name, category, lon, lat, sf_neighborhood, fame, note, funding_usd, stage, ai_segment)
    ~13.5k OpenStreetMap places + curated notes. category e.g. books, cafe, library, museum, gallery,
    park, peak, viewpoint, trailhead, grocery, artwork, historic, landmark, ai_lab, investor.
    fame = number of Wikipedia languages with an article. sf_neighborhood is null outside SF.
- stations(id, name, system, lon, lat, min_stanford, best_stanford, min_berkeley, best_berkeley,
    min_fidi, best_fidi, min_mtv, best_mtv)  BART/Caltrain. min_* = typical weekday transit minutes
    arriving 8-10 am incl. waiting; best_* = fastest. Targets: stanford = Palo Alto Caltrain,
    berkeley = Downtown Berkeley BART, fidi = Montgomery St BART, mtv = Mountain View Caltrain.
- neighborhoods(neighborhood, rent_median_wavg, slope_mean_pct, incidents_per_km2, diversity, calm,
    lively, pct_tree, type_name, pop, area_km2)  41 SF Analysis Neighborhoods.
- tracts(id, name, county, city, neighborhood, rent_median, rent_studio, rent_1br, pop_density,
    tech_per_km2, pct_tree, min_stanford, min_berkeley, type_name, lon, lat)  Bay Area census tracts.
- creek_points(name, lon, lat, seasonal) and trail_points(name, lon, lat)  vertices of named creeks/trails.
- mobility(operator, status, area, since, as_of)  robotaxi and mobility operators.
Macros: dist_m(lon1, lat1, lon2, lat2) metres; walk_min(lon1, lat1, lon2, lat2) = dist_m * 1.3 / 80;
bearing_deg(lon1, lat1, lon2, lat2); compass(lon1, lat1, lon2, lat2) -> north/northeast/.../northwest
(direction of point 2 as seen from point 1)."""


def _fc(name):
    return json.loads((DATA / name).read_text())


def build() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:")
    nbs = _fc("neighborhoods.geojson")["features"]
    polys = [shape(f["geometry"]) for f in nbs]
    names = [f["properties"]["neighborhood"] for f in nbs]
    tree = STRtree(polys)
    pl = []
    for f in _fc("places.geojson")["features"]:
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"]
        pt = shapely.Point(lon, lat)
        nb = next((names[i] for i in tree.query(pt) if polys[i].contains(pt)), None)
        pl.append({"id": p["id"], "name": p.get("curated_name") or p["name"], "category": p.get("curated_layer") or p["cat"],
                   "lon": lon, "lat": lat, "sf_neighborhood": nb, "fame": p.get("fame"), "note": p.get("note"),
                   "funding_usd": p.get("funding_usd"), "stage": p.get("stage"), "ai_segment": p.get("ai_segment")})
    st = [{**{k: f["properties"].get(k) for k in ["id", "name", "system", "min_stanford", "best_stanford", "min_berkeley", "best_berkeley",
                                                     "min_fidi", "best_fidi", "min_mtv", "best_mtv"]},
           "lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1]} for f in _fc("stations.geojson")["features"]]
    nbt = [{k: f["properties"].get(k) for k in ["neighborhood", "rent_median_wavg", "slope_mean_pct", "incidents_per_km2", "diversity", "calm",
                                                 "lively", "pct_tree", "type_name", "pop", "area_km2"]} for f in nbs]
    trc = [{k: f["properties"].get(k) for k in ["id", "name", "county", "city", "neighborhood", "rent_median", "rent_studio", "rent_1br",
                                                 "pop_density", "tech_per_km2", "pct_tree", "min_stanford", "min_berkeley", "type_name", "lon", "lat"]}
           for f in _fc("tracts.geojson")["features"]]

    def pts(name, seasonal=False):
        rows = []
        p = DATA / name
        if p.exists():
            for f in _fc(name)["features"]:
                for x, y in f["geometry"]["coordinates"][::3]:
                    r = {"name": f["properties"]["name"], "lon": x, "lat": y}
                    if seasonal:
                        r["seasonal"] = bool(f["properties"].get("seasonal"))
                    rows.append(r)
        return pd.DataFrame(rows)
    mob = json.loads((DATA / "mobility.json").read_text()) if (DATA / "mobility.json").exists() else {"entries": []}
    mo = [{"operator": e.get("operator"), "status": e.get("status"), "area": e.get("area_text"), "since": e.get("since"),
           "as_of": mob.get("retrieved")} for e in mob.get("entries", [])]
    for tname, df in {"places": pd.DataFrame(pl), "stations": pd.DataFrame(st), "neighborhoods": pd.DataFrame(nbt),
                      "tracts": pd.DataFrame(trc), "creek_points": pts("creeks.geojson", True), "trail_points": pts("trails.geojson"),
                      "mobility": pd.DataFrame(mo)}.items():
        con.register("_df", df)
        con.execute(f"CREATE TABLE {tname} AS SELECT * FROM _df")
        con.unregister("_df")
    con.execute("""CREATE MACRO dist_m(lon1, lat1, lon2, lat2) AS
        2 * 6371008.8 * asin(sqrt(pow(sin(radians(lat2 - lat1) / 2), 2) + cos(radians(lat1)) * cos(radians(lat2)) * pow(sin(radians(lon2 - lon1) / 2), 2)))""")
    con.execute("CREATE MACRO walk_min(lon1, lat1, lon2, lat2) AS dist_m(lon1, lat1, lon2, lat2) * 1.3 / 80")
    con.execute("""CREATE MACRO bearing_deg(lon1, lat1, lon2, lat2) AS
        (degrees(atan2(sin(radians(lon2 - lon1)) * cos(radians(lat2)),
                        cos(radians(lat1)) * sin(radians(lat2)) - sin(radians(lat1)) * cos(radians(lat2)) * cos(radians(lon2 - lon1)))) + 360) % 360""")
    con.execute("""CREATE MACRO compass(lon1, lat1, lon2, lat2) AS
        ['north','northeast','east','southeast','south','southwest','west','northwest'][(floor(((bearing_deg(lon1, lat1, lon2, lat2) + 22.5) % 360) / 45))::INTEGER + 1]""")
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con


class SqlTool:
    name = "sql"
    description = "Run one read-only DuckDB SQL query over way2bay's tables and macros (see the system prompt). Returns up to 60 rows."
    schema = {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False}

    def __init__(self):
        self.con = build()

    def __call__(self, query: str) -> str:
        q = query.strip().rstrip(";")
        if not q.lower().startswith(("select", "with", "describe", "show", "summarize")):
            return "error: only SELECT / WITH / DESCRIBE / SHOW / SUMMARIZE queries are allowed"
        out = {}

        def run():
            try:
                df = self.con.execute(q).fetch_df()
                out["text"] = df.head(ROW_CAP).to_csv(index=False) + (f"... ({len(df)} rows total)\n" if len(df) > ROW_CAP else "")
            except Exception as e:  # noqa: BLE001
                out["text"] = f"error: {e}"
        th = threading.Thread(target=run)
        th.start()
        th.join(TIMEOUT_S)
        if th.is_alive():
            self.con.interrupt()
            th.join(2)
            return f"error: query timed out after {TIMEOUT_S}s"
        return out.get("text", "error: no result")[:CHAR_CAP]
