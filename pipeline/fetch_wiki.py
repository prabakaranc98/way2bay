"""Wikidata notability + Wikipedia summaries for OSM features that carry a wikidata tag.

fame = number of Wikipedia language editions with an article (Wikidata sitelinks ending in
"wiki", excluding commons/species/wikidata-type projects). Wikidata is CC0.
Summaries: Wikipedia REST page/summary (CC BY-SA 4.0, attribution + link shown in the UI) for
the most notable places, every place node (neighbourhoods, cities), and SF neighborhoods.
Raw API responses are cached under data/raw/wiki/.
"""
from __future__ import annotations

import json
import time
import urllib.parse

import requests

from common import RAW, UA, record

WD_DIR = RAW / "wiki"
WD_DIR.mkdir(parents=True, exist_ok=True)
NON_WIKIPEDIA = ("commonswiki", "specieswiki", "wikidatawiki", "metawiki", "mediawikiwiki", "sourceswiki",
                 "wikifunctionswiki", "outreachwiki", "incubatorwiki", "foundationwiki")
TOP_N_SUMMARIES = 400


def wikidata_batch(qids):
    url = "https://www.wikidata.org/w/api.php"
    for attempt in range(5):
        try:
            r = requests.get(url, params={"action": "wbgetentities", "ids": "|".join(qids), "props": "sitelinks|descriptions|labels",
                                          "languages": "en", "format": "json"}, headers=UA, timeout=60)
            if r.status_code == 200:
                return r.json().get("entities", {})
        except requests.RequestException:
            pass
        time.sleep(2 ** attempt)
    return {}


def main():
    els = json.loads((RAW / "osm" / "wikidata.json").read_text())["elements"]
    qids = sorted({e["tags"]["wikidata"].strip() for e in els if e["tags"].get("wikidata", "").startswith("Q")})
    cache = WD_DIR / "wikidata_entities.json"
    ent = json.loads(cache.read_text()) if cache.exists() else {}
    todo = [q for q in qids if q not in ent]
    print(f"  wikidata ids: {len(qids)} ({len(todo)} to fetch)")
    for i in range(0, len(todo), 50):
        batch = wikidata_batch(todo[i:i + 50])
        for q, e in batch.items():
            sl = e.get("sitelinks", {})
            wikis = [k for k in sl if k.endswith("wiki") and k not in NON_WIKIPEDIA]
            ent[q] = {"fame": len(wikis), "enwiki": sl.get("enwiki", {}).get("title"),
                      "label": e.get("labels", {}).get("en", {}).get("value"),
                      "desc": e.get("descriptions", {}).get("en", {}).get("value")}
        if i % 1000 == 0:
            cache.write_text(json.dumps(ent))
            print(f"    {i + len(batch)} / {len(todo)}")
        time.sleep(0.25)
    cache.write_text(json.dumps(ent))
    record("wikidata_entities", "https://www.wikidata.org/w/api.php?action=wbgetentities", cache,
           note=f"{len(ent)} entities; sitelinks, en label/description (CC0)")

    # which titles get a summary: top-N by fame + every place=* node (neighbourhoods, towns, cities)
    want = {}
    ranked = sorted(((ent[e["tags"]["wikidata"]]["fame"], e) for e in els if e["tags"].get("wikidata") in ent
                     and ent[e["tags"]["wikidata"]].get("enwiki")), key=lambda x: -x[0])
    for fame, e in ranked[:TOP_N_SUMMARIES]:
        want[ent[e["tags"]["wikidata"]]["enwiki"]] = True
    for e in els:
        if e["tags"].get("place") in ("neighbourhood", "suburb", "quarter", "city", "town", "village"):
            t = ent.get(e["tags"].get("wikidata", ""), {}).get("enwiki")
            if t:
                want[t] = True
    scache = WD_DIR / "wikipedia_summaries.json"
    summ = json.loads(scache.read_text()) if scache.exists() else {}
    todo = [t for t in want if t not in summ or "error" in summ[t]]
    print(f"  summaries wanted: {len(want)} ({len(todo)} to fetch)")
    for i, t in enumerate(todo):
        url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(t.replace(" ", "_"), safe="")
        try:
            r = requests.get(url, headers=UA, timeout=30)
            for wait in (5, 15, 45):  # Wikimedia REST rate limit: back off on 429
                if r.status_code != 429:
                    break
                time.sleep(wait)
                r = requests.get(url, headers=UA, timeout=30)
            if r.status_code == 200:
                j = r.json()
                summ[t] = {"extract": j.get("extract"), "url": j.get("content_urls", {}).get("desktop", {}).get("page"),
                           "description": j.get("description"), "revision": j.get("revision"), "timestamp": j.get("timestamp")}
            else:
                summ[t] = {"error": r.status_code}
        except requests.RequestException as ex:
            summ[t] = {"error": str(ex)}
        if i % 100 == 0:
            scache.write_text(json.dumps(summ))
            print(f"    {i} / {len(todo)}")
        time.sleep(1.0)
    scache.write_text(json.dumps(summ))
    record("wikipedia_summaries", "https://en.wikipedia.org/api/rest_v1/page/summary/", scache,
           note=f"{len(summ)} page summaries (CC BY-SA 4.0)")
    print("  done")


if __name__ == "__main__":
    main()
