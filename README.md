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

**Seventeen lenses in five groups** (Live, Move, Explore, Work, Tools), each a different reading of the same map:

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
| Ground | USGS liquefaction susceptibility and artificial fill, active fault traces, historic M5.5+ earthquakes, where the ground failed in 1906 and 1989, tsunami zones |
| Waymo | The 20 cities on Waymo's own service-area map, tracts where a Waymo drove (CPUC collision reports, Q3 2026), and pickup points at SFO, SJC and Berryessa BART |
| Getaways | Parks, beaches, lakes, peaks, reserves and towns 25–350 km away, ranked by how many people read about them, with travel-guide links |
| Scale | Manhattan dragged over SF at true scale |

**My Bay** is the personal layer:
- **Home base.** Type `home` and a place, or use "Set as home" on any card. The card shows:
  - HUD studio and 1-bedroom rent
  - your week on transit (one Stanford and one Berkeley trip, there and back)
  - the nearest grocery, pharmacy, laundry, gym, hardware store, post office and shopping, in walking minutes
  - cafés, bookshops and restaurants within 10 minutes
  - whether Waymo serves your city
- **Compare.** A second home can be compared side by side.
- **Journal.** Mark any place or getaway as "Want to go" or "Been there", with a note and a date.
  The marks form your own map layer and suggest a next discovery nearby. They stay in this browser;
  Export and Import move them.

**First visit:** a short intro with six ways in, and a 60-second tour of eight findings computed from the
data, each with its sources.

**Compare** any four cities, San Francisco neighborhoods or homes side by side. Each value shows where it sits
among the Bay's census tracts, and the comparison is a shareable link.

**Plan** opens with a rent-vs-commute chart for every tract, with the frontier marked: the tracts where nothing
is both cheaper and closer.

**Cards:**
- Station cards show trains per hour and the last train.
- Area cards show ground, building age and the 15-minute score.

**One box for everything (⌘K or /):** places, lenses, actions (`home Glen Park`, `compare Downtown
Berkeley`, `share`) and questions, which still go to the rule-based parser.

**The other tabs:**
- **Ask the map** in plain English. A rule-based parser shows how it read your question, and
  when nothing matches every filter it shows the closest misses.
- **Plan** ranks home bases with transparent weights. **Compare** sets areas side by side.
- **Stories** holds 25 sourced facts, Wikipedia summaries for neighborhoods and cities, and your
  own notes.
- **For agents:**
  - Every view is a URL (`#lens=getaways&trip=day`, `#home=lon,lat`).
  - The page writes each view as text (the ¶ button, `#view-text`).
  - Agents that run JavaScript can use `way2bay.describe()` and `way2bay.go({...})`.
  - Every table is also Parquet, which DuckDB can query over HTTPS without downloading whole files.
  - `site/llms.txt` documents all of it, and `site/data/tools.json` gives 7 tools with JSON Schemas.

## Run it

```bash
make serve        # the map at http://localhost:8000 (site/data is already built)
make lab-serve    # the Lab at http://localhost:8001/lab/
```

Rebuild everything (Python 3.12 via `uv`; downloads about 1 GB once, cached in `data/raw/`):

```bash
make setup && make data     # fetch every source, build site/data/
make test                   # data-correctness tests + Node checks of the pure modules
make eval && make eval-v1 && make eval-v1-1   # frozen questions, scored against raw-source references
make smoke                  # headless browser walk of every lens (needs `make serve`)
make eval-v2                # the 9 v2 tasks in a browser, agent-access checks, data references (needs `make serve`)
make eval-v2-baseline       # the same tasks on v1 (commit c0b49d8)
python3 tests/ux_tasks_v3.py http://127.0.0.1:8000/ v3 eval/results/ux_v3.json && .venv/bin/python eval/reference_v3.py eval/results/ux_v3.json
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
| Essentials (pharmacy, laundry, gym, hardware, post, restaurants, shopping) | OpenStreetMap via Geofabrik (ODbL) | 2026-12-01 |
| Getaways | OpenStreetMap + Wikidata (CC0: coordinates, descriptions, Wikivoyage links) + English Wikipedia pageviews | 60 days to 2026-12-06 |
| Waymo | Waymo's service-area map (cities named), CPUC AV deployment data Q3 2026 (collisions by tract), OSM | 2026-12-03 |
| Liquefaction, artificial fill, ground failure 1906/1989 | USGS Open-File Reports 2006-1037 and 00-444 (public domain) | 2006 / 2000 |
| Active faults, tsunami zones, historic quakes | California Geological Survey (Alquist-Priolo traces; USGS ComCat events) | fetched 2026-12-06 |
| Building age | Census ACS B25034, B25035 | 2020–2024 |
| Trains per hour, last train | BART and Caltrain GTFS | service day 2026-12-09 |

Details, licenses and known issues: [DATA_CARD.md](DATA_CARD.md). Every raw download is recorded
in `data/raw/MANIFEST.json` with URL, time and sha256.

## Evaluation (2026-12-03)

| | Result | Objective |
|---|---|---|
| v0: 24 frozen planning questions | **20 / 24** (first run 18) | ≥ 20 |
| v1: 14 frozen questions for the new layers | **12 / 14** (first run 11 + browser check) | — |
| v1.1: 4 frozen questions for the Nature lens | **4 / 4** (first run) | — |
| v2: 9 tasks in the owner's words, scripted browser | **9 / 9** in 1–5 steps (v1: 1 / 9) | ≥ 8 |
| v2: agent access (URL round-trip, answers in DOM text, state by URL, page API, docs) | **all pass**; SQL over HTTP waits for the deploy | all |
| v2: data vs raw-source references | **5 / 5** | all |
| v3: 9 first-visitor tasks (intro, tour, compare, chart, ground, trains, 15-min, phone, load) | **9 / 9** (v2: 1 / 9) | ≥ 8 |
| v3: data vs raw-source references | **5 / 5** | all |
| Parser: v0 questions / v0 paraphrases / v1 questions | 23/24 · 22/24 · 14/14 | ≥ 18 to skip an LLM layer |
| Data-correctness tests (incl. Node checks of the pure modules) | 30 / 30 | all |
| Data + code before the map is interactive | 1.27 MB compressed (v2: 1.98) | ≤ 2 MB |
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
- **Getaways:** ranked by English Wikipedia reads over 60 days (a winter window). News can lift a
  town (Firebaugh), and "Bliss Hill" ranks high because OSM links it to the Windows XP photograph.
  Distances are straight lines, not driving.
- **Ground:** liquefaction maps show susceptibility, not prediction. The 2006 USGS map leaves out northern San
  Francisco, where the 2000 map is used. NAD27 coordinates are converted without a grid (accurate to ~10 m).
- **Rent vs commute:** with Census medians, the frontier's cheapest tracts are the Tenderloin and SoMa, whose
  low medians come from SROs and rent-controlled leases. The chart offers HUD studio rent instead.
- **Waymo:** cities named on Waymo's map are not served street by street; the CPUC evidence shows
  where Waymo drove, not where it picks up.
- **"Sacramento"** in the target list is outside the nine Bay counties, so it isn't in Rooms.

## Layout

```
pipeline/   fetch_sources, extract_osm, fetch_wiki, build_* (tracts, transit, terrain, sf, scale, jobs_rooms, av, site_data, stories), segments
site/       index.html, css/, js/ (app.js UI; query/parse/exec/data.js pure), data/, llms.txt
eval/       questions.yaml (v0), questions_v1.yaml, paraphrases.yaml, answers*.mjs, reference*.py, results/
lab/        geo.py (tools), bench.py, run_baselines.py, summarize.py, harness/ (providers, harnesses, sqltool, run), index.html, data/, results/
tests/      test_data.py, smoke_browser.py
```
