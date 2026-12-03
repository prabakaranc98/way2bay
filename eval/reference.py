"""Score eval/results/answers.json against references computed independently from raw sources.

Independence: nothing here imports the pipeline. References come from raw files in data/raw/
(ACS psv, TIGER zips, GTFS zips, OSM extract JSON, DataSF neighborhoods), fresh DataSF API
queries (cached in eval/reference_cache/), or fixed published values written in questions.yaml.

Run: .venv/bin/python eval/reference.py   (after `node eval/answers.mjs`)
"""
from __future__ import annotations

import gzip
import io
import json
import math
import sys
import zipfile
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
import shapely
import yaml
from pyproj import Geod

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CACHE = ROOT / "eval" / "reference_cache"
CACHE.mkdir(exist_ok=True)
GEOD = Geod(ellps="WGS84")
UA = {"User-Agent": "way2bay-eval/0.1 (open-data map build)"}
SERVICE = "20261209"
DOW = "wednesday"

A = json.loads((ROOT / "eval" / "results" / "answers.json").read_text())["questions"]
P = json.loads((ROOT / "eval" / "results" / "answers.json").read_text())["paraphrases"]
QS = yaml.safe_load((ROOT / "eval" / "questions.yaml").read_text())
PARA = yaml.safe_load((ROOT / "eval" / "paraphrases.yaml").read_text())


# ----------------------------------------------------------------- helpers
def hav(lon1, lat1, lon2, lat2):
    r = math.pi / 180
    a = math.sin((lat2 - lat1) * r / 2) ** 2 + math.cos(lat1 * r) * math.cos(lat2 * r) * math.sin((lon2 - lon1) * r / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def jaccard(a, b):
    a, b = set(a), set(b)
    return 1.0 if not a and not b else len(a & b) / len(a | b)


def geo_km2(geom):
    return abs(GEOD.geometry_area_perimeter(geom)[0]) / 1e6


_nb = None
def neighborhoods():
    global _nb
    if _nb is None:
        _nb = gpd.read_file(RAW / "sf" / "analysis_neighborhoods.geojson").to_crs(4326)
    return _nb


def sf_union():
    return shapely.union_all(neighborhoods().geometry.values)


def acs(table):
    df = pd.read_csv(RAW / "census" / f"acs5y2024_{table}_bay_tracts.psv", sep="|", dtype=str)
    df["GEOID"] = df["GEO_ID"].str[-11:]
    return df.set_index("GEOID").drop(columns="GEO_ID").apply(pd.to_numeric, errors="coerce")


_tr = None
def tracts_rep():
    """Bay tracts with representative points, computed here (UTM 10N), not read from the pipeline."""
    global _tr
    if _tr is None:
        g = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2024_06_tract_500k.zip'}")
        g = g[g["COUNTYFP"].isin(["001", "013", "041", "055", "075", "081", "085", "095", "097"])].to_crs(26910)
        rp = g.representative_point().to_crs(4326)
        _tr = pd.DataFrame({"GEOID": g["GEOID"].values, "COUNTYFP": g["COUNTYFP"].values, "lon": rp.x.values, "lat": rp.y.values})
    return _tr


def sf_tract_to_nb():
    t = tracts_rep()
    t = t[t.COUNTYFP == "075"]
    pts = gpd.GeoDataFrame(t, geometry=gpd.points_from_xy(t.lon, t.lat), crs=4326)
    j = gpd.sjoin(pts, neighborhoods()[["nhood", "geometry"]], predicate="within")
    return j.set_index("GEOID")["nhood"]


def gtfs(feed):
    return zipfile.ZipFile(RAW / "gtfs" / f"{feed}.zip")


def gread(z, n):
    return pd.read_csv(io.BytesIO(z.read(n)), dtype=str, encoding="utf-8-sig")


def to_s(t):
    h, m, s = (int(x) for x in t.strip().split(":"))
    return h * 3600 + m * 60 + s


def direct_min(feed, from_parent, to_parent, lo="07:00:00", hi="10:00:00"):
    """Min in-vehicle minutes over single trips (no transfers) departing from_parent in [lo, hi]."""
    z = gtfs(feed)
    stops = gread(z, "stops.txt")
    par = stops.set_index("stop_id")["parent_station"].fillna(stops.set_index("stop_id").index.to_series())
    cal = gread(z, "calendar.txt")
    svc = set(cal[(cal[DOW] == "1") & (cal.start_date <= SERVICE) & (cal.end_date >= SERVICE)].service_id)
    if "calendar_dates.txt" in z.namelist():
        cd = gread(z, "calendar_dates.txt")
        cd = cd[cd.date == SERVICE]
        svc |= set(cd[cd.exception_type == "1"].service_id)
        svc -= set(cd[cd.exception_type == "2"].service_id)
    trips = set(gread(z, "trips.txt").query("service_id in @svc").trip_id)
    st = gread(z, "stop_times.txt")
    st = st[st.trip_id.isin(trips)].copy()
    st["parent"] = st.stop_id.map(par)
    st["seq"] = st.stop_sequence.astype(int)
    a = st[st.parent == from_parent][["trip_id", "seq", "departure_time"]]
    b = st[st.parent == to_parent][["trip_id", "seq", "arrival_time"]]
    m = a.merge(b, on="trip_id", suffixes=("_a", "_b"))
    m = m[m.seq_a < m.seq_b]
    m["dep"] = m.departure_time.map(to_s)
    m["arr"] = m.arrival_time.map(to_s)
    m = m[(m.dep >= to_s(lo)) & (m.dep <= to_s(hi))]
    return None if m.empty else float((m.arr - m.dep).min()) / 60


def soql(name, params):
    p = CACHE / f"{name}.json"
    if not p.exists():
        r = requests.get("https://data.sfgov.org/resource/wg3w-h783.json", params=params, headers=UA, timeout=120)
        r.raise_for_status()
        p.write_text(r.text)
    return pd.DataFrame(json.loads(p.read_text()))


WHERE = "incident_datetime >= '2025-12-01T00:00:00' AND incident_datetime < '2026-12-01T00:00:00'"


def osm(theme):
    return json.loads((RAW / "osm" / f"{theme}.json").read_text())["elements"]


def ll(e):
    return (e.get("lon", e.get("center", {}).get("lon")), e.get("lat", e.get("center", {}).get("lat")))


def gtfs_parent_coords(feed, parent):
    s = gread(gtfs(feed), "stops.txt").set_index("stop_id")
    return float(s.loc[parent, "stop_lon"]), float(s.loc[parent, "stop_lat"])


# ----------------------------------------------------------------- checks
R = {}
def check(qid, passed, detail):
    R[qid] = {"pass": bool(passed), "detail": detail}


def q01_q04():
    co = gpd.read_file(f"zip://{RAW / 'census' / 'cb_2024_us_county_500k.zip'}")
    aland = {g: float(co.loc[co.GEOID == g, "ALAND"].iloc[0]) / 1e6 for g in ["06075", "36061"]}
    v = A["Q01"]["answer"]["value"]
    e_sf = abs(v["sf_land_km2_neighborhoods"] - aland["06075"]) / aland["06075"]
    e_mn = abs(v["manhattan_km2_source"] - aland["36061"]) / aland["36061"]
    check("Q01", e_sf <= 0.05 and e_mn <= 0.05 and abs(v["manhattan_km2_moved"] - v["manhattan_km2_source"]) / v["manhattan_km2_source"] <= 0.01,
          f"SF {v['sf_land_km2_neighborhoods']} km² vs ALAND {aland['06075']:.2f} ({e_sf:.1%}); Manhattan {v['manhattan_km2_source']} vs {aland['36061']:.2f} ({e_mn:.1%})")
    bor = gpd.read_file(RAW / "nyc" / "borough_boundaries.geojson").to_crs(4326)
    col = "boroname" if "boroname" in bor.columns else [c for c in bor.columns if "name" in c.lower()][0]
    src = geo_km2(shapely.union_all(bor[bor[col].str.lower() == "manhattan"].geometry.values))
    a = A["Q04"]["answer"]
    errs = []
    for k in ("at_sf", "at_oakland"):
        g = shapely.geometry.shape({"type": "MultiPolygon", "coordinates": a[k]})
        errs.append(abs(geo_km2(g) - src) / src)
    check("Q04", a["kind"] == "layer" and max(errs) <= 0.01, f"source {src:.2f} km²; browser rebuild error at SF {errs[0]:.3%}, at Oakland {errs[1]:.3%}")


def q02():
    v = A["Q02"]["answer"]["value"]
    ok = v.get("name") and "davidson" in v["name"].lower() and abs(v["elev_m"] - 282) <= 10
    check("Q02", ok, f"{v.get('name')} {v['elev_m']} m (published 928 ft = 282.9 m)")


def q03():
    names = A["Q03"]["answer"]["names"]
    steep3, flat8 = names[-3:], names[:8]
    prior = {"Financial District/South Beach", "Mission Bay", "South of Market", "Mission", "Marina"}
    ok = "Twin Peaks" in steep3 and len(prior & set(flat8)) >= 3
    check("Q03", ok, f"steepest 3 {steep3}; {len(prior & set(flat8))}/5 prior-flat in flattest 8")


def q05_q19():
    t2n = sf_tract_to_nb()
    rent, ten, race = acs("b25064"), acs("b25003"), acs("b03002")
    df = pd.DataFrame({"nb": t2n, "rent": rent["B25064_E001"], "renters": ten["B25003_E003"]}).dropna(subset=["nb"])
    df = df[(df.rent >= 0) & (df.renters > 0)]
    w = df.groupby("nb").apply(lambda d: np.average(d.rent, weights=d.renters), include_groups=False).sort_values()
    ref5 = list(w.index[:5])
    site5 = A["Q05"]["answer"]["names"][:5]
    check("Q05", set(ref5) == set(site5), f"reference {ref5}; site {site5}")
    cols = {"h": "B03002_E012", "w": "B03002_E003", "b": "B03002_E004", "a": "B03002_E006", "o": "B03002_E008", "t": "B03002_E009"}
    rr = race.loc[race.index.isin(t2n.index)].copy()
    g = pd.DataFrame({k: rr[c].clip(lower=0) for k, c in cols.items()})
    g["n"] = rr["B03002_E005"].clip(lower=0) + rr["B03002_E007"].clip(lower=0)
    g["nb"] = t2n
    s = g.groupby("nb").sum()
    p = s.div(s.sum(axis=1), axis=0)
    simpson = (1 - (p ** 2).sum(axis=1)).sort_values(ascending=False)
    ref3 = list(simpson.index[:3])
    site3 = A["Q19"]["answer"]["names"][:3]
    check("Q19", set(ref3) == set(site3), f"reference {ref3} ({', '.join(f'{x:.3f}' for x in simpson.values[:3])}); site {site3}")


def q06():
    rows = {r["place"]: r for r in A["Q06"]["answer"]["value"]["rows"]}
    ok = rows.get("Palo Alto", {}).get("studio") == 3125 and rows.get("San Mateo", {}).get("studio") == 2450 and "2026" in A["Q06"]["answer"]["value"]["as_of"]
    check("Q06", ok, f"Palo Alto {rows.get('Palo Alto', {}).get('studio')}, San Mateo {rows.get('San Mateo', {}).get('studio')}")


def q07():
    t = tracts_rep().set_index("GEOID")
    rent = acs("b25064")["B25064_E001"]
    s = gread(gtfs("caltrain"), "stops.txt")
    par = s[s.location_type == "1"]
    # only stations with weekday service, as a rider would count them
    stt = gread(gtfs("caltrain"), "stop_times.txt")
    served = set(s.set_index("stop_id").loc[stt.stop_id.unique(), "parent_station"].dropna())
    par = par[par.stop_id.isin(served)]
    pts = list(zip(par.stop_lon.astype(float), par.stop_lat.astype(float)))
    ref = set()
    for gid, r in t.iterrows():
        rv = rent.get(gid)
        if rv is None or not (0 <= rv < 2500):
            continue
        d = min(hav(r.lon, r.lat, x, y) for x, y in pts)
        if d * 1.3 / 80 <= 15:
            ref.add(gid)
    site = set(A["Q07"]["answer"]["ids"])
    j = jaccard(ref, site)
    check("Q07", j >= 0.95, f"Jaccard {j:.3f} (reference {len(ref)}, site {len(site)}; only-ref {sorted(ref - site)[:5]}, only-site {sorted(site - ref)[:5]})")


def q08_q09_q11_q12():
    d08 = direct_min("caltrain", "san_francisco", "palo_alto")
    a = A["Q08"]["answer"]
    check("Q08", a["best"] is not None and abs(a["best"] - d08) <= 1 and a["typical"] <= 75,
          f"site best {a['best']} / typical {a['typical']} min; direct GTFS {d08:.1f} min")
    d09 = direct_min("bart", "EMBR", "DBRK")
    a = A["Q09"]["answer"]
    check("Q09", a["best"] is not None and abs(a["best"] - d09) <= 1 and 19 <= a["best"] <= 28,
          f"site best {a['best']} / typical {a['typical']} min; direct GTFS {d09:.1f} min; published 22-25")
    leg1 = direct_min("bart", "GLEN", "MLBR")
    leg2 = direct_min("caltrain", "place_MLBR", "palo_alto")
    a = A["Q11"]["answer"]
    lb = (leg1 or 0) + (leg2 or 0)
    check("Q11", a["best"] is not None and lb <= a["best"] <= 95,
          f"site best {a['best']} / typical {a['typical']} min; lower bound {leg1:.1f}+{leg2:.1f}={lb:.1f}")
    s = gread(gtfs("caltrain"), "stops.txt")
    ref = {"caltrain:palo_alto"}
    for pid in s[s.location_type == "1"].stop_id:
        if pid == "palo_alto":
            continue
        m = direct_min("caltrain", pid, "palo_alto")
        if m is not None and m <= 30:
            ref.add(f"caltrain:{pid}")
    site = set(A["Q12"]["answer"]["ids"])
    check("Q12", ref == site, f"reference {sorted(ref)}; site {sorted(site)}")


def q10():
    rows = A["Q10"]["answer"]["rows"]
    names = {r["name"] for r in rows}
    consistent = all(r["min_stanford"] <= 60 and r["min_berkeley"] <= 60 for r in rows)
    ok = consistent and ({"South of Market", "Mission Bay"} & names) and "Sunset/Parkside" not in names
    check("Q10", ok, f"{len(rows)} neighborhoods, consistent={consistent}: {sorted(names)}")


def q13_q14():
    nb = neighborhoods()
    area = {r.nhood: geo_km2(r.geometry) for r in nb.itertuples()}
    tot = soql("q13_distinct_by_nhood", {"$select": "analysis_neighborhood, count(distinct incident_id) AS n", "$where": WHERE,
                                         "$group": "analysis_neighborhood", "$limit": 1000}).dropna(subset=["analysis_neighborhood"])
    tot["d"] = tot.n.astype(int) / tot.analysis_neighborhood.map(area)
    ref3 = list(tot.sort_values("d", ascending=False).analysis_neighborhood[:3])
    site3 = A["Q13"]["answer"]["names"][:3]
    check("Q13", set(ref3) == set(site3), f"reference {ref3}; site {site3}")
    cb = soql("q14_larceny_from_vehicle", {"$select": "analysis_neighborhood, count(distinct incident_id) AS n",
                                           "$where": WHERE + " AND incident_subcategory = 'Larceny - From Vehicle'",
                                           "$group": "analysis_neighborhood", "$limit": 1000}).dropna(subset=["analysis_neighborhood"])
    cb["n"] = cb.n.astype(int)
    ref3 = list(cb.sort_values("n", ascending=False).analysis_neighborhood[:3])
    site3 = A["Q14"]["answer"]["names"][:3]
    check("Q14", set(ref3) == set(site3), f"reference ('Larceny - From Vehicle' only) {ref3}; site (both vehicle subcategories) {site3}")


def q15():
    top10 = A["Q15"]["answer"]["names"][:10]
    hits = {
        "Sunset": any("Sunset" in n for n in top10), "Richmond": any("Richmond" in n for n in top10),
        "Noe Valley": "Noe Valley" in top10, "Glen Park": "Glen Park" in top10,
    }
    check("Q15", sum(hits.values()) >= 3, f"{sum(hits.values())}/4 owner calm areas in calm top 10 {hits}; top 10 = {top10}")


def q16():
    top = (A["Q16"]["e2e_answer"].get("top") or A["Q16"]["answer"].get("top") or [{}])[0]
    d = hav(top.get("lon", 0), top.get("lat", 0), -122.4066, 37.7976)
    check("Q16", "city lights" in (top.get("name") or "").lower() and d <= 100, f"top '{top.get('name')}' {d:.0f} m from reference")


def in_sf_mask(lonlat):
    u = sf_union()
    return shapely.contains_xy(u, np.array([p[0] for p in lonlat]), np.array([p[1] for p in lonlat]))


def q17_q18_q22_q23():
    books = [e for e in osm("culture") if e.get("tags", {}).get("shop") == "books"]
    m = in_sf_mask([ll(e) for e in books])
    ref = int(m.sum())
    site = A["Q17"]["answer"]["n"]
    unnamed = sum(1 for e, k in zip(books, m) if k and not e["tags"].get("name"))
    check("Q17", ref == site, f"reference {ref} OSM shop=books in SF ({unnamed} unnamed); site {site}")
    lon0, lat0 = gtfs_parent_coords("bart", "24TH")
    ref = {f"osm:{e['type']}/{e['id']}" for e in books if hav(lon0, lat0, *ll(e)) <= 615.38}
    site = {i for i in A["Q18"]["answer"]["ids"]}
    check("Q18", ref == site, f"reference {len(ref)}, site {len(site)}; only-ref {sorted(ref - site)}; only-site {sorted(site - ref)}")
    out = [e for e in osm("outdoors") if e.get("tags", {}).get("tourism") == "viewpoint"
           or (e.get("tags", {}).get("natural") == "peak" and e["tags"].get("name"))]
    m = in_sf_mask([ll(e) for e in out])
    ref_n = int(m.sum())
    names = " | ".join(A["Q22"]["answer"]["names"]).lower()
    want = {"twin peaks": "twin peak" in names or "eureka peak" in names or "noe peak" in names,
            "mount davidson": "davidson" in names, "bernal heights": "bernal" in names}
    check("Q22", ref_n == A["Q22"]["answer"]["n"] and all(want.values()),
          f"reference {ref_n}, site {A['Q22']['answer']['n']}; named {want}")
    lon0, lat0 = gtfs_parent_coords("caltrain", "san_francisco")
    cafes = [e for e in osm("food") if e.get("tags", {}).get("amenity") == "cafe"]
    ref = {f"osm:{e['type']}/{e['id']}" for e in cafes if hav(lon0, lat0, *ll(e)) <= 615.38}
    site = set(A["Q23"]["answer"]["ids"])
    unnamed = {f"osm:{e['type']}/{e['id']}" for e in cafes if not e["tags"].get("name")} & ref
    check("Q23", ref == site, f"reference {len(ref)} ({len(unnamed)} unnamed), site {len(site)}; only-ref {len(ref - site)}, only-site {len(site - ref)}")


def q20():
    n = acs("b05012")
    out = {}
    for name, cf in [("San Francisco", "075"), ("Santa Clara County", "085")]:
        sub = n[n.index.str[2:5] == cf]
        out[name] = sub["B05012_E003"].clip(lower=0).sum() / sub["B05012_E001"].clip(lower=0).sum()
    site = {r["place"]: r["share"] for r in A["Q20"]["answer"]["value"]}
    ok = all(site.get(k) is not None and abs(site[k] - v) <= 0.001 for k, v in out.items())
    check("Q20", ok, f"reference {{{', '.join(f'{k}: {v:.4f}' for k, v in out.items())}}}; site {site}")


def q21():
    rows = A["Q21"]["answer"]["rows"]
    want = ["Noisebridge", "Frontier Tower", "Gray Area", "The Interval", "AGI House SF"]
    found = {w: any(w.lower() in r["name"].lower() and (r["id"].startswith("osm:") or (r.get("source_id") or "").startswith("osm:")) for r in rows) for w in want}
    check("Q21", sum(found.values()) >= 4, f"{sum(found.values())}/5 {found}")


def q24():
    """Planner v2 (DECISIONS.md 2026-12-03): candidates have a transit time, are not Census
    special land-use tracts (98xx), have >= 500 residents; criteria scaled p5..p95 and clipped."""
    tr = json.loads((ROOT / "site" / "data" / "tracts.geojson").read_text())["features"]
    df = pd.DataFrame([f["properties"] for f in tr])
    crit = {"rent_median": "low", "min_stanford": "low", "min_berkeley": "low", "calm": "high"}
    c = df[df.min_stanford.notna() & (df.id.str[5:7] != "98") & (df["pop"].fillna(0) >= 500)].dropna(subset=list(crit)).copy()
    score = 0
    for f, better in crit.items():
        v = np.sort(c[f].to_numpy())
        q = lambda x: v[min(len(v) - 1, max(0, int(np.floor(x * (len(v) - 1) + 0.5))))]
        lo, hi = q(0.05), q(0.95)
        n = ((c[f] - lo) / (hi - lo)).clip(0, 1)
        score = score + (1 - n if better == "low" else n)
    c["score"] = score / len(crit)
    c = c.sort_values(["score", "id"], ascending=[False, True])
    ref = list(zip(c.id[:10], c.score[:10]))
    site = [(x["id"], x["score"]) for x in A["Q24"]["answer"]["top"]]
    ok = [r[0] for r in ref] == [s[0] for s in site] and all(abs(r[1] - s[1]) < 1e-9 for r, s in zip(ref, site))
    check("Q24", ok, f"top 3 reference {[(i, round(s, 3)) for i, s in ref[:3]]}; site {[(i, round(s, 3)) for i, s in site[:3]]}; candidates {len(c)}")


# ----------------------------------------------------------------- parser accuracy
ALIAS = {"san francisco caltrain": "caltrain:san_francisco", "embarcadero": "bart:EMBR", "glen park": "bart:GLEN",
         "24th st mission": "bart:24TH", "palo alto caltrain": "stanford", "stanford": "stanford", "downtown berkeley": "berkeley"}


def parse_match(exp, got):
    if got.get("intent") != exp.get("intent"):
        return False, f"intent {got.get('intent')} != {exp.get('intent')}"
    for k, v in exp.items():
        if k == "intent":
            continue
        g = got.get(k)
        if k in ("from", "to", "near"):
            ok = ALIAS.get(str(v).lower(), v) == g
        elif k == "filters":
            ok = g is not None and {tuple(map(str, x)) for x in v} == {tuple(map(str, x)) for x in g}
        elif k == "category":
            ok = g is not None and set(v if isinstance(v, list) else [v]) == set(g if isinstance(g, list) else [g])
        elif k == "places":
            ok = g is not None and {x.lower() for x in v} == {x.lower() for x in g}
        elif k == "q":
            ok = g is not None and v.lower() in g.lower()
        elif k == "weights":
            ok = g is not None and set(v) == set(g)
        else:
            ok = v == g
        if not ok:
            return False, f"{k}: got {g!r}, expected {v!r}"
    return True, ""


def parser_scores():
    exp = {q["id"]: q["parse"] for q in QS}
    res = {}
    for label, items in (("questions", {k: v["parsed"] for k, v in A.items()}), ("paraphrases", {k: v["parsed"] for k, v in P.items()})):
        rows = {qid: parse_match(exp[qid], got) for qid, got in items.items()}
        res[label] = {"correct": sum(ok for ok, _ in rows.values()), "n": len(rows),
                      "failures": {qid: why for qid, (ok, why) in rows.items() if not ok}}
    return res


# ----------------------------------------------------------------- resources
def payload():
    files = ["tracts.geojson", "neighborhoods.geojson", "stations.geojson", "transit_lines.geojson", "places.geojson",
             "manhattan_on_sf.geojson", "meta.json"]
    raw = sum((ROOT / "site" / "data" / f).stat().st_size for f in files)
    gz = sum(len(gzip.compress((ROOT / "site" / "data" / f).read_bytes(), 6)) for f in files)
    return {"raw_mb": round(raw / 1e6, 2), "gzip_mb": round(gz / 1e6, 2)}


def main():
    for fn in (q01_q04, q02, q03, q05_q19, q06, q07, q08_q09_q11_q12, q10, q13_q14, q15, q16, q17_q18_q22_q23, q20, q21, q24):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            check(fn.__name__.upper()[:3], False, f"reference error: {e!r}")
    n_pass = sum(r["pass"] for r in R.values())
    ps = parser_scores()
    pl = payload()
    max_ms = max(v["ms"] for v in A.values())
    out = {"date": date.today().isoformat(), "passed": n_pass, "of": len(QS), "checks": dict(sorted(R.items())),
           "parser": ps, "payload": pl, "max_exec_ms_node": max_ms}
    (ROOT / "eval" / "results" / f"{date.today().isoformat()}.json").write_text(json.dumps(out, indent=1))
    for qid, r in sorted(R.items()):
        print(f"{qid} {'PASS' if r['pass'] else 'FAIL'}  {r['detail']}")
    print(f"\nPRIMARY: {n_pass}/{len(QS)} questions pass (objective >= 20)")
    for k, v in ps.items():
        print(f"PARSER {k}: {v['correct']}/{v['n']}")
        for qid, why in v["failures"].items():
            print(f"   {qid}: {why}")
    print(f"PAYLOAD: {pl}  (objective <= 3 MB gzip)   MAX EXEC (node): {max_ms} ms")
    sys.exit(0)


if __name__ == "__main__":
    main()
