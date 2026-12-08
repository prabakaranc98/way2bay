# Data card — way2bay site data (v0, built 2026-12-03)

[← way2bay](README.md) · [Lab](lab/README.md) · [All results](lab/RESULTS.md) · [Discovery study](lab/DISCOVERY.md) <!-- nav -->













| Field | Value |
|-------|-------|
| Source / publisher | U.S. Census Bureau (ACS, TIGER); DataSF / SFPD; BART, Caltrain, SFMTA, VTA (GTFS); OpenStreetMap contributors (via Geofabrik); AWS Terrain Tiles (USGS 3DEP); NYC Open Data; owner's notes |
| URL / endpoint | every raw file's URL, retrieval time and sha256: `data/raw/MANIFEST.json` |
| Catalog id (`_commons/catalog/datasets.md`) | census-acs5-2024-tracts, census-tiger-cb-2024, datasf-analysis-neighborhoods, datasf-sfpd-incidents, datasf-street-trees, gtfs-bart, gtfs-caltrain, gtfs-sfmta-muni, gtfs-vta, geofabrik-norcal-osm, aws-terrain-tiles, nyc-borough-boundaries |
| License / terms | Census: public domain. DataSF: ODC PDDL. OSM: ODbL 1.0 (attribution; share-alike on derived databases, so site/data/places.geojson is ODbL). GTFS: agency terms; SFMTA Transit Data License Agreement (attribution, no implied endorsement). Terrain: public domain/attribution. Zumper figures: hand-read and quoted with attribution, never scraped. |
| Access method | bulk download (ACS table-based summary files, TIGER zips, GTFS zips, Geofabrik PBF), Socrata API (DataSF, NYC), XYZ tiles (terrain) |
| Format, size | raw ≈ 1 GB (OSM extract 658 MB); site/data 4.9 MB (0.96 MB gzip) |
| Time span, refresh cadence | ACS 2020–2024 (next: 2021–2025 in Dec 2026, then yearly); SFPD 2025-12-01..2026-11-30 (refresh monthly); GTFS service day 2026-12-09 (feeds expire Jan 2027; refresh each service change); OSM 2026-12-01 |
| Unit of observation (one row = ?) | tracts.geojson: one 2024 census tract (1,765, nine Bay Area counties). neighborhoods.geojson: one DataSF Analysis Neighborhood (41). stations.geojson: one BART/Caltrain station (79). places.geojson: one OSM node/way or curated place (~8,050). |
| Key fields | see `site/llms.txt` and `meta.json → fields` |
| Contains PII? How handled? | No. SFPD data is aggregated to neighborhood × category × hour before download; no incident points are stored or published. Curated places are public venues and companies. |

## How collected
- **ACS**: a survey of ~3.5 million addresses a year, pooled over 5 years; tract estimates
  carry margins of error (stored for rents as `*_moe`). Medians are top-coded (rent $3,501+,
  income $250,001+).
- **SFPD incident reports**: reports filed by officers or online. They reflect reporting
  behavior and enforcement as well as crime: drug-offense counts follow enforcement focus.
  Some incidents lack a neighborhood (4,031 rows in the 12 months).
- **GTFS**: published schedules, not observed performance. Delays, bunching and cancellations
  are not in the transit minutes.
- **OpenStreetMap**: volunteer-mapped; dense, well-mapped in SF and Berkeley, thinner in suburbs.
- **Curated**: the owner's own notes; coordinates only from OSM/Photon responses (57 of 71).

## Known issues
- ACS gross rent includes long rent-controlled tenancies and subsidized units, so it sits far
  below asking rents, and the lowest-rent tracts are often public housing or special-use tracts.
- 295 tracts are top-coded at $3,501+ rent; 36 have no rent estimate; most tracts have no studio estimate.
- 7 ACS tracts have no cartographic boundary (water-only), so 1,765 of 1,772 are drawn.
- SF Analysis Neighborhoods were drawn on 2010 tracts; 2020 tracts are assigned by representative point.
- Transit model: BART, Caltrain, Muni, VTA only; no SamTrans, AC Transit, ferries or driving.
- Slope depends on resolution: SF neighborhoods use 7.5 m pixels, tracts 30 m, so don't compare the two.
- SFPD: some incidents carry multiple offense rows; totals use distinct incident ids, but
  category subtotals can count one incident in two categories.
- OSM ways are placed at the mean of their nodes; relations (some big parks, campuses) are skipped.

## Splits
Not a learning task. The evaluation set is `eval/questions.yaml` (24 questions) plus
`eval/paraphrases.yaml`, frozen 2026-12-03 before site code existed.
Test set frozen on: 2026-12-03

## Pipeline
`pipeline/fetch_sources.py → extract_osm.py → build_tracts.py → build_transit.py →
build_terrain.py → build_sf.py → build_scale.py → build_site_data.py`
Reproduce: `make setup && make data` (then `make test`, `make eval`).


## v1 additions (2026-12-03)

| Layer | Source | License | Access | Notes |
|---|---|---|---|---|
| Studio / 1BR / 2BR rent by ZIP | HUD Small Area Fair Market Rents FY2027 | public domain | xlsx download | 40th-percentile gross rent, recent movers; ZIPs assigned to cities by ZCTA representative point |
| ZIP boundaries | Census ZCTA 2020 cartographic | public domain | zip shapefile | ZCTAs approximate USPS ZIPs |
| Jobs by tract | Census LEHD LODES8 WAC 2023 | public domain | csv.gz | counted at the workplace; tech = NAICS 51 + 54 |
| Fame | Wikidata sitelinks | CC0 | wbgetentities API | items mapped under 3+ names treated as brands (no fame) |
| Stories | Wikipedia page summaries | CC BY-SA 4.0 | REST API | attribution and link shown in the UI; partial (rate-limited) |
| Bike share | Bay Wheels GBFS 2.3 | Bay Wheels data license | JSON snapshot | station locations only |
| Robotaxi notes | operator and regulator pages | quoted with links | fetched 2026-12-03 | 18 operators, 88 sourced facts; no service-area polygons published |
| Robotaxi trips | CPUC AV pilot quarterly data Q3 2026 (Zoox driverless trip-level) | public record | zip | 60,841 trips, 30% fully redacted; tract to tract |
| Land cover | ESA WorldCover 2021 v200 (10 m) | CC BY 4.0 | COG tile N36W123 | tree cover of any density; shrubland under-detected |
| Creeks, trails | OpenStreetMap (Geofabrik NorCal) | ODbL 1.0 | local PBF | named waterways and paths only; coverage uneven |
| AI companies | company sites, press releases, reputable news (Firecrawl search/scrape); research log in `data/curated/ai_companies_log.md` | quoted with links | fetched 2026-12-03 | 150 companies, 93 sourced totals, 20 with a street address; totals can include debt, differ by source, and 17 predate the last round |

v2 sources:

| Layer | Source | License | Access | Caveats |
|---|---|---|---|---|
| Essentials | OSM (Geofabrik NorCal), named elements in the core bbox | ODbL 1.0 | local PBF pass (`extract_v2.py`) | OSM coverage of laundries and gyms is uneven; restaurants are only named ones |
| Getaway candidates | OSM elements with a wikidata tag (parks, protected areas, reserves, beaches, peaks, lakes, towns) | ODbL 1.0 | local PBF pass | relations carry no location here; their coordinates come from Wikidata P625 |
| Getaway coordinates, descriptions, guide links | Wikidata (P625, en description, enwikivoyage sitelink) | CC0 | wbgetentities, query service | one coordinate per item (the first P625) |
| Getaway ranking | English Wikipedia pageviews, last 60 days (action API, no redirects followed) | CC0 (pageview data) | 50 titles per request, Retry-After honoured | a winter window; an item's own article only |
| Waymo cities | Waymo help-centre service-area map (cities labelled; sourced text in `mobility_notes.json`) + Census places 2024 | facts quoted with link | — | a city on the list is not served street by street |
| Waymo evidence | CPUC AV deployment data Q3 2026, `Incidents_Location` (collisions by tract) | public record | zip | proof of operation only; trip locations are redacted |
| Waymo pickup points | OSM elements by name near SFO/SJC; BART GTFS for Berryessa | ODbL / BART terms | local PBF pass | SFO International Terminal is mapped as a relation and has no point here |

v3 sources:

| Layer | Source | License | Caveats |
|---|---|---|---|
| Liquefaction, fill | USGS OFR 2006-1037 (Witter et al.); OFR 00-444 (Knudsen et al.) where 2006 has no coverage | Public domain | NAD27 → WGS84 without a grid (~10 m); susceptibility, not prediction; shares are of land area in EPSG:3310 |
| Ground failure 1906/1989 and others | USGS OFR 00-444 part 5 (Youd & Hoose 1978; Tinsley et al. 1998) | Public domain | "no damage" records dropped; locations as mapped then |
| Fault traces | CGS Alquist-Priolo (official) | Public (CA) | regulatory traces only; distances from tract centres |
| Tsunami zones | CGS tsunami hazard areas (Evacuate = Yes) | Public (CA) | evacuation planning zones |
| Historic quakes M5.5+ | CGS layer of USGS ComCat events | Public | epicentres; the 1906 epicentre is offshore |
| Building age | ACS B25034, B25035 | Public domain | "1939 or earlier" coded 1938 |
| Train frequency | BART, Caltrain GTFS, Wed 2026-12-09 | operators' terms | scheduled, both directions, all lines |

AI company list, known issues: 57 companies have no citable total. Several have their headquarters
outside the Bay and only an office here (Mistral, Crusoe). Status changes the research found
(xAI and Cursor sold to SpaceX, Rivos to Meta, Cerebras public) rest on news reports read on
2026-12-03. Pending deals are noted per company. Stage comes from the last disclosed round
(Series D or later = growth). The segment is a judgement from the company's own description.

Known issues added in v1: HUD SAFMRs are voucher benchmarks, not listing medians. Zoox flows
show where Zoox chose to operate in Q3 2026, not demand. Wikipedia fame favours old, global
landmarks and organizations headquartered here.


## 2026-12-07 additions
- **Rail graph** (`site/data/rail_edges.json`, `parquet/rail_edges.parquet`, built by `pipeline/build_graph.py`):
  - 169 BART and Caltrain ride edges: median timetable minutes between consecutive stops on weekday trips leaving
    07:00-10:00, service day 2026-12-09, from the same GTFS as the transit model.
  - The Millbrae BART↔Caltrain transfer (walking + 2 min).
  - **Known limits:** no VTA, Muni or buses, and transfers only within 500 m. It is directed, so the Gilroy branch is
    one-way in the morning. `tests/test_graph.py` checks connectivity, symmetry, plausibility, and agreement with the
    transit model within each system.
- **AI company valuations** (`valuation_usd`, `valuation_date`, `valuation_src`, `valuation_basis`):
  - Recorded only when a fetched source states the valuation and its basis is post-money. Six companies as of
    2026-12-07.
  - 16 more stated without a basis are held for the owner's decision.
  - Sources: gis-steward web refresh (48 web calls) and a capped Firecrawl provider pull (20 credits), each change
    logged in `data/curated/ai_companies_log.md`.
- **Data quality is now measured** (`lab/evals/data_quality.py` → `lab/results/DATA_QUALITY.md`): freshness,
  completeness, provenance and consistency per record.
