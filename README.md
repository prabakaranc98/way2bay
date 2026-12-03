# way2bay

A field guide to San Francisco and the Bay Area, built from open data. It is for someone moving
here who needs, in one place:

- rent: studios and 1-bedrooms
- getting around: Stanford, Berkeley, robotaxis
- hills, and calm vs busy streets
- culture, groceries and kindness
- tech, capital and builders
- the stories behind places

Every number on the map is sourced and dated.

It is a static site (GitHub Pages) plus a Python pipeline that precomputes the data, with no
server and no API key. The map follows the owner's fern palette, where each green has one job.

## What it does

**Fourteen lenses**, each a different reading of the same map:

| Lens | What it shows |
|---|---|
| Live | Census rent with transit and SF neighborhoods |
| Rooms | HUD 2027 studio / 1BR fair-market rents by ZIP, plus a target-city table: HUD vs Census vs your Zumper reads |
| Move | Transit minutes to Stanford, Berkeley, FiDi or Mountain View; Bay Wheels; ferries; robotaxi notes (Waymo, Zoox, Nuro, Tesla, Cruise) with sources and dates; Zoox's own trip flows from CPUC filings |
| Types | Every lived-in tract grouped into 6 neighborhood types by k-means over 9 traits |
| Famous | Places sized by how many Wikipedia languages cover them; Wikipedia summaries on click |
| Culture | Bookshops, libraries, galleries, stages, cafés, and 16 culture corridors found by DBSCAN |
| Everyday | Groceries, bakeries, markets, notable grocers and independent bookshops |
| Ecosystem | Tech jobs per km² (LODES 2023); investors, big tech, AI labs, hubs, hackerspaces; 150 AI companies filterable by stage and AI segment, with sourced, dated funding |
| Kindness | Libraries, 700+ little free libraries, community gardens, food banks |
| Curiosity | Murals and public art, historic sites, landmarks, observatories |
| Outdoors | Slope, contour lines (feet), viewpoints, summits, trailheads; Topo, Satellite and 3D terrain |
| Nature | Land cover from ESA WorldCover (tree cover, chaparral, grassland/meadow, wetland/marsh), 574 named creeks (seasonal and culverted shown differently), 1,932 named trails; % tree cover per area |
| Care | SF police incident density, carefully framed |
| Scale | Manhattan dragged over SF at true scale |

**The other tabs:**
- **Ask the map** in plain English. A rule-based parser shows how it read your question, and
  when nothing matches every filter it shows the closest misses.
- **Plan** ranks home bases with transparent weights. **Compare** sets areas side by side.
- **Stories** holds 25 sourced facts, Wikipedia summaries for neighborhoods and cities, and your
  own notes.
- **For agents:** `site/llms.txt` documents the data, and `site/data/tools.json` gives 7 tools with
  JSON Schemas. The query code is pure ES modules that run in Node.

## Run it

```bash
make serve        # the map at http://localhost:8000 (site/data is already built)
make lab-serve    # the Lab at http://localhost:8001/lab/
```

Rebuild everything (Python 3.12 via `uv`; downloads about 1 GB once, cached in `data/raw/`):

```bash
make setup && make data     # fetch every source, build site/data/
make test                   # 21 data-correctness tests
make eval && make eval-v1 && make eval-v1-1   # frozen questions, scored against raw-source references
make smoke                  # headless browser walk of every lens (needs `make serve`)
```

## The Lab: map + AI + agents

`lab/` mirrors how a map service with AI on top is built: data layer, then query engine, then
tools, then agent, then evaluation. It asks one question: **how much of the Bay does a model know
from memory, and how much do grounded map tools add, per kind of question?**

- **BayGeoBench:** 148 frozen questions in 10 skills, generated with a fixed seed from way2bay's
  data: containment, walking time, nearest station, transit time, rent and hills comparisons,
  counting, fame, compass direction, and fresh facts as of Dec 2026.
- **Free baselines (done):**
  - always-first-option floor: 36%
  - tools oracle: 100% (an upper bound that checks the tools)
  - the map's rule parser routes 3 of 10 skills (29% of items); that gap is the measured case for
    an LLM layer
- **Agent harness** (`lab/harness/`), with three harnesses on any model:
  - closed-book;
  - 8 bespoke map tools;
  - a FreeHand-style harness: one read-only SQL tool, a descriptive prompt and a cost meter,
    adapted from Microsoft Research's FreeHand.

  Models run through OpenRouter, or Claude directly. A `--max-usd` budget guard stops each run.
  A free mock run checks the plumbing (`make lab-mock`). **No paid model runs yet.**

```bash
export OPENROUTER_API_KEY=...
.venv/bin/python lab/harness/run.py --provider openrouter --model <vendor/model> --harness freehand --limit 10 --max-usd 0.25
make lab-summary
```

Design and extension points: [ARCHITECTURE.md](ARCHITECTURE.md).

## Deploy (GitHub Pages)

Push this folder as a repository and enable Pages with "GitHub Actions" as the source.
`.github/workflows/pages.yml` publishes the map at `/site/`, the Lab at `/lab/` and a root
redirect. First load is about 1.5 MB gzipped.

## Data

| Layer | Source | Vintage |
|---|---|---|
| Rent, income, age, origin, education, commute mode | U.S. Census ACS 5-year (table-based summary files) | 2020–2024 |
| Studio / 1BR / 2BR fair-market rent by ZIP | HUD Small Area Fair Market Rents | FY2027 |
| Jobs and tech jobs where people work | Census LEHD LODES8 WAC | 2023 |
| Boundaries | Census TIGER cartographic (tracts, places, counties 2024; ZCTA 2020) | 2024 / 2020 |
| Transit minutes, stations, lines | BART, Caltrain, SFMTA Muni, VTA GTFS | service day 2026-12-09 |
| Neighborhoods, police incidents, street trees | DataSF | 2025-12-01 to 2026-11-30 |
| Places (13,500) | OpenStreetMap via Geofabrik NorCal extract (ODbL) | 2026-12-01 |
| Fame and stories | Wikidata (CC0), Wikipedia summaries (CC BY-SA) | 2026-12-03 |
| Elevation, slope, contours, hillshade | AWS Terrain Tiles (USGS 3DEP) | — |
| Satellite and topo basemaps | USGS The National Map | — |
| Bike share | Bay Wheels GBFS | snapshot 2026-12-03 |
| Robotaxi notes and trips | Operator and regulator pages; CPUC AV pilot data Q3 2026 (Zoox) | 2026-12-03 |
| Land cover | ESA WorldCover 10 m (CC BY 4.0) | 2021 |
| Creeks and trails | OpenStreetMap named waterways and paths (ODbL) | 2026-12-01 |
| AI companies and funding | Public sources only (company sites, press releases, reputable news), each figure linked and dated | 2026-12-03 |
| Curated places | Owner's notes + a sourced ecosystem list + the AI company list; a point only with a sourced address | 2026-12-03 |

Details, licenses and known issues: [DATA_CARD.md](DATA_CARD.md). Every raw download is recorded
in `data/raw/MANIFEST.json` with URL, time and sha256.

## Evaluation (2026-12-03)

| | Result | Objective |
|---|---|---|
| v0: 24 frozen planning questions | **20 / 24** (first run 18) | ≥ 20 |
| v1: 14 frozen questions for the new layers | **12 / 14** (first run 11 + browser check) | — |
| v1.1: 4 frozen questions for the Nature lens | **4 / 4** (first run) | — |
| Parser: v0 questions / v0 paraphrases / v1 questions | 23/24 · 22/24 · 14/14 | ≥ 18 to skip an LLM layer |
| Data-correctness tests | 21 / 21 | all |
| First-load data | 1.5 MB gzipped | ≤ 3 MB |
| Slowest query (Node) | < 20 ms | < 200 ms |

The failures and what they mean are in [EVAL.md](EVAL.md); every post-hoc change is in
[DECISIONS.md](DECISIONS.md).

## Known gaps

- **Transit model:** no SamTrans or AC Transit buses (both need a key), and no driving times.
- **Rent:** ACS rent covers all renters, so it runs below asking rent. HUD fair-market rent sits
  in between.
- **Robotaxis:** no operator publishes a service-area boundary as data, so none is drawn. Zoox
  trip flows are about 30% redacted.
- **Culture corridors:** DBSCAN misses linear strips such as Valencia Street.
- **Neighborhood types:** clusters overlap (silhouette 0.19) but are stable (adjusted Rand index
  0.99 across seeds).
- **AI companies:** 150 of the 200 aimed for. 130 are known only to the city, so they are in the
  Ecosystem list but not on the map. 57 have no citable total. Some totals are months old; each
  card says when.
- **Wikipedia:** the summary API rate-limited the fetch, so some places have fame but no summary
  yet.
- **Nature:** WorldCover marks tree cover, not forest density. Many park paths are unnamed or
  mapped as footways in OSM, so the named-trail layer is thinner than the real network.
- **"Sacramento"** in the target list is outside the nine Bay counties, so it isn't in Rooms.

## Layout

```
pipeline/   fetch_sources, extract_osm, fetch_wiki, build_* (tracts, transit, terrain, sf, scale, jobs_rooms, av, site_data, stories), segments
site/       index.html, css/, js/ (app.js UI; query/parse/exec/data.js pure), data/, llms.txt
eval/       questions.yaml (v0), questions_v1.yaml, paraphrases.yaml, answers*.mjs, reference*.py, results/
lab/        geo.py (tools), bench.py, run_baselines.py, summarize.py, harness/ (providers, harnesses, sqltool, run), index.html, data/, results/
tests/      test_data.py, smoke_browser.py
```
