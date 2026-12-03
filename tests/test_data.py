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
             "stories.json", "mobility.json", "tools.json", "av_flows.geojson"]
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
