# way2bay — architecture

[← way2bay](README.md) · [Lab](lab/README.md) · [All results](lab/RESULTS.md) · [Discovery study](lab/DISCOVERY.md) <!-- nav -->













way2bay is built the way a map service with AI on top is built, in five layers. Each layer has
one job, and every layer below the model is deterministic and testable on its own.

```mermaid
flowchart LR
  S[Public sources<br/>Census · HUD · LODES · GTFS · DataSF<br/>OSM · Wikidata · USGS · WorldCover · CPUC] --> P
  P[Pipeline · Python<br/>pipeline/*.py] --> D[Static data contract<br/>site/data/*.json · llms.txt · tools.json]
  D --> Q[Query engine · pure JS<br/>data · parse · exec · query]
  Q --> UI[Map UI · site/js/app.js]
  Q --> EV[Evaluation · eval/]
  D --> PQ[Parquet · SQL over HTTP]
  UI --> TX[URL state · text twin · page API]
  D --> G[Lab tools · geo.py · sqltool.py · solver.py · graph.py]
  G --> M[MCP server · lab/mcp/ → site/mcp/way2bay_mcp.py]
  M --> H[Agents · lab/agents/ · baygeo + evaluator]
  H --> B[Eval harness · lab/evals/ · BayGeoBench v0.1 + life tasks]
  B --> ST[gis-steward loop · .claude/]
```

## Principles

1. **Every number has a source and a date.** Raw downloads are recorded in
   `data/raw/MANIFEST.json` (URL, time, sha256). `meta.json → sources` carries them to the UI.
   Curated rows carry a source URL or are left unplaced. A figure without a date is flagged as
   undated, never given a guessed date.
2. **No server.** All computation that needs more than a browser (routing, clustering, raster
   statistics) runs in the pipeline. The site is static files on GitHub Pages.
3. **One query core, three callers.** `site/js/{data,parse,exec,query}.js` are pure functions with
   no DOM. The browser, the Node evaluation, and (mirrored in `lab/geo.py`) the agent tools use
   the same logic, so the eval scores what users see.
4. **Freeze the questions before the code.** Each release has a question file written before its
   features. References are recomputed from raw files by separate code. Post-hoc changes are
   logged in `DECISIONS.md`.
5. **Two-phase load.** The first render needs only tracts, neighborhoods, stations, lines and meta. Places,
   ZIP rents and stories arrive right after (`hydrate()` in data.js), so the map is interactive at 1.27 MB.
   Also **lazy where heavy.** First load is about 1.5 MB gzipped. The Nature layers (about 7 MB) load
   only when a Nature layer is turned on; the essentials (2.6 MB) only when a home is set or the
   Everyday lens needs them.
6. **One interface for people and agents.** Every view is a URL; every map view also writes its
   content as text into the page (`#view-text`); every table is also Parquet. A screen reader, a
   browser agent, a script with DuckDB and a person see the same facts.
7. **Personal data stays in the browser.** The home base lives in the URL only if you share it;
   the journal lives in localStorage and leaves only through Export.

## 1. Pipeline (`pipeline/`)

Run with `make data` (fetch, then build). Each script reads raw or interim files and writes
interim files or the site contract.

| Step | Script | Reads | Writes |
|---|---|---|---|
| Fetch | `fetch_sources.py` | Census, DataSF, GTFS, NYC, Geofabrik, HUD, LODES, ZCTA, GBFS | `data/raw/**` + MANIFEST |
| OSM places | `extract_osm.py` | NorCal PBF (pyosmium, two passes) | `data/raw/osm/{theme}.json` |
| Wiki | `fetch_wiki.py` | OSM Wikidata tags → Wikidata, Wikipedia REST | `data/raw/wiki/*.json` |
| Tracts | `build_tracts.py` | ACS tables, TIGER tracts | `interim/tracts.gpkg` |
| Transit | `build_transit.py` | 4 GTFS feeds | stations, lines, `interim/tract_transit.csv` |
| Terrain | `build_terrain.py` | AWS terrarium tiles | slope and elevation per tract / neighborhood |
| SF | `build_sf.py` | DataSF neighborhoods, SFPD, trees | `interim/sf_neighborhoods.gpkg` |
| Scale | `build_scale.py` | NYC boroughs, TIGER | Manhattan overlay, land areas |
| Jobs, rooms | `build_jobs_rooms.py` | LODES, HUD SAFMR, ZCTA | `interim/tract_jobs.csv`, `rooms.geojson` |
| Robotaxi | `build_av.py` | CPUC AV pilot Q3 2026 | `interim/tract_av.csv`, `av_flows.geojson` |
| Nature | `build_nature.py` | WorldCover tile, NorCal PBF | `landcover.png/json`, creeks, trails, shares |
| Assemble | `build_site_data.py` (+ `segments.py`) | all of the above, curated CSVs | tracts, neighborhoods, places, corridors, meta |
| Stories | `build_stories.py` | site data, wiki cache, mobility notes | `stories.json`, `mobility.json`, `tools.json`, `bikeshare.geojson` |
| v2 extract | `extract_v2.py` | NorCal PBF (two passes) | `raw/osm/living.json` (essentials + SF City Hall), `raw/osm/getaway_candidates.json` |
| Essentials | `build_living.py` | `living.json`, DataSF boundary | `living.geojson` (lazy) |
| Getaways | `build_getaways.py` | candidates, Wikidata (sitelinks, P625), Wikivoyage sitelinks, Wikipedia pageviews | `getaways.json` |
| Waymo | `build_waymo.py` | curated Waymo notes, Census places, CPUC Q3 2026 collisions, OSM, BART GTFS | `waymo.json` |
| Ground | `build_hazards.py` | USGS OFR 2006-1037 + 00-444 shapefiles (NAD27), CGS map services | `liquefaction`, `faults`, `tsunami`, `ground_effects`, `quakes`; per-area shares |
| v3 enrich | `build_v3.py` | site files, ACS B25034/B25035, GTFS, hazard shares | adds ground, building age, 15-minute score to tracts and neighborhoods; trains per hour to stations; `cities.json` |
| Parquet | `build_parquet.py` | site tables | `parquet/*.parquet` |

Key methods:
- **Transit:** reverse Connection Scan over BART, Caltrain, Muni and VTA timetables; arrival
  deadlines 8–10 am; typical = median, fastest = best journey.
- **Neighborhood types:** k-means on 9 standardized tract traits; names from rules over centroid
  z-scores.
- **Culture corridors:** DBSCAN plus concave hulls.
- **Fame:** Wikipedia language editions per Wikidata item, with brand items excluded.

## 2. Data contract (`site/data/`)

Documented for machines in `site/llms.txt`, and for people in `meta.json → fields` (label,
format, source, which direction is better, note).

- **First-load files:** tracts, neighborhoods, stations, transit_lines, places, manhattan_on_sf,
  meta, rooms, corridors, bikeshare, stories, mobility, tools, av_flows, ai_companies.
- **Curated rows** come from three files in `data/curated/`: the owner's `places.csv`, the sourced
  `ecosystem.csv` and `ai_companies.csv`. They fold into one row per organization by `name_key`.
  Each map feature records its origin in `curated_by` (`owner` | `list`).
  `ai_companies.json` keeps every company, including those with no point on the map.
- **Lazy files:** landcover.png/json, creeks, trails, living.
- **v2 first-load files:** waymo, getaways (small). **Parquet:** `parquet/*.parquet`, attributes plus lon/lat.

## 3. Query engine (`site/js/`)

| Module | Job |
|---|---|
| `data.js` | `prepare(raw)`: indexes, gazetteer (stations with aliases, neighborhoods), search entries |
| `parse.js` | free text → structured query (rule-based baseline; shows its reading as chips) |
| `exec.js` | structured query → result: `rank_areas`, `find_places`, `count_places`, `trip`, `plan`, `lookup`, `search`, `layer`, `tools` |
| `query.js` | the primitives: filters, ranking, planner (p5–p95 scaling), place search, near-lines, AEQD projection |
| `format.js` | number formats and source labels |
| `state.js` | the URL grammar: `decodeState` / `encodeState` (every view is a link) |
| `living.js` | `homeSummary`: rent, weekly commute, nearest essentials, Waymo, for any point |
| `journal.js` | want-to-go / been-there marks with notes, in localStorage; `nextDiscovery` |
| `palette.js` | the one box: places, lenses, actions (`home …`, `compare …`) and questions |
| `viewtext.js` | `describeView` / `toLines`: the text twin of the current view |
| `mybay.js` | HTML for the home bar, home card, home comparison and journal |
| `compare.js` | values and Bay percentiles for any city, neighborhood, tract or home; presets |
| `tradeoff.js` | rent-vs-commute points, the Pareto frontier, the chart's SVG |
| `tour.js` | the guided tour's stops, every number computed from the loaded data |

## 4. Map UI (`site/js/app.js`, `site/css/app.css`)

- **Lenses** are configuration. Each declares its geography (`tract`, `nb`, `zip`, `types`,
  `none`), a default metric, the layers it turns on, and up to three category slots with
  identity colours.
- **Palette:** the owner's fern roles (forest titles, deep-fern links, fern = the one mark, olive
  labels, lichen resting dots, bark = stories, charcoal = about, moss = curiosity). Data marks
  use a separate set validated for colour-vision deficiency, at most three per lens.
- **Basemaps:** OpenFreeMap vector, USGS satellite and topo rasters, AWS terrain for hillshade,
  3D terrain and live contours (`maplibre-contour`).

### Access for agents (v2)

| Agent can… | Use | Cost |
|---|---|---|
| run SQL | DuckDB on `site/data/parquet/*.parquet` over HTTPS (range requests, CORS open) | a few kB per query |
| fetch files | the JSON/GeoJSON files and `llms.txt` | whole files |
| drive a browser | the URL grammar (`state.js`), then read `#view-text` | one page load |
| run JavaScript in the page | `way2bay.describe()`, `way2bay.go({...})`, `way2bay.setHome()` | none |

No server and no key: everything above is static files on GitHub Pages.

## 5. Evaluation (`eval/`, `tests/`)

| Set | Questions | Reference | Command |
|---|---|---|---|
| v0 | 24 planning questions + 24 paraphrases | `reference.py` (raw ACS, GTFS, OSM, fresh DataSF queries) | `make eval` |
| v1 | 14 questions for v1 layers | `reference_v1.py` (raw HUD, LODES, OSM, Wikidata; k-means refit) | `make eval-v1` |
| v1.1 | 4 Nature questions | `reference_v1_1.py` (raw PBF pass, raster mask) | `make eval-v1-1` |
| Data | 21 correctness tests (incl. AI figures sourced and dated) | — | `make test` |
| Browser | every lens, asks, contours, satellite, dark mode, mobile | Playwright | `make smoke` |
| v2 tasks | 9 tasks in the owner's words, steps counted, v1 vs v2 | scripted browser (`tests/ux_tasks.py`) | `make eval-v2`, `make eval-v2-baseline` |
| v2 agent access | URL round-trip, answers in DOM text, state by URL, page API, SQL over HTTP, docs | `tests/ux_tasks.py`, `eval/reference_v2.py` | `make eval-v2` |
| v2 data | essentials, getaways, Waymo, Parquet vs JSON | `reference_v2.py` (own OSM pass, raw CPUC CSV) | `make eval-v2` |
| Pure modules | URL state, the one box, home summary, journal, compare, frontier, tour | Node (`tests/test_pure.mjs`, run by `make test`) | `make test` |
| v3 tasks | 9 first-visitor tasks incl. phone and load bytes, v2 vs v3 | `tests/ux_tasks_v3.py` | see README |
| v3 data | ground, CGS counts, GTFS frequency, ACS age, 15-minute score, cities | `eval/reference_v3.py` | see README |

## 6. Lab (`lab/`)

The method, layer by layer with its references, is in [lab/METHOD.md](lab/METHOD.md). The results are in
[lab/RESULTS.md](lab/RESULTS.md).

- **Tools** (deterministic, read-only, one resolver `solver.matches`):
  - `geo.py`: 8 map tools.
  - `sqltool.py`: `SqlTool` (v0.1 schema) and `AtlasTool` (all 13 Parquet tables plus `rail_edges`), with external
    access off and configuration locked.
  - `solver.py`: `solve(spec)`, constraint plans for walk, nearby, weekend, companies and home_city.
  - `graph.py`: the Bay graph (rides, transfers, walks, in, similar) with node, neighbors, route and reach tools.
    Rail edges come from `pipeline/build_graph.py`; checks are in `tests/test_graph.py`.
- **MCP** (`lab/mcp/`):
  - `server.py`: mcp 2.x low-level server over stdio. Toolsets: bespoke, sql, atlas, solver, graph.
  - `build.py` (stdlib only): embeds the tool modules into `site/mcp/way2bay_mcp.py`, with a PEP 723 header, the
    `server.json` card and the `site/mcp/` page. The Pages workflow runs it on every deploy.
- **Agents** (`lab/agents/`):
  - `baygeo`: LangChain `create_agent`, with tools through `langchain.mcp.MCPAdapter`. Middleware:
    `TraceMiddleware` records every call (reasoning, tokens, cost, seconds); `ModelCallLimitMiddleware` caps them.
    Seven arms, each a prompt plus a tool set, in `agent.py` and `prompts.py`.
  - `evaluator`: writes tasks with structured output, never golds. `curate.py` runs each gold query.
  - Shared: `models.py` (OpenRouter, cost), `middleware.py`, `mcp_client.py`.
- **Evals** (`lab/evals/`):
  - `run.py`: models × arms × bench, resumable, with traces, a manifest and the ledger.
  - `life_tasks.py` + `verify.py`: life tasks from templates, graded by checks.
  - `reference.py` and `scripted.py`: the oracle and mock.
  - `analyze.py`: outcome, the C05 process scorecard, calibration, trajectory, taxonomy.
  - `export.py`: Parquet.
  - `gaps.py`: the backlog.
  - `data_quality.py`.
  - `ledger.py`: the $2 cap.
- **Data procurement** (`lab/procure/`): `rounds.py` (extract → verify with a page fetch → propose → apply) and `ledger.py`
  (Firecrawl calls and credits).
- **Baselines** (`run_baselines.py`): first-option floor, tools oracle, rule-parser routing. **Page** (`index.html`):
  architecture, benchmark, v0.1 results, life tasks and their results.

## 7. Deployment

`.github/workflows/pages.yml` publishes `/site/` (map), `/lab/` (Lab) and a root redirect, on
push to `main`. Nothing secret is in the repository. API keys are read from the environment
only.

## Extending

- **New source:**
  1. Add a `fetch()` call (it records to MANIFEST).
  2. Register it in `_commons/catalog/datasets.md`.
  3. Add its fields to `FIELDS` and `SOURCE_INFO` in `build_site_data.py`.
- **New lens:**
  1. Add an entry to `LENSES` in `app.js` (set, metric, layers, slots).
  2. Freeze its questions in a new `eval/questions_*.yaml` *before* writing it.
- **New model:** `make lab-run MODEL=<vendor/model> ARGS="--arms closed,analyst,solver"` (OpenRouter; the ledger caps spend).
- **New arm:** add a prompt in `lab/agents/baygeo/prompts.py` and an entry in `ARMS` (`agent.py`): a prompt plus a tool set.
- **New tool:** a function and schema in a `lab/*.py` tool module, registered in `lab/mcp/server.py` and `build.py`;
  then `make mcp mcp-check lab-check`.
- **New task family:** a template in `lab/evals/life_tasks.py` (it must build a reference plan) plus its checks in
  `verify.py`; the free oracle must pass it before any paid run.

## Next directions (not built)

- **Done since this list was written:** the MCP server (live), the solver, the Bay graph, life tasks, and the
  process and data-quality evals. See lab/RESULTS.md.

- **A real browser agent on the v2 tasks (B01).** Built and checked for free (`eval/browser_agent.py`,
  protocol in EVAL.md); the paid run needs a model key and a budget. It measures whether the text twin and
  URL grammar make an LLM browser agent succeed in fewer steps than on v1.
- **GPU brushing** (deck.gl over MapLibre): drag rent and commute sliders and watch tracts and places
  filter live. Sun, shade and fog only if a fog-frequency source checks out.

- **Context optimization across harnesses.** The owner's interest is "multiple contextual
  optimization": tuning what reaches the model (system prompt, schema description, meter, tool
  descriptions) against BayGeoBench, with a train/test split. A reflective prompt-evolution
  method (GEPA-style) is one candidate. It must be judged on held-out items, and against the
  FreeHand claim that less scaffolding wins on frontier models.
- **BayGeoBench redesign.** The owner wants it built differently. Candidates: real questions in
  the owner's own words, multi-step planning tasks, and freshness items that update monthly.
- **Coverage.** SamTrans and AC Transit need a 511.org key. Culture corridors need linear-street
  clustering.
