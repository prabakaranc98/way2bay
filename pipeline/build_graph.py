"""Rail edges for the Bay graph (C06): station to station riding minutes from the BART and Caltrain timetables.

    .venv/bin/python pipeline/build_graph.py   ->  site/data/rail_edges.json, site/data/parquet/rail_edges.parquet

For each pair of consecutive stops on a weekday trip departing 07:00-10:00 (service day 2026-12-09, as the transit
model), the riding minutes are the median over trips; `trips` counts them (both directions are separate edges).
GTFS stops are mapped to way2bay's published stations by system and nearest coordinates (within 400 m). Transfers
join a BART and a Caltrain station within 500 m: walking minutes (straight line × 1.3 at 80 m/min) + 2 min to change.
"""
from __future__ import annotations

import json
import math

import pandas as pd

from build_transit import load_feed
from common import SITE_DATA

WINDOW = (7 * 3600, 10 * 3600)
CHANGE_MIN = 2.0


def metres(lon1, lat1, lon2, lat2):
    r = math.pi / 180
    a = math.sin((lat2 - lat1) * r / 2) ** 2 + math.cos(lat1 * r) * math.cos(lat2 * r) * math.sin((lon2 - lon1) * r / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def main():
    stations = pd.read_parquet(SITE_DATA / "parquet" / "stations.parquet")
    edges = []
    for feed in ("bart", "caltrain"):
        _, st, _, _, stt = load_feed(feed)
        ours = stations[stations["system"] == feed]
        lon_col, lat_col = ("st_lon", "st_lat") if "st_lon" in st else ("stop_lon", "stop_lat")
        mapping = {}
        for key, lon, lat in zip(st["key"], st[lon_col], st[lat_col]):
            d = ours.apply(lambda s: metres(lon, lat, s["lon"], s["lat"]), axis=1)
            if len(d) and d.min() <= 400:
                mapping[key] = ours.loc[d.idxmin(), "id"]
        nxt = stt.shift(-1)
        same = (nxt["trip"] == stt["trip"]) & (stt["dep"] >= WINDOW[0]) & (stt["dep"] <= WINDOW[1])
        pairs = pd.DataFrame({"u": stt["key"][same].map(mapping).values, "v": nxt["key"][same].map(mapping).values,
                              "minutes": (nxt["arr"][same].astype(int).values - stt["dep"][same].values) / 60.0})
        pairs = pairs.dropna()
        pairs = pairs[pairs["u"] != pairs["v"]]
        agg = pairs.groupby(["u", "v"]).agg(minutes=("minutes", "median"), trips=("minutes", "size")).reset_index()
        agg["kind"], agg["system"] = "ride", feed
        edges.append(agg)
        print(f"  {feed}: {len(agg)} ride edges between {agg['u'].nunique()} stations (from {len(mapping)} mapped stops)")
    rides = pd.concat(edges, ignore_index=True)
    rides["minutes"] = rides["minutes"].round(1)
    bart, cal = stations[stations["system"] == "bart"], stations[stations["system"] == "caltrain"]
    transfers = []
    for _, b in bart.iterrows():
        for _, c in cal.iterrows():
            m = metres(b["lon"], b["lat"], c["lon"], c["lat"])
            if m <= 500:
                w = round(m * 1.3 / 80 + CHANGE_MIN, 1)
                transfers += [{"u": b["id"], "v": c["id"], "minutes": w, "trips": None, "kind": "transfer", "system": "walk"},
                              {"u": c["id"], "v": b["id"], "minutes": w, "trips": None, "kind": "transfer", "system": "walk"}]
    allf = pd.concat([rides, pd.DataFrame(transfers)], ignore_index=True)
    allf.to_parquet(SITE_DATA / "parquet" / "rail_edges.parquet", index=False)
    rules = {"window": "weekday trips departing 07:00-10:00, service day 2026-12-09", "minutes": "median riding minutes between consecutive stops",
             "transfer": f"BART and Caltrain stations within 500 m: walking minutes + {CHANGE_MIN} min to change", "source": "BART and Caltrain GTFS"}
    (SITE_DATA / "rail_edges.json").write_text(json.dumps({"rules": rules, "edges": allf.where(allf.notna(), None).to_dict("records")}, indent=0))
    print(f"rail graph: {len(rides)} ride edges, {len(transfers)} transfer edges -> site/data/rail_edges.json, parquet/rail_edges.parquet")


if __name__ == "__main__":
    main()
