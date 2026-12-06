"""Getaways: day trips and weekends from San Francisco (definition frozen in eval/questions_v2.yaml).

Candidates come from extract_v2.py (OSM elements with a wikidata tag: parks, protected areas, nature
reserves, beaches, peaks, lakes, towns). Fame = Wikipedia language editions (same rule as the Famous
lens). Coordinates: the OSM node or way centre, or Wikidata P625 for relations (OSM relations carry
no location in our pass). Distances are straight-line from San Francisco City Hall (Wikidata P625 of
the item OSM links to City Hall). Nothing is typed in by hand.

Writes site/data/getaways.json.
"""
from __future__ import annotations

import json
import math
import time

import requests

from common import RAW, SITE_DATA, UA, record
from fetch_wiki import NON_WIKIPEDIA, wikidata_batch

MIN_KM, MAX_KM, DAY_KM = 25, 350, 100
PER_KIND = 15  # top N of each kind, so beaches and reserves are not crowded out by parks and towns
CACHE = RAW / "wiki" / "getaway_entities.json"
COORDS = RAW / "wiki" / "getaway_p625.json"
VOYAGE = RAW / "wiki" / "getaway_wikivoyage.json"
VIEWS = RAW / "wiki" / "getaway_pageviews.json"
VIEW_DAYS = 60  # the action API's window; a 12-month window would need the REST API, which rate-limits us


def haversine_km(lon1, lat1, lon2, lat2):
    r = math.pi / 180
    a = math.sin((lat2 - lat1) * r / 2) ** 2 + math.cos(lat1 * r) * math.cos(lat2 * r) * math.sin((lon2 - lon1) * r / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(a))


def fetch_entities(qids):
    ent = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    todo = [q for q in qids if q not in ent]
    print(f"  wikidata entities: {len(qids)} ({len(todo)} to fetch)")
    for i in range(0, len(todo), 50):
        for q, e in wikidata_batch(todo[i:i + 50]).items():
            sl = e.get("sitelinks", {})
            ent[q] = {"fame": len([k for k in sl if k.endswith("wiki") and k not in NON_WIKIPEDIA]),
                      "enwiki": sl.get("enwiki", {}).get("title"),
                      "label": e.get("labels", {}).get("en", {}).get("value"),
                      "desc": e.get("descriptions", {}).get("en", {}).get("value")}
        time.sleep(0.25)
    CACHE.write_text(json.dumps(ent))
    record("wikidata_getaways", "https://www.wikidata.org/w/api.php?action=wbgetentities", CACHE,
           note=f"{len(ent)} entities for getaway candidates; sitelinks, en label/description (CC0)")
    return ent


def fetch_voyage(qids):
    """English Wikivoyage guide title per item (Wikidata sitelink enwikivoyage), or None."""
    got = json.loads(VOYAGE.read_text()) if VOYAGE.exists() else {}
    todo = [q for q in qids if q not in got]
    for i in range(0, len(todo), 50):
        url = "https://www.wikidata.org/w/api.php"
        for attempt in range(6):
            r = requests.get(url, params={"action": "wbgetentities", "ids": "|".join(todo[i:i + 50]), "props": "sitelinks",
                                          "sitefilter": "enwikivoyage", "format": "json", "maxlag": 5}, headers=UA, timeout=60)
            if r.status_code == 200 and "error" not in r.json():
                break
            time.sleep(int(r.headers.get("Retry-After", 0) or 0) or 10 * (attempt + 1))
        r.raise_for_status()
        for q, e in r.json().get("entities", {}).items():
            got[q] = e.get("sitelinks", {}).get("enwikivoyage", {}).get("title")
        time.sleep(0.5)
    VOYAGE.write_text(json.dumps(got))
    record("wikidata_wikivoyage_getaways", "https://www.wikidata.org/w/api.php?action=wbgetentities&sitefilter=enwikivoyage", VOYAGE,
           note=f"English Wikivoyage guide titles for {len(got)} items (CC0 sitelinks)")
    return got


def fetch_pageviews(titles):
    """English Wikipedia pageviews over the last 60 days (action API prop=pageviews, 50 titles per request,
    honouring Retry-After). Wikimedia rate-limits clients without contact details in the User-Agent, and we
    send none (no personal data to outside services), so requests are few and slow."""
    got = json.loads(VIEWS.read_text()) if VIEWS.exists() else {}
    todo = [t for t in titles if t not in got]
    print(f"  pageviews: {len(titles)} titles ({len(todo)} to fetch)")
    for i in range(0, len(todo), 50):
        batch, cont, seen = todo[i:i + 50], {}, {}
        while True:  # follow "continue": the API returns pageviews for a few pages per response
            for attempt in range(8):
                r = requests.get("https://en.wikipedia.org/w/api.php", params={"action": "query", "prop": "pageviews", "titles": "|".join(batch),
                                 "pvipdays": VIEW_DAYS, "format": "json", "formatversion": 2, "maxlag": 5, **cont}, headers=UA, timeout=60)
                if r.status_code == 200 and "error" not in r.json():
                    break
                time.sleep(int(r.headers.get("Retry-After", 0) or 0) + 10 * (attempt + 1))
            r.raise_for_status()
            js = r.json()
            norm = {x["to"]: x["from"] for x in js.get("query", {}).get("normalized", [])}
            for pg in js.get("query", {}).get("pages", []):
                if "pageviews" in pg:  # no redirect following: an item's own article only (a hill must not borrow a wallpaper's readers)
                    seen[norm.get(pg["title"], pg["title"])] = sum(v or 0 for v in pg["pageviews"].values())
            if "continue" not in js:
                break
            cont = js["continue"]
            time.sleep(2)
        for t in batch:
            got[t] = seen.get(t, 0)
        VIEWS.write_text(json.dumps(got))
        time.sleep(3)
    record("wikipedia_pageviews_getaways", "https://en.wikipedia.org/w/api.php?action=query&prop=pageviews", VIEWS,
           note=f"English Wikipedia pageviews, last {VIEW_DAYS} days before 2026-12-06, for {len(got)} titles")
    return got


def fetch_p625(qids):
    """Coordinates (Wikidata P625) through the query service, 200 items per request."""
    got = json.loads(COORDS.read_text()) if COORDS.exists() else {}
    todo = [q for q in qids if q not in got]
    for i in range(0, len(todo), 200):
        batch = todo[i:i + 200]
        q = "SELECT ?item ?coord WHERE { VALUES ?item { %s } ?item wdt:P625 ?coord }" % " ".join(f"wd:{x}" for x in batch)
        for attempt in range(4):
            r = requests.post("https://query.wikidata.org/sparql", data={"query": q, "format": "json"}, headers=UA, timeout=120)
            if r.status_code == 200:
                break
            time.sleep(5 * (attempt + 1))
        r.raise_for_status()
        for x in batch:
            got.setdefault(x, None)
        for b in r.json()["results"]["bindings"]:
            qid = b["item"]["value"].rsplit("/", 1)[1]
            lon, lat = b["coord"]["value"].removeprefix("Point(").rstrip(")").split()
            if got.get(qid) is None:  # first coordinate wins when an item has several
                got[qid] = [round(float(lon), 6), round(float(lat), 6)]
        time.sleep(1)
    COORDS.write_text(json.dumps(got))
    record("wikidata_p625_getaways", "https://query.wikidata.org/sparql", COORDS, note=f"P625 coordinates for {len(got)} items (CC0)")
    return got


def main():
    raw = json.loads((RAW / "osm" / "getaway_candidates.json").read_text())["elements"]
    hall_q = json.loads((RAW / "osm" / "living.json").read_text())["cityhall"]["tags"]["wikidata"]
    ent = fetch_entities(sorted({e["tags"]["wikidata"] for e in raw} | {hall_q}))
    # P625 only where OSM gives no location (relations), plus City Hall
    need = sorted({e["tags"]["wikidata"] for e in raw if e["type"] == "relation" and ent.get(e["tags"]["wikidata"], {}).get("fame", 0) >= 1} | {hall_q})
    p625 = fetch_p625(need)
    hall = p625[hall_q]
    stations = [(f["properties"]["name"], f["properties"].get("system"), *f["geometry"]["coordinates"])
                for f in json.loads((SITE_DATA / "stations.geojson").read_text())["features"]]

    best = {}
    for e in raw:
        q = e["tags"]["wikidata"]
        info = ent.get(q) or {}
        if info.get("fame", 0) < 1:
            continue
        if e["type"] == "relation" or ("lat" not in e and "center" not in e):
            if not p625.get(q):
                continue
            lon, lat = p625[q]; src = "Wikidata P625"
        else:
            lat = e.get("lat", e.get("center", {}).get("lat")); lon = e.get("lon", e.get("center", {}).get("lon")); src = f"OSM {e['type']}"
        km = haversine_km(hall[0], hall[1], lon, lat)
        if not MIN_KM <= km <= MAX_KM:
            continue
        cur = best.get(q)
        if cur and cur["coord_src"].startswith("OSM"):
            continue  # one entry per Wikidata item; prefer an OSM location
        st = min(stations, key=lambda s: haversine_km(lon, lat, s[2], s[3]))
        st_km = haversine_km(lon, lat, st[2], st[3])
        best[q] = {"id": q, "name": e["tags"]["name"], "kind": e["kind"], "lon": round(lon, 6), "lat": round(lat, 6),
                   "coord_src": src, "osm": f"{e['type']}/{e['id']}", "km": round(km, 1), "fame": info["fame"],
                   "desc": info.get("desc"), "wiki": info.get("enwiki"), "trip": "day" if km <= DAY_KM else "weekend",
                   **({"near_station": st[0], "near_station_km": round(st_km, 1)} if st_km <= 2 else {})}
    # Post-hoc (DECISIONS 2026-12-06): bot-made stubs give US towns dozens of language editions
    # (Menlo Park 63 vs Lake Tahoe 57), so a town counts only if English Wikivoyage has a guide for it.
    # Post-hoc (DECISIONS 2026-12-06): language counts mostly measure bot activity for US places (Menlo Park 63,
    # an obscure "Bliss Hill" 36, Point Reyes 10). Rank by recent English Wikipedia pageviews instead, among
    # items with an English article; towns inside the core Bay bbox are left to the other lenses.
    from common import CORE_BBOX
    W, S, E, N = CORE_BBOX
    # A town counts only with an English Wikivoyage guide (people travel there) and outside the core Bay (you live there).
    voyage = fetch_voyage(sorted(q for q, g in best.items() if g["kind"] == "Town"))
    keep = [g for g in best.values() if g.get("wiki") and not (g["kind"] == "Town" and (W <= g["lon"] <= E and S <= g["lat"] <= N or not voyage.get(g["id"])))]
    views = fetch_pageviews(sorted({g["wiki"] for g in keep}))
    for g in keep:
        g["views"] = views.get(g["wiki"], 0)
    ranked = sorted((g for g in keep if g["views"] > 0), key=lambda g: (-g["views"], g["km"], g["name"]))
    picked, per = [], {}
    for g in ranked:
        if per.get(g["kind"], 0) >= PER_KIND:
            continue
        per[g["kind"]] = per.get(g["kind"], 0) + 1
        picked.append({k: v for k, v in g.items() if v is not None})
    voyage = fetch_voyage([g["id"] for g in picked])  # guide links for every pick
    for g in picked:
        if voyage.get(g["id"]):
            g["voyage"] = voyage[g["id"]]
    doc = {"as_of": "2026-12-06", "from": {"name": "San Francisco City Hall", "wikidata": hall_q, "lon": hall[0], "lat": hall[1]},
           "rule": f"OSM elements with a wikidata tag (parks, protected areas, nature reserves, beaches, peaks, lakes, towns), "
                   f"{MIN_KM}-{MAX_KM} km in a straight line from SF City Hall, with an English Wikipedia article, ranked by its "
                   f"pageviews over the last {VIEW_DAYS} days (a winter window: snow places gain, beaches lose); top {PER_KIND} of each kind; towns inside the core Bay are left "
                   f"to the other lenses. Day trip = within {DAY_KM} km. "
                   f"Distances are straight-line, not driving.",
           "n_candidates": len(best), "getaways": picked}
    (SITE_DATA / "getaways.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"  getaways: {len(picked)} of {len(best)} candidates in range; per kind {per}")
    for g in picked[:40]:
        print(f"    {g['views']:>9,}  {g['fame']:>3}  {g['km']:>6} km  {g['kind']:<24} {g['name']}")


if __name__ == "__main__":
    main()
