"""v1 stories: data facts, Wikipedia summaries, mobility layer, and agent tool schemas.

Every fact names its source: a dataset key in meta.sources, or a Wikipedia URL.
Outputs: site/data/stories.json, site/data/bikeshare.geojson, site/data/mobility.json, site/data/tools.json
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from common import CURATED, RAW, SITE_DATA


def fc(name):
    return json.loads((SITE_DATA / name).read_text())


def props(name):
    return pd.DataFrame([f["properties"] | ({"lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1]}
                         if f["geometry"]["type"] == "Point" else {}) for f in fc(name)["features"]])


def n(x):
    return f"{int(round(x)):,}"


def facts(meta):
    tr, nb, pl, st = props("tracts.geojson"), props("neighborhoods.geojson"), props("places.geojson"), props("stations.geojson")
    sf, scc = tr[tr.county == "San Francisco"], tr[tr.county == "Santa Clara"]
    sc, hp = meta["scale"], meta["sf_highest_point"]
    out = []

    def add(id_, text, src, value=None):
        out.append({"id": id_, "text": text, "source": src, "value": value})

    add("scale", f"San Francisco has {sc['sq_mi']['sf_aland_km2']} square miles of land; Manhattan has {sc['sq_mi']['manhattan_aland_km2']}. "
        "Manhattan has about half the land, stretched long and thin.", "tiger")
    add("highest", f"The highest ground in the city is Mount Davidson, about {round(hp['elev_m'])} m ({hp['elev_ft']} ft) in the elevation model; "
        "the published summit height is 928 ft.", "terrain")
    add("pop", f"About {n(sf['pop'].sum())} people live in San Francisco (ACS 2020–24).", "acs", int(sf["pop"].sum()))
    fb_sf = sf["n_foreign_born"].sum() / sf["pop"].sum()
    fb_scc = scc["n_foreign_born"].sum() / scc["pop"].sum()
    add("foreign_born", f"{fb_sf:.0%} of San Franciscans were born outside the US; in Santa Clara County it is {fb_scc:.0%}.", "acs")
    add("young", f"About {(sf['pct_25_34'] * sf['pop']).sum() / sf['pop'].sum():.0%} of San Franciscans are 25–34.", "acs")
    wfh = (sf["pct_wfh"] * sf["pop"]).sum() / sf["pop"].sum()
    tra = (sf["pct_transit"] * sf["pop"]).sum() / sf["pop"].sum()
    add("wfh", f"Roughly {wfh:.0%} of SF workers worked from home and {tra:.0%} commuted by transit (ACS 2020–24, a period that includes the pandemic).", "acs")
    capped = int((sf["rent_capped"] == True).sum())  # noqa: E712
    add("rent_cap", f"{capped} of SF's {len(sf)} census tracts have a median rent of $3,501 or more, the top of what the Census reports.", "acs")
    books = pl[(pl.cat == "books") & (pl.src == "osm") & (pl.in_sf == True)]  # noqa: E712
    add("books", f"OpenStreetMap lists {len(books)} bookshops inside San Francisco.", "osm", len(books))
    cafes = pl[(pl.cat == "cafe") & (pl.in_sf == True)]  # noqa: E712
    add("cafes", f"…and {len(cafes)} cafés.", "osm", len(cafes))
    art = pl[(pl.cat == "artwork") & (pl.in_sf == True)]  # noqa: E712
    add("art", f"{len(art)} public artworks and murals in SF are mapped in OpenStreetMap.", "osm", len(art))
    lfl = pl[pl.cat == "public_bookcase"]
    add("lfl", f"There are {len(lfl)} little free libraries mapped across the core Bay Area.", "osm", len(lfl))
    top = nb.sort_values("trees_per_km2", ascending=False).iloc[0]
    add("trees", f"{top.neighborhood} has the most street trees per km² ({n(top.trees_per_km2)}).", "trees")
    div = nb.sort_values("diversity", ascending=False)
    div = div[div["pop"] > 5000].iloc[0]
    add("diverse", f"Among neighborhoods with 5,000+ residents, {div.neighborhood} is the most diverse "
        f"(two random residents differ in race/ethnicity {div.diversity:.0%} of the time).", "acs")
    flat = nb.sort_values("slope_mean_pct").iloc[0]
    steep = nb[nb["pop"] > 2000].sort_values("slope_mean_pct", ascending=False).iloc[0]
    add("flat", f"{flat.neighborhood} is the flattest neighborhood (mean slope {flat.slope_mean_pct:.1f}%); "
        f"{steep.neighborhood} is the steepest lived-in one ({steep.slope_mean_pct:.0f}%).", "terrain")
    s = {r.id: r for r in st.itertuples()}
    add("caltrain", f"The fastest weekday-morning Caltrain from 4th & King reaches Palo Alto in {s['caltrain:san_francisco'].best_stanford:.0f} min.", "gtfs")
    add("bart", f"Embarcadero to Downtown Berkeley on BART takes {s['bart:EMBR'].best_berkeley:.0f} min at best.", "gtfs")
    add("stations", f"The map has {int((st.system == 'bart').sum())} BART and {int((st.system == 'caltrain').sum())} Caltrain stations with weekday service.", "gtfs")
    t_sf, t_scc = sf["jobs_tech"].sum(), scc["jobs_tech"].sum()
    add("tech_jobs", f"About {n(t_sf)} tech jobs (information + professional/technical) are located in SF and {n(t_scc)} in Santa Clara County (LODES 2023).", "lodes")
    tt = tr.sort_values("jobs_tech", ascending=False).iloc[0]
    add("tech_tract", f"The single census tract with the most tech jobs is in {tt.neighborhood if isinstance(tt.neighborhood, str) else tt.city} ({n(tt.jobs_tech)}).", "lodes")
    tl = nb.sort_values("incidents_per_km2", ascending=False).iloc[0]
    med = nb["incidents_per_km2"].median()
    add("care", f"{tl.neighborhood} has about {tl.incidents_per_km2 / med:.0f}× the median neighborhood's police-report density (per km², 12 months).", "sfpd")
    fam = pl.dropna(subset=["fame"]).sort_values("fame", ascending=False).iloc[0]
    add("famous", f"The most widely written-about place on the map is {fam['name']}, with articles in {int(fam.fame)} Wikipedia languages.", "wikidata")
    rc = {r["city"]: r for r in meta["rooms_cities"]}
    add("hud", f"HUD's 2027 fair-market studio rent is ${n(rc['San Francisco']['hud_0br'])} in SF and ${n(rc['Berkeley']['hud_0br'])} in Berkeley (ZIP medians).", "hud")
    corr = fc("corridors.geojson")["features"]
    if corr:
        add("corridors", f"Clustering bookshops, galleries, stages and cafés finds {len(corr)} culture corridors; the biggest is {corr[0]['properties']['name']}.", "derived")
    types = meta["types"]["profiles"]
    add("types", f"Grouping Bay tracts by nine traits gives {len(types)} neighborhood types, from “{types['0']['name']}” to “{types[str(len(types) - 1)]['name']}”.", "derived")
    gb = json.loads((RAW / "mobility" / "baywheels_station_information.json").read_text())["data"]["stations"]
    add("baywheels", f"Bay Wheels has {len(gb)} bike-share stations in its live feed.", "gbfs", len(gb))
    return out


def stories():
    summ = json.loads((RAW / "wiki" / "wikipedia_summaries.json").read_text())
    ent = json.loads((RAW / "wiki" / "wikidata_entities.json").read_text())
    els = json.loads((RAW / "osm" / "wikidata.json").read_text())["elements"]
    out = {}
    for e in els:
        t = e["tags"]
        if t.get("place") not in ("city", "town", "neighbourhood", "suburb", "quarter"):
            continue
        title = ent.get(t.get("wikidata", ""), {}).get("enwiki")
        s = summ.get(title or "", {})
        if s.get("extract"):
            out[t["name"]] = {"kind": t["place"], "title": title, "extract": s["extract"], "url": s["url"],
                              "lon": e.get("lon", e.get("center", {}).get("lon")), "lat": e.get("lat", e.get("center", {}).get("lat"))}
    # SF neighborhoods resolved in build_site_data (nb.wiki)
    for f in fc("neighborhoods.geojson")["features"]:
        p = f["properties"]
        s = summ.get(p.get("wiki") or "", {})
        if s.get("extract"):
            out[p["neighborhood"]] = {"kind": "sf_neighborhood", "title": p["wiki"], "extract": s["extract"], "url": s["url"],
                                      "lon": p["lon"], "lat": p["lat"]}
    # landmark summaries keyed by place id (for the profile card)
    places = {}
    for f in fc("places.geojson")["features"]:
        p = f["properties"]
        s = summ.get(p.get("wiki") or "", {})
        if s.get("extract"):
            places[p["id"]] = {"title": p["wiki"], "extract": s["extract"], "url": s["url"]}
    return out, places


def mobility():
    gb = json.loads((RAW / "mobility" / "baywheels_station_information.json").read_text())
    feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(s["lon"], 6), round(s["lat"], 6)]},
              "properties": {"id": f"baywheels:{s['station_id']}", "name": s["name"], "capacity": s.get("capacity")}}
             for s in gb["data"]["stations"]]
    (SITE_DATA / "bikeshare.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
    notes = CURATED / "mobility_notes.json"
    m = json.loads(notes.read_text()) if notes.exists() else {"retrieved": None, "entries": []}
    m["bikeshare"] = {"stations": len(feats), "feed_updated": gb.get("last_updated"), "source": "gbfs"}
    (SITE_DATA / "mobility.json").write_text(json.dumps(m, indent=1))
    print(f"  mobility: {len(feats)} Bay Wheels stations; {len(m.get('entries', []))} operator notes")


TOOLS = {
    "description": "way2bay query tools. Each tool maps to exec.js execute({intent, ...}). Data: site/data/*.json. "
                   "In Node: import { prepare } from 'js/data.js'; import { execute } from 'js/exec.js'.",
    "tools": [
        {"name": "rank_areas", "description": "Rank census tracts, SF neighborhoods or stations by a field, with optional filters.",
         "input_schema": {"type": "object", "required": ["level"], "properties": {
             "level": {"enum": ["tract", "neighborhood", "station"]},
             "sort": {"type": "array", "items": [{"type": "string"}, {"enum": ["asc", "desc"]}], "description": "[field, direction]; fields in meta.fields"},
             "filters": {"type": "array", "items": {"type": "array", "items": [{"type": "string"}, {"enum": ["<", "<=", ">", ">=", "=", "!="]}, {}]}}}},
         "example": {"intent": "rank_areas", "level": "tract", "sort": ["tech_per_km2", "desc"], "filters": [["min_stanford", "<=", 60]]}},
        {"name": "find_places", "description": "Places by category, optionally within N walking minutes of a station id or 'nb:<SF neighborhood>'.",
         "input_schema": {"type": "object", "required": ["category"], "properties": {
             "category": {"type": ["string", "array"], "description": "see llms.txt for categories; 'famous' = any place with Wikipedia articles"},
             "near": {"type": "string"}, "walk_min": {"type": "number"}, "region": {"type": "string"}}},
         "example": {"intent": "find_places", "category": "books", "near": "bart:24TH", "walk_min": 10}},
        {"name": "count_places", "description": "Count OSM places of a category in SF ('sf') or an SF neighborhood name.",
         "input_schema": {"type": "object", "required": ["category"], "properties": {"category": {"type": "string"}, "region": {"type": "string"}}},
         "example": {"intent": "count_places", "category": "artwork", "region": "Mission"}},
        {"name": "trip", "description": "Typical and fastest weekday-morning transit minutes from a station or 'nb:<neighborhood>' to stanford|berkeley|fidi|mtv.",
         "input_schema": {"type": "object", "required": ["from", "to"], "properties": {"from": {"type": "string"}, "to": {"enum": ["stanford", "berkeley", "fidi", "mtv"]}}},
         "example": {"intent": "trip", "from": "bart:GLEN", "to": "stanford"}},
        {"name": "plan", "description": "Score tracts as a home base with weights over criteria (rent, stanford, berkeley, fidi, mtv, calm, culture, flat, diversity, young).",
         "input_schema": {"type": "object", "required": ["weights"], "properties": {"weights": {"type": "object", "additionalProperties": {"type": "number"}}}},
         "example": {"intent": "plan", "weights": {"rent": 1, "stanford": 1, "berkeley": 1, "calm": 1}}},
        {"name": "lookup", "description": "Fixed lookups: scale, highest_point, studio_snapshot, foreign_born, rooms, tech_jobs, facts, mobility.",
         "input_schema": {"type": "object", "required": ["topic"], "properties": {"topic": {"type": "string"}, "places": {"type": "array", "items": {"type": "string"}}}},
         "example": {"intent": "lookup", "topic": "rooms", "places": ["Berkeley", "San Mateo"]}},
        {"name": "search", "description": "Fuzzy name search over places, stations, neighborhoods and cities.",
         "input_schema": {"type": "object", "required": ["q"], "properties": {"q": {"type": "string"}}},
         "example": {"intent": "search", "q": "City Lights"}},
    ],
}


def main():
    meta = json.loads((SITE_DATA / "meta.json").read_text())
    mobility()
    st, place_stories = stories()
    f = facts(meta)
    (SITE_DATA / "stories.json").write_text(json.dumps({"facts": f, "areas": st, "places": place_stories}, separators=(",", ":")))
    (SITE_DATA / "tools.json").write_text(json.dumps(TOOLS, indent=1))
    print(f"  stories: {len(f)} facts, {len(st)} area summaries, {len(place_stories)} place summaries")
    for x in f[:6]:
        print("   -", x["text"])


if __name__ == "__main__":
    main()
