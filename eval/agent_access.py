"""A05 (eval/questions_v2.yaml): SQL over HTTP for agents with DuckDB, on the deployed site.

Pass: DuckDB queries against the published Parquet files answer the 5 fixed D05 questions identically to the
published JSON files, row counts agree, and a filtered query fetches fewer bytes than the whole file (HTTP
range requests). Both sides are read from the deployed site, so this checks what an agent on the internet gets.

Run: .venv/bin/python eval/agent_access.py [https://pracha.me/way2bay/site/]
Needs DuckDB's httpfs extension (installed on first run from DuckDB's extension repository).
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://pracha.me/way2bay/site/").rstrip("/") + "/"
UA = {"User-Agent": "way2bay-eval/1.0"}


def get_json(name):
    with urllib.request.urlopen(urllib.request.Request(BASE + "data/" + name, headers=UA), timeout=60) as r:
        return json.loads(r.read())


def connect():
    con = duckdb.connect()
    try:
        con.execute("LOAD httpfs")
    except duckdb.Error:
        con.execute("INSTALL httpfs")
        con.execute("LOAD httpfs")
    return con


def P(t):
    return f"'{BASE}data/parquet/{t}.parquet'"


def main():
    ai = get_json("ai_companies.json")["companies"]
    living = [f["properties"] for f in get_json("living.geojson")["features"]]
    G = get_json("getaways.json")["getaways"]
    rooms = [f["properties"] for f in get_json("rooms.geojson")["features"]]
    W = get_json("waymo.json")
    places_n = len(get_json("places.geojson")["features"])
    berk = sorted(r["hud_0br"] for r in rooms if r.get("city") == "Berkeley" and r.get("hud_0br") is not None)
    med = (berk[len(berk) // 2] + berk[(len(berk) - 1) // 2]) / 2 if berk else None

    con = connect()
    one = lambda sql: con.execute(sql).fetchone()[0]
    qs = {  # the five D05 questions: (Parquet over HTTP, JSON over HTTP)
        "seed AI companies": (one(f"SELECT count(*) FROM {P('ai_companies')} WHERE stage = 'seed'"), sum(c["stage"] == "seed" for c in ai)),
        "pharmacies in SF": (one(f"SELECT count(*) FROM {P('living')} WHERE cat = 'pharmacy' AND in_sf"),
                             sum(p["cat"] == "pharmacy" and bool(p.get("in_sf")) for p in living)),
        "day-trip getaways": (one(f"SELECT count(*) FROM {P('getaways')} WHERE trip = 'day'"), sum(g["trip"] == "day" for g in G)),
        "median HUD studio, Berkeley ZIPs": (one(f"SELECT median(hud_0br) FROM {P('rooms')} WHERE city = 'Berkeley'"), med),
        "Waymo cities": (one(f"SELECT count(*) FROM {P('waymo_cities')}"), len(W["cities"])),
    }
    counts = {t: (one(f"SELECT count(*) FROM {P(t)}"), n) for t, n in
              [("places", places_n), ("living", len(living)), ("getaways", len(G)), ("ai_companies", len(ai))]}

    # Bytes: a fresh connection (no metadata cache), HTTP logging on, one filtered and projected query.
    con2 = connect()
    con2.execute("CALL enable_logging('HTTP')")
    t0 = time.time()
    rows = con2.execute(f"SELECT name FROM {P('places')} WHERE cat = 'books' ORDER BY name LIMIT 5").fetchall()
    secs = time.time() - t0
    log = con2.execute("SELECT request.type, response.status, response.headers FROM duckdb_logs_parsed('HTTP')").fetchall()
    hdr = lambda h, k: next((v for kk, v in (h or {}).items() if kk.lower() == k), None)
    fetched = sum(int(hdr(h, "content-length") or 0) for typ, _, h in log if typ == "GET")
    ranged = sum(str(st).endswith("206") or "Partial" in str(st) for typ, st, _ in log if typ == "GET")
    with urllib.request.urlopen(urllib.request.Request(BASE + "data/parquet/places.parquet", method="HEAD", headers=UA), timeout=60) as r:
        size = int(r.headers["Content-Length"])
    bytes_ok = 0 < fetched < size and ranged > 0
    # What a column-pruning reader would need: the compressed chunks of the two columns the query touches.
    needed = con2.execute(f"SELECT sum(total_compressed_size) FROM parquet_metadata({P('places')}) "
                          "WHERE path_in_schema IN ('name', 'cat')").fetchone()[0]

    ok = all(a == b for a, b in qs.values()) and all(a == b for a, b in counts.values()) and bytes_ok
    res = {"item": "A05", "base": BASE, "ok": ok, "duckdb": duckdb.__version__, "run_at": time.strftime("%Y-%m-%d %H:%M"),
           "queries": qs, "row_counts": counts,
           "filtered_query": {"sql": "SELECT name FROM places WHERE cat = 'books' ORDER BY name LIMIT 5", "rows": [r[0] for r in rows],
                              "http_requests": [[t, str(s)] for t, s, _ in log], "bytes_fetched": fetched, "file_bytes": size,
                              "ranged_gets": ranged, "seconds": round(secs, 2), "needed_column_bytes": needed, "ok": bytes_ok,
                              "note": "DuckDB 2.0 prefetches small Parquet files whole; with disable_parquet_prefetching it made "
                                      "63 range requests totalling 650,453 bytes (2026-12-07)"}}
    out = ROOT / "eval" / "results" / "a05_live.json"
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    for k, (a, b) in {**qs, **{f"rows {t}": v for t, v in counts.items()}}.items():
        print(f"{'ok  ' if a == b else 'FAIL'} {k}: parquet {a} | json {b}")
    print(f"{'ok  ' if bytes_ok else 'FAIL'} filtered query fetched {fetched:,} of {size:,} bytes in {ranged} range request(s), "
          f"{secs:.1f}s; the columns it needs are {needed:,} bytes")
    print(f"A05 {'PASS' if ok else 'FAIL'} -> {out.relative_to(ROOT)}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
