"""Transit minutes to four targets from BART + Caltrain + Muni + VTA GTFS (reverse Connection Scan).

Definitions (EVAL.md, frozen 2026-12-03; 'best' clarified in DECISIONS.md):
  service day     Wednesday 2026-12-09 (inside all three feeds' validity, no exceptions)
  deadlines       every 5 min, 08:00-10:00 (25 runs per target)
  typical         median over deadlines of (deadline - latest departure from the stop)
  best            min over deadlines of (journey arrival - latest departure): the fastest journey
  footpaths       between stops <= 400 m straight-line, walk = metres * 1.3 / 80 per minute
  change time     2 min when alighting at a non-target stop to board another vehicle
  tract value     min over stops within a 20-minute walk of (walk to stop + stop's minutes)

Outputs: site/data/stations.geojson, site/data/transit_lines.geojson,
         data/interim/tract_transit.csv
"""
from __future__ import annotations

import io
import json
import zipfile
from datetime import date

import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString, mapping

from common import INTERIM, RAW, SITE_DATA

SERVICE_DATE = date(2026, 12, 9)
DEADLINES = list(range(8 * 3600, 10 * 3600 + 1, 300))
MAX_TRIP_S = 3 * 3600
WALK_SPEED = 80.0  # m/min
DETOUR = 1.3
FOOT_MAX_M = 400.0
CHANGE_S = 120
TRACT_WALK_MAX_MIN = 20.0
UTM = 26910

FEEDS = {"bart": "bart.zip", "caltrain": "caltrain.zip", "muni": "muni.zip", "vta": "vta.zip"}
TARGETS = {
    "stanford": ("caltrain", "Palo Alto"),
    "berkeley": ("bart", "Downtown Berkeley"),
    "fidi": ("bart", "Montgomery Street"),
    "mtv": ("caltrain", "Mountain View"),
}


def read(z: zipfile.ZipFile, name: str) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(z.read(name)), dtype=str, encoding="utf-8-sig")


def hms(s: pd.Series) -> np.ndarray:
    p = s.str.strip().str.split(":", expand=True).astype(int)
    return (p[0] * 3600 + p[1] * 60 + p[2]).to_numpy()


def active_services(z: zipfile.ZipFile, d: date) -> set[str]:
    ymd = d.strftime("%Y%m%d")
    dow = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"][d.weekday()]
    act: set[str] = set()
    if "calendar.txt" in z.namelist():
        c = read(z, "calendar.txt")
        c = c[(c[dow] == "1") & (c["start_date"] <= ymd) & (c["end_date"] >= ymd)]
        act |= set(c["service_id"])
    if "calendar_dates.txt" in z.namelist():
        cd = read(z, "calendar_dates.txt")
        cd = cd[cd["date"] == ymd]
        act |= set(cd[cd["exception_type"] == "1"]["service_id"])
        act -= set(cd[cd["exception_type"] == "2"]["service_id"])
    return act


def station_name(feed: str, name: str) -> str:
    n = name.replace(" Caltrain Station", "").replace(" Station", "").replace(" Caltrain", "")
    for suffix in (" Northbound", " Southbound"):
        n = n.replace(suffix, "")
    return n.strip()


def load_feed(feed: str):
    z = zipfile.ZipFile(RAW / "gtfs" / FEEDS[feed])
    stops = read(z, "stops.txt")
    stops["stop_lat"] = stops["stop_lat"].astype(float)
    stops["stop_lon"] = stops["stop_lon"].astype(float)
    if "location_type" not in stops:
        stops["location_type"] = "0"
    if "parent_station" not in stops:
        stops["parent_station"] = np.nan
    stops["location_type"] = stops["location_type"].fillna("0")
    parents = stops[stops["location_type"] == "1"].set_index("stop_id")
    st = stops[stops["location_type"].isin(["0", ""])].copy()
    st["station_id"] = st["parent_station"].where(st["parent_station"].notna(), st["stop_id"])
    st["station_name"] = [
        station_name(feed, parents.loc[p, "stop_name"]) if p in parents.index else station_name(feed, n)
        for p, n in zip(st["station_id"], st["stop_name"])
    ]
    if feed != "muni":  # station coordinates = parent's when present
        st["st_lat"] = [parents.loc[p, "stop_lat"] if p in parents.index else la
                        for p, la in zip(st["station_id"], st["stop_lat"])]
        st["st_lon"] = [parents.loc[p, "stop_lon"] if p in parents.index else lo
                        for p, lo in zip(st["station_id"], st["stop_lon"])]
    st["key"] = feed + ":" + st["stop_id"]
    st["feed"] = feed

    services = active_services(z, SERVICE_DATE)
    trips = read(z, "trips.txt")
    trips = trips[trips["service_id"].isin(services)]
    routes = read(z, "routes.txt")
    stt = read(z, "stop_times.txt")[["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]]
    stt = stt[stt["trip_id"].isin(set(trips["trip_id"]))].copy()
    stt["arrival_time"] = stt["arrival_time"].where(stt["arrival_time"].notna() & (stt["arrival_time"].str.len() > 0), stt["departure_time"])
    stt["departure_time"] = stt["departure_time"].where(stt["departure_time"].notna() & (stt["departure_time"].str.len() > 0), stt["arrival_time"])
    stt = stt.dropna(subset=["arrival_time", "departure_time"])
    stt["arr"] = hms(stt["arrival_time"])
    stt["dep"] = hms(stt["departure_time"])
    stt["seq"] = stt["stop_sequence"].astype(int)
    stt = stt.sort_values(["trip_id", "seq"])
    stt["key"] = feed + ":" + stt["stop_id"]
    stt["trip"] = feed + ":" + stt["trip_id"]
    print(f"  {feed}: {len(services)} services, {trips.shape[0]} trips, {len(stt)} stop_times")
    return z, st, trips, routes, stt


def connections(stt: pd.DataFrame) -> pd.DataFrame:
    nxt = stt.shift(-1)
    same = nxt["trip"] == stt["trip"]
    c = pd.DataFrame({
        "u": stt["key"][same].values,
        "v": nxt["key"][same].values,
        "dep": stt["dep"][same].values,
        "arr": nxt["arr"][same].astype(int).values,
        "trip": stt["trip"][same].values,
    })
    lo, hi = min(DEADLINES) - MAX_TRIP_S, max(DEADLINES)
    return c[(c["dep"] >= lo) & (c["dep"] <= hi)]


def footpaths(stops: pd.DataFrame) -> dict[int, list[tuple[int, int]]]:
    """Incoming footpaths: fp_in[u] = [(w, walk_seconds)] meaning w -> u on foot."""
    xy = stops[["x", "y"]].to_numpy()
    from scipy.spatial import cKDTree  # noqa: PLC0415
    tree = cKDTree(xy)
    pairs = tree.query_pairs(FOOT_MAX_M, output_type="ndarray")
    fp_in: dict[int, list[tuple[int, int]]] = {}
    for a, b in pairs:
        d = float(np.hypot(*(xy[a] - xy[b])))
        sec = int(round(d * DETOUR / WALK_SPEED * 60)) + 30  # +30 s to find the platform
        fp_in.setdefault(a, []).append((b, sec))
        fp_in.setdefault(b, []).append((a, sec))
    return fp_in


def reverse_csa(conn, n_stops, targets_idx, deadline, fp_in, target_set):
    """Latest departure from every stop that still reaches a target stop by `deadline`.

    Returns (latest[n_stops], arrival_at_target[n_stops]); -inf where unreachable.
    """
    latest = np.full(n_stops, -np.inf)
    arr_t = np.full(n_stops, np.inf)
    for t in targets_idx:
        latest[t] = deadline
        arr_t[t] = deadline  # standing at the target: journey arrives "now"; fixed below
    for t in targets_idx:
        for w, sec in fp_in.get(t, ()):
            if deadline - sec > latest[w]:
                latest[w] = deadline - sec
                arr_t[w] = deadline
    trip_ok: dict[int, float] = {}
    U, V, DEP, ARR, TRIP = conn
    # scan connections by decreasing departure, only those departing at or before the deadline
    start = np.searchsorted(-DEP, -deadline, side="left")
    stop_dep = deadline - MAX_TRIP_S
    for i in range(start, len(DEP)):
        dep = DEP[i]
        if dep < stop_dep:
            break
        if dep > deadline:
            continue
        tr = TRIP[i]
        v = V[i]
        arr = ARR[i]
        reach = trip_ok.get(tr)
        if v in target_set:
            if arr <= deadline:
                cand = arr
                reach = cand if reach is None else min(reach, cand)
        else:
            if arr <= latest[v] - CHANGE_S:
                cand = arr_t[v]
                reach = cand if reach is None else min(reach, cand)
        if reach is None:
            continue
        trip_ok[tr] = reach
        u = U[i]
        if dep > latest[u] or (dep == latest[u] and reach < arr_t[u]):
            latest[u] = dep
            arr_t[u] = reach
            for w, sec in fp_in.get(u, ()):
                if dep - sec > latest[w]:
                    latest[w] = dep - sec
                    arr_t[w] = reach
    return latest, arr_t


def shapes_lines(z, trips, routes, feed) -> list[dict]:
    if "shapes.txt" not in z.namelist():
        return []
    sh = read(z, "shapes.txt")
    sh["lat"] = sh["shape_pt_lat"].astype(float)
    sh["lon"] = sh["shape_pt_lon"].astype(float)
    sh["seq"] = sh["shape_pt_sequence"].astype(int)
    tr = trips.dropna(subset=["shape_id"]).merge(routes, on="route_id")
    if feed in ("muni", "vta"):
        tr = tr[tr["route_type"].isin(["0", "5"])]  # light rail, streetcar, cable car only
    feats = []
    group_key = "route_short_name"
    for name, grp in tr.groupby(group_key):
        sids = grp["shape_id"].value_counts().index[:2]
        color = "#" + str(grp["route_color"].iloc[0]).strip() if "route_color" in grp else "#888"
        line_name = name
        if feed == "bart":
            line_name = name.split("-")[0] + " line"
        for sid in sids:
            pts = sh[sh["shape_id"] == sid].sort_values("seq")
            ls = LineString(list(zip(pts["lon"], pts["lat"]))).simplify(0.00005)
            feats.append({"type": "Feature", "geometry": mapping(ls),
                          "properties": {"system": feed, "name": line_name, "color": color,
                                         "route_type": grp["route_type"].iloc[0]}})
    if feed == "caltrain":  # one representative line is enough for Caltrain
        feats = sorted(feats, key=lambda f: -len(f["geometry"]["coordinates"]))[:1]
        feats[0]["properties"].update(name="Caltrain", color="#E31837")
    if feed == "bart":  # keep one shape per colour
        seen, keep = set(), []
        for f in sorted(feats, key=lambda f: -len(f["geometry"]["coordinates"])):
            if f["properties"]["name"] not in seen:
                seen.add(f["properties"]["name"])
                keep.append(f)
        feats = keep
    return feats


def main():
    all_stops, all_stt, lines = [], [], []
    for feed in FEEDS:
        z, st, trips, routes, stt = load_feed(feed)
        all_stops.append(st)
        all_stt.append(stt)
        lines += shapes_lines(z, trips, routes, feed)
    stops = pd.concat(all_stops, ignore_index=True)
    used = set(pd.concat(all_stt)["key"])
    stops = stops[stops["key"].isin(used)].reset_index(drop=True)
    g = gpd.GeoDataFrame(stops, geometry=gpd.points_from_xy(stops.stop_lon, stops.stop_lat), crs=4326).to_crs(UTM)
    stops["x"], stops["y"] = g.geometry.x.values, g.geometry.y.values
    idx = {k: i for i, k in enumerate(stops["key"])}

    conn = pd.concat([connections(s) for s in all_stt], ignore_index=True)
    conn = conn[conn["u"].isin(idx) & conn["v"].isin(idx)].reset_index(drop=True)
    # descending departure; ties broken so later hops of the same trip are scanned first
    conn["ord"] = np.arange(len(conn))
    conn = conn.iloc[np.lexsort((-conn["ord"].to_numpy(), -conn["dep"].to_numpy()))]
    trip_codes = {t: i for i, t in enumerate(conn["trip"].unique())}
    C = (conn["u"].map(idx).to_numpy(), conn["v"].map(idx).to_numpy(),
         conn["dep"].to_numpy(), conn["arr"].to_numpy(), conn["trip"].map(trip_codes).to_numpy())
    print(f"  stops in graph: {len(stops)}, connections in window: {len(conn)}")
    fp_in = footpaths(stops)
    print(f"  footpaths: {sum(len(v) for v in fp_in.values())}")

    typical, best = {}, {}
    per_deadline = {}
    for tname, (feed, sname) in TARGETS.items():
        tmask = (stops["feed"] == feed) & (stops["station_name"] == sname)
        tidx = list(np.flatnonzero(tmask.to_numpy()))
        assert tidx, f"target {sname} not found in {feed}"
        tset = set(tidx)
        mins = np.full((len(DEADLINES), len(stops)), np.nan)
        rides = np.full((len(DEADLINES), len(stops)), np.nan)
        for k, D in enumerate(DEADLINES):
            latest, arr_t = reverse_csa(C, len(stops), tidx, D, fp_in, tset)
            ok = np.isfinite(latest)
            mins[k, ok] = (D - latest[ok]) / 60.0
            rides[k, ok] = (arr_t[ok] - latest[ok]) / 60.0
        mins[:, tidx] = 0.0
        rides[:, tidx] = 0.0
        typical[tname] = np.nanmedian(np.where(np.isnan(mins), np.inf, mins), axis=0)
        typical[tname][~np.isfinite(typical[tname])] = np.nan
        best[tname] = np.nanmin(np.where(np.isnan(rides), np.inf, rides), axis=0)
        best[tname][~np.isfinite(best[tname])] = np.nan
        per_deadline[tname] = mins
        print(f"  target {tname}: reachable stops {np.isfinite(typical[tname]).sum()} / {len(stops)}")

    # --- Stations (BART + Caltrain parents)
    rail = stops[stops["feed"].isin(["bart", "caltrain"])].copy()
    rail["i"] = rail.index
    feats = []
    for (feed, sid), grp in rail.groupby(["feed", "station_id"]):
        ii = grp["i"].to_numpy()
        props = {"id": f"{feed}:{sid}", "name": grp["station_name"].iloc[0], "system": feed}
        for t in TARGETS:
            props[f"min_{t}"] = None if np.all(np.isnan(typical[t][ii])) else round(float(np.nanmin(typical[t][ii])), 1)
            props[f"best_{t}"] = None if np.all(np.isnan(best[t][ii])) else round(float(np.nanmin(best[t][ii])), 1)
        lat, lon = float(grp["st_lat"].iloc[0]), float(grp["st_lon"].iloc[0])
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
                      "properties": props})
    (SITE_DATA / "stations.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    (SITE_DATA / "transit_lines.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": lines}))
    print(f"  stations: {len(feats)}; lines: {len(lines)}")

    # --- Tracts: walk to the best stop within 20 minutes, per deadline, then median / min
    tracts = gpd.read_file(INTERIM / "tracts.gpkg", ignore_geometry=True)
    from scipy.spatial import cKDTree  # noqa: PLC0415
    tree = cKDTree(stops[["x", "y"]].to_numpy())
    radius = TRACT_WALK_MAX_MIN * WALK_SPEED / DETOUR
    txy = tracts[["rep_x", "rep_y"]].to_numpy()
    sxy = stops[["x", "y"]].to_numpy()
    neigh = tree.query_ball_point(txy, radius)
    out = pd.DataFrame({"GEOID": tracts["GEOID"]})
    for t in TARGETS:
        typ_vals, best_vals = [], []
        M = per_deadline[t]
        for j, nb in enumerate(neigh):
            if not nb:
                typ_vals.append(np.nan); best_vals.append(np.nan); continue
            nb = np.array(nb)
            walk = np.hypot(*(sxy[nb] - txy[j]).T) * DETOUR / WALK_SPEED
            tot = M[:, nb] + walk[None, :]
            per_d = np.nanmin(np.where(np.isnan(tot), np.inf, tot), axis=1)
            per_d = per_d[np.isfinite(per_d)]
            typ_vals.append(float(np.median(per_d)) if len(per_d) else np.nan)
            bt = best[t][nb] + walk
            best_vals.append(float(np.nanmin(bt)) if np.isfinite(bt).any() else np.nan)
        out[f"min_{t}"] = np.round(typ_vals, 1)
        out[f"best_{t}"] = np.round(best_vals, 1)
    # walk minutes to nearest BART / Caltrain station (straight-line x 1.3 / 80)
    for feed in ("bart", "caltrain"):
        sub = rail[rail["feed"] == feed].drop_duplicates("station_id")
        sg = gpd.GeoDataFrame(sub, geometry=gpd.points_from_xy(sub.st_lon, sub.st_lat), crs=4326).to_crs(UTM)
        tr2 = cKDTree(np.c_[sg.geometry.x, sg.geometry.y])
        d, k = tr2.query(txy)
        out[f"walk_{feed}_min"] = np.round(d * DETOUR / WALK_SPEED, 1)
        out[f"nearest_{feed}"] = sub["station_name"].to_numpy()[k]
    out.to_csv(INTERIM / "tract_transit.csv", index=False)
    print(f"  tracts with a Stanford time: {out['min_stanford'].notna().sum()} / {len(out)}")


if __name__ == "__main__":
    main()
