"""Data-correctness tests on the built site data (guardrail metric in EVAL.md).

Run: .venv/bin/python -m pytest -q tests/test_data.py
"""
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "data"


def fc(name):
    return json.loads((DATA / name).read_text())


@pytest.fixture(scope="module")
def tracts():
    return pd.DataFrame([f["properties"] for f in fc("tracts.geojson")["features"]])


@pytest.fixture(scope="module")
def meta():
    return json.loads((DATA / "meta.json").read_text())


def test_tract_count_and_ids(tracts):
    assert len(tracts) == 1765
    assert tracts["id"].is_unique
    assert tracts["id"].str.match(r"^06(001|013|041|055|075|081|085|095|097)\d{6}$").all()


def test_acs_sentinels_never_leak(tracts):
    # ACS uses large negative sentinels (-666666666 etc.); none may survive as values
    num = tracts.select_dtypes("number")
    assert (num.fillna(0) > -1e6).all().all()
    for c in ["rent_median", "rent_studio", "income_median"]:
        assert (tracts[c].dropna() >= 0).all()


def test_rent_topcode_flagged(tracts):
    capped = tracts[tracts["rent_capped"] == True]  # noqa: E712
    assert len(capped) > 100  # Bay Area has many $3,501+ tracts
    assert (capped["rent_median"] == 3501).all()


def test_shares_are_fractions(tracts):
    for c in ["pct_25_34", "pct_foreign_born", "pct_transit", "pct_bike", "pct_walk", "pct_wfh", "pct_renter", "diversity"]:
        v = tracts[c].dropna()
        assert ((v >= 0) & (v <= 1)).all(), c


def test_sf_population_matches_acs_total(tracts):
    sf = tracts[tracts.county == "San Francisco"]["pop"].sum()
    assert 800_000 < sf < 860_000


def test_transit_times_sane(tracts):
    t = tracts.dropna(subset=["min_stanford", "best_stanford"])
    assert len(t) > 700
    assert (t["best_stanford"] <= t["min_stanford"] + 0.11).all()  # fastest never exceeds typical
    assert t["min_stanford"].between(0, 240).all()


def test_stations_targets_zero_and_known_trips():
    st = {f["properties"]["id"]: f["properties"] for f in fc("stations.geojson")["features"]}
    assert st["caltrain:palo_alto"]["min_stanford"] == 0
    assert st["bart:DBRK"]["min_berkeley"] == 0
    # published ranges on the owner's page
    assert 35 <= st["caltrain:san_francisco"]["best_stanford"] <= 75
    assert 20 <= st["bart:EMBR"]["best_berkeley"] <= 28


def test_neighborhoods(meta):
    nb = pd.DataFrame([f["properties"] for f in fc("neighborhoods.geojson")["features"]])
    assert len(nb) == 41
    assert nb["incidents"].sum() > 60_000
    # calm is undefined for open-space neighborhoods (< 2,000 residents/km2)
    assert nb.loc[nb["pop_density"] < 2000, "calm"].isna().all()
    assert nb.loc[nb["pop_density"] >= 2000, "calm"].notna().all()


def test_places_unique_and_curated_merged():
    ps = [f["properties"] for f in fc("places.geojson")["features"]]
    ids = [p["id"] for p in ps]
    assert len(ids) == len(set(ids))
    names = [p.get("curated_name") or p["name"] for p in ps if p.get("curated")]
    assert len(names) == len(set(names)), "a curated place appears twice"
    assert any(p.get("curated_name") == "City Lights" for p in ps)


def test_every_field_documented_and_sourced(meta, tracts):
    for k, f in meta["fields"].items():
        assert f["src"] in meta["sources"], k
    for k in ["rent_median", "min_stanford", "calm", "diversity", "slope_mean_pct"]:
        assert k in tracts.columns and k in meta["fields"]
    dated = [s for s in meta["sources"].values() if s["url"]]
    assert all(s["retrieved"] for s in dated)


def test_manhattan_overlay_area(meta):
    s = meta["scale"]
    assert abs(s["manhattan_km2_moved"] - s["manhattan_km2_source"]) / s["manhattan_km2_source"] < 0.01
    assert 45 < s["sq_mi"]["sf_aland_km2"] < 48


def test_payload_budget():
    files = ["tracts.geojson", "neighborhoods.geojson", "stations.geojson", "transit_lines.geojson",
             "places.geojson", "manhattan_on_sf.geojson", "meta.json"]
    import gzip
    gz = sum(len(gzip.compress((DATA / f).read_bytes(), 6)) for f in files)
    assert gz <= 3_000_000


# ---------------------------------------------------------------- v1 layers
def test_v1_files_present():
    for f in ["rooms.geojson", "corridors.geojson", "bikeshare.geojson", "stories.json", "mobility.json", "tools.json", "av_flows.geojson"]:
        assert (DATA / f).exists(), f


def test_v1_payload_budget_all_first_load_files():
    import gzip
    files = ["tracts.geojson", "neighborhoods.geojson", "stations.geojson", "transit_lines.geojson", "places.geojson",
             "manhattan_on_sf.geojson", "meta.json", "rooms.geojson", "corridors.geojson", "bikeshare.geojson",
             "stories.json", "mobility.json", "tools.json", "av_flows.geojson", "ai_companies.json"]
    gz = sum(len(gzip.compress((DATA / f).read_bytes(), 6)) for f in files)
    assert gz <= 3_000_000, gz


def test_types_and_rooms(meta, tracts):
    k = meta["types"]["diagnostics"]["k"]
    assert set(tracts["type"].dropna().astype(int)) == set(range(k))
    assert min(meta["types"]["diagnostics"]["ari_vs_other_seeds"]) >= 0.8
    rows = {r["city"]: r for r in meta["rooms_cities"]}
    for c in ["San Francisco", "Berkeley", "San Mateo", "Palo Alto"]:
        assert 1000 < rows[c]["hud_0br"] < 5000 and rows[c]["hud_1br"] >= rows[c]["hud_0br"]


def test_fame_has_no_brand_inheritance():
    ps = [f["properties"] for f in fc("places.geojson")["features"]]
    assert not [p for p in ps if p.get("fame") and "Amazon Delivery" in p["name"]]
    names = [p["name"] for p in ps if p.get("fame") and p["fame"] > 50]
    assert len(names) == len(set(names)), "a famous place appears more than once"


def test_stories_and_mobility_sourced():
    st = json.loads((DATA / "stories.json").read_text())
    meta = json.loads((DATA / "meta.json").read_text())
    assert len(st["facts"]) >= 20 and all(f["source"] in meta["sources"] for f in st["facts"])
    m = json.loads((DATA / "mobility.json").read_text())
    assert all(f.get("source_url") for e in m["entries"] for f in e.get("facts", []))


def test_av_flows_redaction_reported(meta):
    av = meta["av"]
    assert 0 < av["redacted_share"] < 1 and av["usable"] < av["rows"]


def test_nature_layers():
    lc = json.loads((DATA / "landcover.json").read_text())
    assert {c["key"] for c in lc["classes"]} >= {"tree", "shrub", "grass", "wetland"}
    assert abs(sum(lc["bay_shares"].values()) - 1) < 0.01
    cr, tr = fc("creeks.geojson")["features"], fc("trails.geojson")["features"]
    assert len({f["properties"]["name"] for f in cr}) > 300 and len({f["properties"]["name"] for f in tr}) > 1000
    assert all(f["geometry"]["type"] == "LineString" for f in cr[:200])
    nb = pd.DataFrame([f["properties"] for f in fc("neighborhoods.geojson")["features"]])
    assert nb["pct_tree"].between(0, 1).all()


# ---------------------------------------------------------------- AI companies (numbers are sourced and dated)
STAGES = {"pre_seed", "seed", "series_a", "series_b", "series_c_plus", "growth", "public", "acquired", "unknown"}
SEGMENTS = {"frontier_models", "ai_infra_compute", "chips_hardware", "data_tooling", "devtools_coding", "agents_automation",
            "robotics_embodied", "vertical_health_bio", "vertical_finance_legal", "vertical_other", "consumer_creative",
            "safety_eval", "search_knowledge"}


def test_ai_companies_sourced_and_linked():
    import re
    doc = json.loads((DATA / "ai_companies.json").read_text())
    cs = doc["companies"]
    assert len(cs) == doc["n"] and len({c["id"] for c in cs}) == len(cs)
    places = {f["properties"]["id"]: f["properties"] for f in json.loads((DATA / "places.geojson").read_text())["features"]}
    day = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")  # year, month or day precision
    for c in cs:
        assert c["stage"] in STAGES and c["ai_segment"] in SEGMENTS, c["name"]
        assert c.get("city"), c["name"]
        if "funding_usd" in c:  # a total always carries its source and its date
            assert c["funding_usd"] >= 0 and c["funding_src"].startswith("http"), c["name"]  # 0 = self-funded, sourced
            assert day.match(c.get("funding_as_of", "")) or c.get("funding_undated"), c["name"]
        if "last_round_usd" in c:
            assert c["last_round_src"].startswith("http"), c["name"]
        if c.get("place_id"):  # a company on the map points at a real feature
            assert c["place_id"] in places, c["name"]
    assert sum(1 for c in cs if c.get("place_id")) == doc["n_on_map"]


def test_curated_origin_labelled():
    feats = json.loads((DATA / "places.geojson").read_text())["features"]
    cur = [f["properties"] for f in feats if f["properties"].get("curated")]
    assert cur and all(p.get("curated_by") in ("owner", "list") for p in cur)


# ---------------------------------------------------------------- v2: living, getaways, Waymo, Parquet, docs
def test_v2_pure_modules_in_node():
    import subprocess
    r = subprocess.run(["node", str(ROOT / "tests" / "test_pure.mjs")], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr


def test_living_essentials():
    feats = json.loads((DATA / "living.geojson").read_text())["features"]
    cats = {f["properties"]["cat"] for f in feats}
    assert cats == {"grocery", "pharmacy", "laundry", "gym", "hardware", "post", "restaurant", "shopping"}
    assert all(f["properties"].get("name") for f in feats)
    assert all(-122.56 <= f["geometry"]["coordinates"][0] <= -121.75 and 37.20 <= f["geometry"]["coordinates"][1] <= 37.98 for f in feats)


def test_getaways_sourced():
    d = json.loads((DATA / "getaways.json").read_text())
    G = d["getaways"]
    assert len(G) >= 40 and len({g["id"] for g in G}) == len(G)
    for g in G:
        assert g["id"].startswith("Q") and (g["coord_src"] == "Wikidata P625" or g["coord_src"].startswith("OSM")), g["name"]
        assert 25 <= g["km"] <= 350 and g["views"] > 0 and g["trip"] == ("day" if g["km"] <= 100 else "weekend"), g["name"]


def test_waymo_layers():
    w = json.loads((DATA / "waymo.json").read_text())
    assert len(w["cities"]) == 20 and not w["cities_missing_in_census"]
    assert len(w["city_geo"]["features"]) == 20
    assert all(len(k) == 11 and k[:5] in ("06075", "06081", "06085", "06001", "06013", "06041", "06055", "06095", "06097") for k in w["evidence"])
    assert all(37.2 <= x["lat"] <= 37.98 for x in w["hubs"])


def test_parquet_matches_json():
    import duckdb
    con = duckdb.connect()
    for name, n in [("places", len(json.loads((DATA / "places.geojson").read_text())["features"])),
                    ("getaways", len(json.loads((DATA / "getaways.json").read_text())["getaways"])),
                    ("ai_companies", len(json.loads((DATA / "ai_companies.json").read_text())["companies"]))]:
        assert con.execute(f"SELECT count(*) FROM '{DATA / 'parquet' / (name + '.parquet')}'").fetchone()[0] == n, name


def test_llms_txt_documents_every_file():
    doc = (ROOT / "site" / "llms.txt").read_text()
    files = [p.name for p in DATA.glob("*") if p.is_file()] + [p.stem for p in (DATA / "parquet").glob("*.parquet")]
    missing = [f for f in files if f not in doc]
    assert not missing, missing


# ---------------------------------------------------------------- v3: ground, frequency, building age, 15-minute score, cities
def test_v3_tract_fields():
    tr = [f["properties"] for f in json.loads((DATA / "tracts.geojson").read_text())["features"]]
    assert sum(t.get("pct_liq_high") is not None for t in tr) > 1700
    assert all(0 <= t["walk15"] <= 8 for t in tr)
    assert all(t.get("pct_liq_high") is None or 0 <= t["pct_liq_high"] <= 1 for t in tr)
    assert all(t.get("year_built_median") is None or 1938 <= t["year_built_median"] <= 2024 for t in tr)  # 1938 = Census code for 1939 or earlier


def test_v3_stations_and_cities():
    st = [f["properties"] for f in json.loads((DATA / "stations.geojson").read_text())["features"]]
    assert all(s.get("tph_am") is not None and s.get("last_dep") for s in st)
    c = json.loads((DATA / "cities.json").read_text())["cities"]
    assert {"San Francisco", "Oakland", "Berkeley", "Palo Alto"} <= set(c)
    assert all(0 <= v for city in c.values() for v in city["pct"].values() if v is not None)


def test_v3_hazard_files():
    liq = json.loads((DATA / "liquefaction.geojson").read_text())["features"]
    assert {f["properties"].get("liq") for f in liq} >= {"M", "H", "VH"} and any(f["properties"].get("fill") for f in liq)
    assert len(json.loads((DATA / "faults.geojson").read_text())["features"]) > 100
    assert all(5.5 <= q["mag"] for q in json.loads((DATA / "quakes.json").read_text())["quakes"])
