"""Fetch every open source way2bay is built from (cached in data/raw/).

Run:  .venv/bin/python pipeline/fetch_sources.py [census|sf|gtfs|nyc|osm|v1|all]
"""
from __future__ import annotations

import sys

import requests

from common import BAY_COUNTIES, RAW, STATE, UA, fetch, record

ACS_YEAR = 2024  # ACS 5-year 2020-2024, the latest release as of 2026-12
ACS_BASE = (f"https://www2.census.gov/programs-surveys/acs/summary_file/{ACS_YEAR}/"
            f"table-based-SF/data/5YRData/acsdt5y{ACS_YEAR}-{{table}}.dat")
ACS_TABLES = {
    "b01001": "Sex by age",
    "b01002": "Median age",
    "b01003": "Total population",
    "b03002": "Hispanic or Latino origin by race",
    "b05012": "Nativity (native / foreign-born)",
    "b08301": "Means of transportation to work",
    "b15003": "Educational attainment, 25+",
    "b19013": "Median household income",
    "b25003": "Tenure (owner / renter)",
    "b25031": "Median gross rent by bedrooms",
    "b25064": "Median gross rent",
    "b25034": "Year structure built",          # v3: building age
    "b25035": "Median year structure built",   # v3: building age
}

SF_SODA = "https://data.sfgov.org/resource"


def census() -> None:
    # Cartographic boundary tracts (generalized, 1:500k), 2024 vintage = ACS 2024 geography.
    fetch("tiger_cb_tracts_ca_2024",
          "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_06_tract_500k.zip",
          RAW / "census" / "cb_2024_06_tract_500k.zip")
    fetch("tiger_cb_places_ca_2024",
          "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_06_place_500k.zip",
          RAW / "census" / "cb_2024_06_place_500k.zip")
    fetch("tiger_cb_counties_us_2024",
          "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip",
          RAW / "census" / "cb_2024_us_county_500k.zip")
    # ACS tables are nationwide files for every geography. Stream them and keep the header
    # plus Bay Area census tracts only (GEO_ID 1400000US06<county>...).
    prefixes = tuple(f"1400000US{STATE}{c}" for c in BAY_COUNTIES)
    for table, label in ACS_TABLES.items():
        dest = RAW / "census" / f"acs5y{ACS_YEAR}_{table}_bay_tracts.psv"
        if dest.exists() and dest.stat().st_size > 0:
            continue
        url = ACS_BASE.format(table=table)
        print(f"  streaming {table} ({label})")
        kept = 0
        with requests.get(url, headers=UA, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(dest, "w") as out:
                r.encoding = "utf-8"
                for i, line in enumerate(r.iter_lines(decode_unicode=True)):
                    if i == 0 or line.startswith(prefixes):
                        out.write(line + "\n")
                        kept += 1
        record(f"acs5y{ACS_YEAR}_{table}", url, dest,
               note=f"{label}; filtered to {kept - 1} Bay Area tracts")


def sf() -> None:
    fetch("datasf_analysis_neighborhoods", f"{SF_SODA}/j2bu-swwd.geojson",
          RAW / "sf" / "analysis_neighborhoods.geojson", params={"$limit": 1000})
    # SFPD incident reports, 12 full months ending 2026-11-30, aggregated server-side.
    # One incident can have several rows (one per offense code), so count distinct ids.
    where = ("incident_datetime >= '2025-12-01T00:00:00' AND "
             "incident_datetime < '2026-12-01T00:00:00'")
    fetch("datasf_sfpd_incidents_12mo_agg", f"{SF_SODA}/wg3w-h783.json",
          RAW / "sf" / "sfpd_incidents_2025-12_2026-11_agg.json",
          params={
              "$select": ("analysis_neighborhood, incident_category, incident_subcategory, "
                          "date_extract_hh(incident_datetime) AS hh, "
                          "count(distinct incident_id) AS n"),
              "$where": where,
              "$group": "analysis_neighborhood, incident_category, incident_subcategory, hh",
              "$limit": 200000,
          },
          note="12 months 2025-12-01..2026-11-30, distinct incident_id per group")
    fetch("datasf_sfpd_incidents_12mo_by_nhood", f"{SF_SODA}/wg3w-h783.json",
          RAW / "sf" / "sfpd_incidents_2025-12_2026-11_by_nhood.json",
          params={
              "$select": ("analysis_neighborhood, "
                          "sum(case(date_extract_hh(incident_datetime) >= 20 OR "
                          "date_extract_hh(incident_datetime) < 6, 1, true, 0)) AS rows_night, "
                          "count(distinct incident_id) AS n"),
              "$where": where,
              "$group": "analysis_neighborhood",
              "$limit": 1000,
          },
          note="12 months, distinct incident_id per neighborhood (exact totals)")
    fetch("datasf_street_trees", f"{SF_SODA}/tkzw-k3nq.json",
          RAW / "sf" / "street_trees_points.json",
          params={"$select": "latitude, longitude", "$where": "latitude IS NOT NULL",
                  "$limit": 400000})


def gtfs() -> None:
    fetch("gtfs_bart", "https://www.bart.gov/dev/schedules/google_transit.zip",
          RAW / "gtfs" / "bart.zip")
    fetch("gtfs_caltrain", "https://data.trilliumtransit.com/gtfs/caltrain-ca-us/caltrain-ca-us.zip",
          RAW / "gtfs" / "caltrain.zip")
    # SFMTA's current feed (listed as active in the Mobility Database, mdb 2886);
    # the older gtfs.sfmta.com host timed out on 2026-12-03.
    fetch("gtfs_sfmta_muni", "https://muni-gtfs.apps.sfmta.com/data/muni_gtfs-current.zip",
          RAW / "gtfs" / "muni.zip", timeout=300)
    fetch("gtfs_vta", "https://gtfs.vta.org/gtfs_vta.zip", RAW / "gtfs" / "vta.zip", timeout=300)
    # SamTrans and AC Transit need a 511.org / AC Transit API key; not fetched yet.


def osm() -> None:
    # Geofabrik Northern California extract (~660 MB). Overpass mirrors timed out on 2026-12-03.
    fetch("osm_geofabrik_norcal", "https://download.geofabrik.de/north-america/us/california/norcal-latest.osm.pbf",
          RAW / "osm" / "norcal-latest.osm.pbf", timeout=1800,
          note="Geofabrik Northern California extract (ODbL)")


def v1() -> None:
    """v1 layers: HUD Small Area FMRs, LEHD LODES jobs, ZIP boundaries, Bay Wheels stations."""
    fetch("hud_safmr_fy2027", "https://www.huduser.gov/portal/datasets/fmr/fmr2027/FY27_safmrs.xlsx",
          RAW / "hud" / "FY27_safmrs.xlsx", note="HUD Small Area Fair Market Rents FY2027 (40th pct gross rent, recent movers)")
    fetch("lodes8_ca_wac_2023", "https://lehd.ces.census.gov/data/lodes/LODES8/ca/wac/ca_wac_S000_JT00_2023.csv.gz",
          RAW / "lodes" / "ca_wac_S000_JT00_2023.csv.gz", note="LEHD LODES8 Workplace Area Characteristics, all jobs, 2023")
    fetch("tiger_cb_zcta_2020", "https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_zcta520_500k.zip",
          RAW / "census" / "cb_2020_us_zcta520_500k.zip", timeout=600)
    fetch("gbfs_baywheels_stations", "https://gbfs.lyft.com/gbfs/2.3/bay/en/station_information.json",
          RAW / "mobility" / "baywheels_station_information.json", note="Bay Wheels GBFS snapshot")


def nyc() -> None:
    fetch("nyc_borough_boundaries", "https://data.cityofnewyork.us/resource/gthc-hcne.geojson",
          RAW / "nyc" / "borough_boundaries.geojson")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    steps = {"census": census, "sf": sf, "gtfs": gtfs, "nyc": nyc, "osm": osm, "v1": v1}
    for name, fn in steps.items():
        if what in (name, "all"):
            print(f"== {name}")
            fn()
    print("done")
