# Evaluation spec — way2bay

[← way2bay](README.md) · [Lab](lab/README.md) · [All results](lab/RESULTS.md) · [Discovery study](lab/DISCOVERY.md) <!-- nav -->













Written 2026-12-03 before building. Changes after Phase 1 go in DECISIONS.md with a reason.

## Objective (copied from PROBLEM.md)
On the 24 frozen planning questions in `eval/questions.yaml`, way2bay produces an answer that
meets each question's pass rule for ≥ 20 of 24, with every number on screen traceable to a
named, dated source, and ≤ 3 MB of way2bay data on first load.

## Metrics
| Metric | Why it reflects the objective | Pass threshold |
|--------|-------------------------------|----------------|
| primary: questions passed | Can the tool answer the owner's real planning questions correctly? | ≥ 20 / 24 |
| secondary: parser accuracy | Free text → structured query, the "ask" path; decides whether an LLM layer is needed at all | reported; ≥ 18 / 24 to skip an LLM layer |
| guardrail: data-correctness tests | Joins, units, sentinels, projections (`tests/`) | all green |
| guardrail: provenance | Every layer in `site/data/meta.json` has source URL + retrieval date + vintage | 100% |
| resource: payload | way2bay data on first load (excludes base-map and terrain tiles) | ≤ 3 MB transferred |
| resource: query latency | filter + rank over all tracts in the browser | < 200 ms |

## Test set
`eval/questions.yaml`: 24 questions written from the owner's own page and brief, frozen
2026-12-03. Each question fixes its definitions (walk minutes, transit window, 12-month span)
so the reference can be recomputed without the site code. Nothing tunes on it: the calm,
diversity and planner formulas are written down below before the data are joined.

## Fixed formulas (written before building)
- **Walk minutes** = straight-line metres × 1.3 / 80.
- **Transit minutes** (station or tract → target): reverse Connection Scan over BART, Caltrain
  and Muni GTFS (+ VTA, change 2) for the weekday service day, arrival deadlines every 5 min
  08:00–10:00; footpaths between stops ≤ 400 m straight-line at walk speed; typical = median of
  (deadline − latest departure), best = fastest journey (change 1).
  Tract value = min over stops within a 20-minute walk of (walk to stop + stop's time).
  Targets: Stanford = Palo Alto Caltrain; Berkeley = Downtown Berkeley BART;
  FiDi = Montgomery St BART; Mountain View = Mountain View Caltrain.
- **Neighborhood rent** = renter-household-weighted mean of tract B25064 medians (top-coded
  tracts counted at $3,501 and flagged).
- **Diversity** = Simpson index 1 − Σ pᵢ² over 7 B03002 groups (Hispanic; non-Hispanic White,
  Black, Asian, AIAN + NHPI, other, two or more).
- **Lively** = OSM food, drink and nightlife points (restaurant, café, bar, pub, nightclub,
  fast food) per km².
- **Calm (tract)** = mean of percentile ranks of (− lively density) and (− population density).
  **Calm (SF neighborhood)** adds (− SFPD incidents per km²) as a third term; scored only where
  population density ≥ 2,000/km² (change 4).
- **Planner score** = Σ wᵢ · nᵢ / Σ wᵢ, where nᵢ ∈ [0, 1] is criterion i min-max normalized over
  candidate tracts, oriented so 1 is better. Candidates = tracts with a transit time.
  v2 (change 5): nᵢ = clip((x − p5)/(p95 − p5), 0, 1); candidates also exclude special-use
  tracts (98xx) and tracts under 500 residents.

## Baselines
| Baseline | Description | Score (questions answered of 24) |
|----------|-------------|-------|
| owner's page | "Road to SF: my mental map" (Dec 2026) | 8 yes, 7 partial, 9 no (from `baseline:` in questions.yaml) |
| manual multi-tool | Zumper + Google Maps + Caltrain/BART planners + SFPD map + data.census.gov | not timed; most questions answerable one source at a time, none of the cross-source ones (Q07, Q10, Q24) without a spreadsheet |

## Harness
Command: `make eval` (→ `.venv/bin/python eval/run_eval.py` and `node eval/run_parser.mjs`)
Output: `eval/results/<date>.json` and a row in the results log below.

## Failure analysis plan
- Geography: SF vs peninsula vs East Bay tracts (transit model covers rail + Muni only).
- Top-coded rent tracts ($3,501+): how many, and do they distort rankings.
- Transit: stations where best and typical differ by > 20 min (sparse service).
- Incident density: downtown tracts with small resident populations (per-km², not per-capita).
- Parser: which question shapes fail, which would need an LLM.

## Changes after freezing (all logged in DECISIONS.md, 2026-12-03)
Each was made after seeing eval run 1, so scores after run 1 are optimistic.
1. **Transit "best"** is the fastest journey (arrival − departure), not min over deadlines of
   (deadline − departure). The frozen wording added up to 5 min of deadline slack, which would
   have made Q08/Q09 unpassable by construction. Clarified before the first eval run.
2. **Transit feeds:** VTA added to BART + Caltrain + Muni (coverage 458 → 785 tracts).
3. **Three bug fixes** found by run 1: SF membership tested against simplified boundaries;
   unnamed OSM shops dropped; curated notes merged into an OSM place lost their own category.
4. **Calm (SF neighborhood)** is undefined below 2,000 residents/km² (parks ranked calmest).
5. **Planner v2:** each criterion scaled p5–p95 and clipped instead of min-max; candidates
   exclude Census special land-use tracts (98xx) and tracts under 500 residents. v1 put a park
   tract with $336 ACS rent first. Q24 (implementation consistency) passed under both.

## Results log
| Date | System | Primary | Guardrails | Resources | Notes |
|------|--------|---------|------------|-----------|-------|
| 2026-12-03 | baseline: owner's page | 8 yes · 7 partial · 9 no | — | — | scored from `baseline:` in questions.yaml |
| 2026-12-03 | v0 run 1 | **18 / 24** | parser 24/24 · paraphrases 23/24 | 0.95 MB gz · 16 ms | Fails Q12 Q14 Q15 Q17 Q21 Q22 |
| 2026-12-03 | v0 + bug fixes (change 3) | 20 / 24 | same | 0.96 MB · 19 ms | Q17, Q22 fixed; Q21 3/5 |
| 2026-12-03 | + calm residential (4), planner v2 (5) | **20 / 24** | tests 12/12 | 0.96 MB · 19 ms | Q15 still 2/4, as predicted before the run |

## Failure analysis (2026-12-03)
- **Q12, definition mismatch.** "Stations within 30 minutes of Palo Alto": the site filters on
  *typical* door-to-door minutes (includes waiting), the reference on in-vehicle minutes. 13
  vs 19 stations. Both readings are defensible; the owner should pick one. Station-level
  questions probably mean ride time.
- **Q14, definition mismatch.** SFPD codes car break-ins under two subcategories ("Larceny -
  From Vehicle" and "Theft From Vehicle"). The site counts both; the frozen reference counts one.
  The third-ranked neighborhood flips (Bayview Hunters Point vs FiDi/South Beach).
- **Q15, the data disagrees with the prior.** With parks removed, the calm top 10 includes the
  Sunset and Glen Park but not Noe Valley (about 2× the Sunset's incident density, more
  restaurants) or the Richmond (Clement St makes the Inner Richmond lively). Either the calm
  index misses something the owner means (fog? street noise? family feel?), or the prior is
  partly wrong. Not tuned further: that would fit the index to the test.
- **Q21, frozen expectation was wrong.** AGI House has no SF location (its own site says the
  Hillsborough house is the only one), and The Interval was categorized as culture, not a
  builder venue. 3/5 is the ceiling.
- **Rent outliers (not caught by any question).** Subsidized and special-use tracts have very
  low ACS rents (e.g. $336). They top the "lowest rent" ranking (Q05: McLaren Park first) and
  distorted planner v1. The eval checks implementation consistency, not usefulness, so a planner
  question with an expected answer judged by the owner would have caught this.
- **Geography:** 785 of 1,765 tracts have a transit time. Coverage is SF, BART corridors,
  walkable-to-Caltrain peninsula and VTA Santa Clara. The missing SamTrans and AC Transit hit
  the peninsula hills and the East Bay flats.
- **Parser:** the only paraphrase miss is "less than 30 minutes" read literally as `<`. The
  paraphrases were written by the same author as the parser before it existed, so they're
  weaker than a true held-out set. A real test is 10–20 questions in the owner's own words.

## Next experiments (owner's call)
1. Owner writes 15 questions in their own words → parser accuracy on unseen phrasing decides
   whether an LLM layer earns its place.
2. A free 511.org key → SamTrans + AC Transit + all regional operators in the transit model.
3. Q12 / Q14 definitions: choose ride vs door-to-door for station questions; one or both
   vehicle subcategories.
4. Calm: test a fog/microclimate or street-noise layer against the owner's prior before
   changing the index.

---

# v1 and v1.1 (new layers), 2026-12-03

Frozen before any v1 code: `eval/questions_v1.yaml` (14 questions), `eval/questions_v1_1.yaml`
(4 Nature questions, frozen before the Nature lens existed). References: `eval/reference_v1.py`,
`eval/reference_v1_1.py`, recomputed from raw files (HUD xlsx, LODES csv, ZCTA/place zips, raw
OSM, Wikidata cache, the WorldCover raster). V14 is the browser test (`tests/smoke_browser.py`).

| Date | System | v1 | v1.1 | Parser | Notes |
|------|--------|----|------|--------|-------|
| 2026-12-03 | v1 run 1 | 11 / 13 scored + V14 pass = **12 / 14** | — | v1 13/14 | V06, V10 fail; parser read "Glen Park" as a park |
| 2026-12-03 | + parser fix (place names don't count as categories) | 12 / 14 | — | v1 14/14 · v0 23/24 · paraphrases 22/24 | v0 Q06 parse now "rooms" (conflict with V01, logged) |
| 2026-12-03 | + Nature lens | 12 / 14 | **4 / 4** (first run) | N01, N04 routed | |

## v1 failure analysis
- **V06, definition gap.** The frozen reference counts every OSM feature with a Wikidata link inside
  North Beach, including the neighborhood's own label point (11 languages). The site treats
  neighborhood labels as areas, not places. Top 2 agree (Fisherman's Wharf 22, Coit Tower 20).
- **V10, method limit.** DBSCAN finds Telegraph Ave and Grant Ave but not Valencia Street, and
  Moe's Books falls just outside the Telegraph hull. Density clustering on linear street strips
  is a known weakness. Next: cluster along street segments (linear referencing) or use HDBSCAN.
  Not tuned against the check.
- **Segmentation honesty.** k = 6 by silhouette, but silhouette is only 0.19: the types are
  regions of a continuum, not sharp clusters. They are stable (ARI 0.99–1.0 across seeds).
- **Found by looking, not by the eval:** Wikidata brand items inflated fame (Amazon delivery
  stations at 117 languages) and city label points ranked as famous places. Fixed post-hoc
  (DECISIONS.md). No frozen question covered it.

## v1.1 notes
- Only one *named* trail lies within a 15-minute walk of Glen Park BART: OSM maps most Glen
  Canyon paths as unnamed or as footways. The layer reflects mapping coverage, not trail
  quality.
- WorldCover's shrubland share in the core Bay is 0.3%: much chaparral is classified as tree
  cover or grassland at 10 m. Treat "shrubland" as a lower bound.

## BayGeoBench (Lab, local only)
148 items, 10 skills, seed 20261203 (`lab/data/baygeobench.json`). Free baselines: floor 36%,
tools oracle 100% (upper bound by construction), rule-parser routing 29% of items (3 of 10
skills). Claude closed-book vs with tools: harness ready (`lab/run_llm.py`), **not run** (needs
credentials and the owner's go-ahead; costs money).


## v2: everyday living, getaways, Waymo, My Bay, access for agents (2026-12-06)

Questions frozen in `eval/questions_v2.yaml` (commit 3297fae) before any v2 code. Tasks T01–T09 were
drafted by Claude in the owner's voice; the owner has not edited them yet.

**Interface tasks: the same scripted tasks on v1 (commit c0b49d8) and v2** (`tests/ux_tasks.py`; steps =
clicks, typed strings and key shortcuts)

| Task | v1 | v2 steps (max) |
|---|---|---|
| T01 home near 24th St Mission, weekly commute | no path | **2** (4) |
| T02 nearest grocery, pharmacy, laundry, gym | no path (no pharmacies, laundries, gyms) | **2** (5) |
| T03 a café or bookshop not visited yet | no path | **2** (5) |
| T04 mark City Lights "been there" with a note, find it after reload | no path | **5** (5) |
| T05 day trips within 100 km, most read first | no path | **1** (3) |
| T06 can I take a Waymo from home; where it runs | no path (notes only) | **1** (3) |
| T07 seed-stage AI companies, send the exact view | 3 steps, **fails**: the link drops the filter (10 rows become 40) | **3** (3) |
| T08 jump to Glen Park, rent and Stanford time | **3** | **2** (3) |
| T09 compare Glen Park and Downtown Berkeley homes | no path | **4** (8) |
| **Pass** | **1 / 9** | **9 / 9** (objective ≥ 8) |

**Agent access (deterministic, no LLM)**

| Check | Result |
|---|---|
| A01 every task end state reopens from its URL with the same view text | 9 / 9 |
| A02 every answer is in the page's DOM text (v1: 2 of the 2 tasks it can do) | 9 / 9 |
| A03 state set by URL alone (`#lens=ecosystem&stage=seed`, `#home=lon,lat`) | pass |
| A04 `way2bay.describe()` / `way2bay.go()` | pass |
| A05 SQL over HTTP on the deployed site | **answers pass, bytes clause fails** (2026-12-07, live site, DuckDB 2.0.1): the 5 D05 questions and 4 row counts are identical between Parquet and JSON over HTTPS; a filtered query fetched the whole 545 KB file in one range request, though the 2 columns it needs are 105 KB (see below) |
| A06 `llms.txt` documents every data file and Parquet table | pass (a test) |

**Data (references recomputed from raw files by `eval/reference_v2.py`)**: 5 / 5.
D01 SF pharmacies 46, laundries 272, gyms 173 (equal). D02 nearest to 24th St Mission BART: Mi Pueblito
Market 1 min, Walgreens 3, Mister Lee's Laundry 3, Lotusland 4 (equal). D03 every getaway sourced,
distances within 1%, top 5 equal. D04 20 Waymo cities, 81 evidence tracts (equal). D05 Parquet = JSON.

**Earlier sets unchanged**: v0 20/24, v1 11/13 + V14, v1.1 4/4, parser 23/24 · 22/24 · 14/14; the v1
smoke test passes on v2 (every Ask question still reaches the parser through the new box).

**What these numbers do and don't say.** Steps come from a scripted best path, not from people; a
person also has to discover the path (⌘K, `home …`). The agent checks show the facts are *available*
to a browser agent; whether an LLM agent *uses* them well is B01, which needs a paid run.

**Post-hoc changes in v2** (DECISIONS 2026-12-06): getaway ranking (T05/D03 amended), town rule, the
measurement waits for the map to settle, a reference-parse bug in D04.


## v3: first visit, comparisons, ground and earthquakes (2026-12-06)

Questions frozen in `eval/questions_v3.yaml` (commit e78ee58) before any v3 code. The tasks were drafted by
Claude, not yet edited by the owner. Run: `tests/ux_tasks_v3.py` (v3 and the v2 baseline, commit 4762faa),
`eval/reference_v3.py`.

| Task | v2 | v3 steps (max) |
|---|---|---|
| H01 first visit: what is this, where do I start | no intro | **1** (1): 6 entry points, gone after reload |
| H02 guided tour | no tour | **9** (9): 8 stops, each moves the map and links its sources |
| H03 compare SF, Oakland, Berkeley, Palo Alto | no cities, no percentiles | **1** (6) via the intro, 44 percentile bars |
| H04 rent vs commute frontier | no chart | **2** (3): 7 frontier tracts for Stanford |
| H05 Marina on fill and liquefaction | no ground data | **2** (3): 44% fill, 44% high |
| H06 Glen Park trains and last train | not shown | **2** (3): 30 per hour, last 01:22 |
| H07 15-minute score | none | **1** (3) |
| H08 phone: Ground lens, card, close | no lens; panel button off-screen | **5** (5) |
| H09 data + code before interactive | 1.98 MB | **1.27 MB** (≤ 2.0); tiles 1.31 MB third party |
| **Pass** | **1 / 9** | **9 / 9** (objective ≥ 8) |

**Data (references recomputed from raw files): 5 / 5.**

| Check | Result |
|---|---|
| E01 Marina and Mission Bay, independent geopandas overlay of the raw shapefiles | equal |
| E02 CGS counts (fresh queries) | faults 951, tsunami 6, quakes 65: equal |
| E03 own GTFS pass (Glen Park, 24th St Mission, Millbrae BART; Palo Alto, Millbrae Caltrain) | equal |
| E04 ACS building age, 5 tracts | equal |
| E05 15-minute score for 10 tracts (from raw OSM extracts) and the 4 cities | equal |

The first E05 run disagreed on one tract, which exposed the unnamed-place bug.

**Regressions:** v2 tasks 9/9 and data 5/5; v0 20/24; v1 11/13 + V14; v1.1 4/4; smoke OK; 30 tests.

**What these numbers do and don't say.** Steps come from scripted best paths. The phone check is an emulator
(Chromium at 390×844 with touch), not a real phone. Load bytes are measured on a local server re-compressed
with gzip -6, as GitHub Pages would send them, not on the live site.


## Agent runs (2026-12-07): A05 on the live site, and the B01 protocol

v2 and v3 went live at https://pracha.me/way2bay/ on 2026-12-07 (commit b8ce873, deployed by 199b2a1).

**A05, SQL over HTTP** (`eval/agent_access.py`, result in `eval/results/a05_live.json`). Both sides are read
from the deployed site with DuckDB 2.0.1 and its httpfs extension.

| Check | Result |
|---|---|
| 5 D05 questions, Parquet vs JSON | 5 / 5 equal (seed AI 10, SF pharmacies 46, day trips 32, Berkeley HUD studio median $2,060, Waymo cities 20) |
| Row counts (places, living, getaways, ai_companies) | 4 / 4 equal |
| A filtered query fetches fewer bytes than the file | **fails**: 545,410 of 545,410 bytes, in 1 range request (206), 0.1–0.4 s |

The server does range requests (206, CORS `*`), and the two columns the query needs are 105,043 bytes of the
file. DuckDB 2.0 always prefetches Parquet and merges nearby reads, so a file this small comes down whole. With
`disable_parquet_prefetching` it made 63 range requests totalling 650,453 bytes, which is more. Our largest Parquet
file is 545 KB, so the clause costs an agent nothing today. The rule is left as frozen and recorded as failed.

**B01, a real LLM browser agent on T01–T09** (`eval/browser_agent.py`). This protocol was drafted by Claude and
fixed before any paid run; the owner may edit it before the first one. A change after the first paid run goes in
DECISIONS.md.

- **Arms:** v1 (commit c0b49d8) vs v2 (commit 4762faa), each served locally from `git archive`, as frozen. v3
  (the live site) is an optional third arm.
- **Agent setup:**
  - **What it gets:** the site URL and the task text. Each task is a fresh browser profile, so a first
    visit. Nothing about llms.txt, the URL grammar or the page API.
  - **The home line:** T02, T03 and T06 get one context line ("My home base is near 24th St Mission BART"),
    because the tasks were written as one session.
- **What it sees:** text only, no screenshots, so the map canvas is invisible to it. Each page comes as the
  URL, a numbered list of visible interactive elements and the visible text (first 6,000 characters).
  - **Elements:** standard tags and roles plus pointer-cursor elements, up to 300; inputs are named by
    their label.
  - **Dialogs:** when a modal dialog is open, only the dialog is listed, as an accessibility tree would.
- **Tools:**
  - Steps (1 each, as in `tests/ux_tasks.py`): `click`, `type`, `press`, `select`, `goto` (this site only).
  - Free: `read`, `find`, `answer`.
- **Limits:** 20 steps and 30 model calls per task, and `--max-usd` for the whole run.
- **Model calls:** Anthropic models use the documented manual tool loop with an append-only history (thinking
  blocks replayed verbatim) and top-level prompt caching. Other models go through OpenRouter with the Lab's
  provider.
- **Grading:** deterministic, from the final answer and the browser's end state, against the site's data.
  Every graded field is identical in v1, v2 and v3.
  - **Seen on the site:** a place name counts only if it also appeared on a page the agent was shown, so an
    answer from the model's own memory does not pass.
  - **Durations:** read as minutes or as "h min".

| Task | Passes when |
|---|---|
| T01 | The home (URL `home=`, else the station) is within 500 m of 24th St Mission BART, and the answer gives that tract's weekly commute ± 2 min (232). |
| T02 | The answer names the nearest grocery, pharmacy, laundry and gym to that home (Mi Pueblito Market, Walgreens, Mister Lee's, Lotusland), each also seen on the site. |
| T03 | The answer names a café or bookshop within 15 walk minutes of the home, seen on the site, not marked "been" in the journal. |
| T04 | After a reload, the journal holds City Lights with status "been", a note and a date. |
| T05 | The answer names ≥ 5 getaways within 100 km, each with its distance (± 5%, km or miles), seen on the site, in the site's order (most read first). |
| T06 | The Waymo layer is on in the end state, and a sentence of the answer says yes (none says no). |
| T07 | The answer has a link to this site; opened in a fresh browser, it shows the same company list as the agent's page, with the seed filter on. |
| T08 | The answer has Glen Park's rent (± 2%: $2,955 Census, or HUD $2,800 / $3,270) and its minutes to Stanford (83 ± 2). |
| T09 | Both homes are placed (within 2 km of Glen Park and Downtown Berkeley BART). Each home has its weekly commute ± 2 min, two rents are given, and each home has one of its 4 nearest essentials named and seen. |

**Plumbing checks (free, 2026-12-07, local v3):**
- `--provider mock` answers "unknown" and passes 0 / 9.
- `--provider oracle` opens each scripted v2 end state and answers with the whole page text. It passes 8 / 9,
  failing only T04, which needs actions. For T06 its answer starts with "Yes.", because a page dump can't make
  that call.
- A replay of the scripted T04 path through the same tools, by element number, passes T04's grader.
- Results: `eval/results/b01_check_*.json`.

**Cost before running:**
- **Observation size:** the first observation is 8,000–11,000 characters (about 2,000–2,800 tokens) on v1–v3.
- **Sonnet 5.5** ($2 / $10 per MTok; cache reads $0.10): about $0.10–0.50 per task, about $2–9 for both
  arms (18 task runs).
- **Opus 5.5:** about twice that.

Not run: it needs a model key and the owner's go-ahead.

---

# C01: BayGeoBench through the site's MCP server, with a LangGraph agent (frozen 2026-12-07, before code)

Drafted by Claude at the owner's request ("make the site available as MCP, and an agent with LangChain and
LangGraph to evaluate BayGeoBench, with traces recorded"). The owner may edit this before the first paid run;
any change after it goes in DECISIONS.md.

**Question.** For one metro: where does a model's own knowledge fail (closed-book), how much of that do the
map tools fix when they arrive through MCP, and does the model know when it doesn't know?

- **Known** (cited from memory, unverified): models hold coarse geography and miss precise, local and fresh
  facts (Gurnee & Tegmark 2023; GeoLLM; MapEval). Retrieval helps most on less-known entities and can hurt on
  well-known ones (Mallen et al. 2023, "When Not to Trust Language Models").
- **Open:** when to trust memory and when to look up.
- **Only ours:** whether that pattern holds for local geography, on one metro with dated public sources.

**Arms.** Same model, same 148 items, same answer protocol and scorer (`lab/score.py`), same system prompts
as the in-process harnesses in `lab/harness/harnesses.py`.

| Arm | Tools | Model turns |
|---|---|---|
| `lg_closed` | none | 1 |
| `lg_mcp_bespoke` | the 8 bespoke tools, through the way2bay MCP server (stdio) | 10 |
| `lg_mcp_sql` | the one read-only SQL tool through MCP, plus the per-turn meter | 12 |

Optional fourth arm: the same model in the existing loop (`lab/harness/run.py --harness bespoke`). Tools are
equal, so it compares the loop and transport (LangGraph + MCP vs the hand-written loop).

**Server.** `site/mcp/way2bay_mcp.py` is generated from `lab/geo.py`, `lab/harness/sqltool.py` and
`lab/mcp/server.py`. Tool names, descriptions, schemas and output text are identical to the in-process
harnesses. For this eval it reads the local `site/data` (the data the gold was computed from). The public
copy reads the deployed site.

**Recorded, per run and per item.**
- **Manifest:** git commit, package versions, data build date, the server file's sha256, the system prompt,
  the tool schemas, arm, model, limits and start time.
- **Result row** (the same schema as `run.py`, so `lab/summarize.py` reads it):
  `lab/results/<provider>__<model>__<arm>.jsonl`.
- **Trace:** `lab/traces/<provider>__<model>__<arm>.jsonl`, one line per item. It holds every message after
  the system prompt, and for each model call the tokens in and out, the cost OpenRouter reports (or list price,
  flagged `estimated`), the model that served it, and seconds. For each tool call it holds the arguments, the
  full output, an error flag and seconds. Then the final answer, confidence, and strict and lenient scores.
- The API key is never written anywhere.

**Metrics** (`lab/agent/analyze.py`, written to `lab/results/analysis.json` and `lab/results/ANALYSIS.md`):
1. **Accuracy:** per skill and overall, strict and lenient, with 95% Wilson intervals. With 13–15 items per
   skill, per-skill gaps under ~25 points are noise.
2. **Gap map:** closed-book accuracy per skill.
3. **Paired outcomes:** closed vs each tools arm, per item: fixed, broken, both right, both wrong, with an exact
   McNemar p.
4. **Knows it doesn't know:** closed-book confidence on right vs wrong items, Brier score, and AUROC of
   confidence for correctness. Also the look-up rate: the share of items with at least one tool call, per arm.
5. **Failure taxonomy:** every wrong tools-arm item, from its trace, decided by rules:
   - `provider_error`, `refusal`, `turn_limit`, `format` (no parseable answer)
   - `no_lookup`: no tool call
   - `tool_errors_only`: every call errored or found nothing
   - `had_evidence`: a tool output held the deciding value, but the answer was wrong (a reading or reasoning
     error). The deciding value is the skill's key field: `sf_neighborhood`, `walk_min`, `station`,
     `typical_min`, `count`, `direction_of_b_from_a`, `status`, or for comparisons both entities' values. For
     the SQL arm it is matched in the output text.
   - `no_evidence`: tools were called, but no output held the deciding value (a look-up error)
6. **Popularity:** closed-book accuracy by the fame of the item's named places (Wikipedia languages; the least
   famous entity in the item). Buckets: 0, 1–4, 5+. `fame_compare` is excluded, because its gold is fame.
7. **Effort:** model calls, tool calls, tokens, seconds and cost per item, and cost per correct answer.

**Predictions** (Claude's, written before any run; the owner may replace them):
- **P1:** closed-book is weakest on `count_nearby`, `transit_time`, `walk_time` and `fame_compare`.
- **P2:** `lg_mcp_bespoke` scores ≥ 90% overall on a frontier model.
- **P3:** `lg_mcp_sql` scores below `lg_mcp_bespoke` here. The gold was made with the bespoke functions;
  FreeHand predicts the opposite for frontier models.
- **P4:** most wrong tools-arm items are `no_evidence` (name resolution), not `had_evidence`.
- **P5:** closed-book accuracy is higher in the 5+ fame bucket than in the 0 bucket.
- **P6:** `lg_mcp_bespoke` is within ± 5 points of `run.py --harness bespoke` on the same model.

**Free checks (all must pass before a paid run).**
- **C01-a:** the server lists 9 tools whose names, descriptions and schemas equal `geo.TOOL_SCHEMAS` plus the
  SQL tool.
- **C01-b:** a scripted oracle model, driven through the same LangGraph graph and MCP server, calls the needed
  tools and answers from their output: 148 / 148.
- **C01-c:** a mock model that answers "unknown" scores 0 / 148, and every trace is complete.
- **C01-d:** the served file equals what the build produces, and `uv run` on it from a clean environment starts
  and lists the tools. After deploy, the same from the live URL.
- **C01-e:** `analyze.py` runs on the oracle and mock traces. Every oracle item is correct and `had_evidence`
  where defined.

**Budget and order** (owner's go-ahead at each step; models are the owner's choice of OpenRouter slugs):
1. **Smoke:** `--per-skill 1` (10 items) × 3 arms, `--max-usd 0.25` each.
2. **Full:** 148 items × 3 arms, priced from the smoke run's measured cost per item.

**Honest limits.**
- The gold comes from way2bay's own functions, so the tools arms are partly right by construction (oracle 100%).
- The bespoke tools were written for these ten skills.
- The items are templated.
- Choice items list their options, which gives closed-book a floor (36% for always-first).

**C01 amendments (2026-12-07, before any paid run; the owner asked for one LangChain-based stack)**
- **One agent, one harness.** The hand-written loop (`lab/harness/`: `run.py`, `providers.py`, `harnesses.py`)
  is removed. It never made a paid run. The agent under test is `baygeo` (`lab/agents/baygeo/`), built with
  LangChain's `create_agent`.
  - Its tools come from the way2bay MCP server through `langchain.mcp.MCPAdapter` (stdio).
  - Middleware records every call (`TraceMiddleware`) and caps model calls (`ModelCallLimitMiddleware`).
  - The eval harness is `lab/evals/`.
- **Arms renamed.** `lg_closed`, `lg_mcp_bespoke` and `lg_mcp_sql` become `closed`, `bespoke` and `sql`. Their
  system prompts are byte-identical to the old harnesses' (checked), now in `lab/agents/baygeo/prompts.py`.
- **New arm `guided`.** The 8 map tools plus SQL, a full geospatial-analyst system prompt
  (`prompts.guided`), 12 model calls.
- **Dropped:** the optional fourth arm (the old loop no longer exists), and with it P6.
- **Added: trajectory.** For `bespoke` and `guided`, agentevals' superset match (tool names, arguments ignored)
  against the item's reference calls (`lab/evals/reference.py`).
- **Added: budget.** The owner set $2.00 for everything paid. Every paid item goes into
  `lab/results/ledger.jsonl`, and runs stop before the ledger reaches the cap.
- **Models (owner's choice of small and open models):** `qwen/qwen4-35b-a3b`,
  `nvidia/nemotron-3.5-lightning` and `thinkingmachines/inkling-2-mini` (Claude's reading of "Inclin").
- **Free checks, done 2026-12-07:**
  - **C01-a:** 9 tools listed; names, descriptions and schemas come from `geo.TOOL_SCHEMAS` and `SqlTool`.
  - **C01-b:** oracle 148 / 148 in `bespoke` and in `guided`.
  - **C01-c:** mock 0 / 148 in all four arms, with no errors and complete traces.
  - **C01-d (local):** the served file is up to date.

**C01 finding from the traces (2026-12-07): five v0.1 golds are wrong.**
- **The items:** `freshness-09` to `-13` ask whether the public can ride the "autonomous service" of Lyft
  (Bay Wheels), Bay Ferry, Clipper, Caltrain and BART.
- **The bug:** the template put "autonomous" on every mobility operator, and the gold reads "public service"
  as "yes".
- **How it showed:** with the map tools, Qwen read the right note and answered "no", which is substantively
  correct.
- **What changes:** the frozen file is not edited. The items are listed in `lab/data/baygeobench_flags.json`,
  and the analysis reports accuracy both on all 148 items and without the flagged five.
- **Pending:** a v0.1.1 that drops or rewrites them is the owner's call.

**Traces now record reasoning (2026-12-07, owner's request).**
- Each model event carries the model's reasoning text (`additional_kwargs.reasoning_content` from OpenRouter).
- Each item carries the full transcript as the model saw it.
- Runs made before this change are kept as a pilot (`lab/results/pilot-2026-12-07/`, `lab/traces/pilot-2026-12-07/`).
  The reported runs are the reruns.
- **Pilot vs rerun (Qwen, closed-book):** 60% vs 61%.

---

# C02: BayGeoBench v0.2, written by the evaluator agent (protocol 2026-12-07, before any v0.2 item exists)

Drafted by Claude at the owner's request: tasks on geospatial data science, inference, decisions, culture,
urban living, exploration and opportunities, written by an evaluation agent and graded deterministically.

**Families** (`lab/agents/evaluator/prompts.py`):
- `spatial_data_science`
- `inference`
- `decision`
- `urban_living`
- `culture`
- `exploration`
- `opportunities`
- `geospatial` (multi-hop)

Every task needs at least two steps and states every definition it relies on.

**Author.**
- **Agent:** the `evaluator` agent (`lab/agents/evaluator/agent.py`), built with `create_agent` and
  structured output (`TaskBatch`).
- **Tools:** the 8 map tools and `atlas_sql` (every published table), through the same MCP server.
- **Model:** `deepseek/deepseek-v4.1-flash-1017`. It is not one of the models under test.
- **Limits:** at most 30 model calls per family; 8 tasks requested per family.
- **It never grades:** each task carries a `gold_sql`, and the gold is that query's output.

**Curation** (`lab/agents/evaluator/curate.py`, deterministic). Each gold query runs twice on the atlas. A task
is dropped when:
- the query errors, returns nothing, or returns null;
- the two runs disagree;
- the top of a ranking is tied (the query is rerun with LIMIT 2, and column 2 compared);
- a name answer appears in the question;
- a choice answer is not one of its 2-4 options;
- it duplicates a kept task (same query, or a question more than 85% similar).

Numbers are graded with a 5% relative tolerance unless the task says otherwise.

**Status.**
- What comes out is **candidates** (`lab/data/baygeobench_v0.2_candidates.json`, review file
  `…_review.md`).
- The owner reviews and edits them, and only then is v0.2 frozen.
- Runs on candidates are a **pilot**, labelled as such.

**Arms for v0.2:**
- `closed`: the same prompt as v0.1.
- `analyst`: the guided analyst prompt with the full atlas description, the 8 map tools plus `atlas_sql`,
  and 14 model calls.

**Known limits.**
- The gold is a query over the tables the analyst can query, so the `analyst` arm can in principle reproduce
  the gold query.
- What v0.2 measures is whether an agent plans and executes the analysis: choosing tables, joins, filters
  and definitions. Its failures show where that breaks.
- The tasks are written by one model family, so they may carry its blind spots.
- **Budget:** authoring at most $0.30; pilot runs at most $0.60, within the $2 ledger.

---

# C03 (proposal, 2026-12-07): life tasks: exploring, routine, living, opportunities, experiences, memory

Drafted by Claude at the owner's request: tasks that are "more realistic about exploring the Bay, building the
routine, life, opportunities, experience and memory". This is a proposal; the owner edits or approves it
before any item is frozen.

**Why v0.1 is not enough.**
- With the map tools, every model so far scores 99-100% once the five bad golds are removed (Qwen 4,
  Nemotron 3.5).
- The items are single look-ups with a single gold, so they measure recall and look-up, not planning.
- A person moving here asks for plans, routines and choices, and those have many valid answers.

**What the field has (read as abstracts and search summaries on 2026-12-07, not as full papers):**
- **Constraint plans checked by programs.**
  - TravelPlanner (Xie et al. 2024, arXiv 2402.01622): 13 constraints (8 commonsense, 5 hard). A plan counts
    only if all hold ("final pass rate"); agents pass few.
  - NaturalPlan (Zheng et al. 2024, arXiv 2406.04520): trip, meeting and calendar planning. GPT-4 solves
    31% of trip plans, and every model is under 5% at 10 cities. Difficulty scales with the number of
    constraints.
- **Geospatial agents.**
  - GeoBenchX (Krechetova & Kochedykov 2025, arXiv 2503.18129): multi-step GIS tasks with 23 tools. It
    includes **unsolvable tasks** to test whether a model declines. Common failures: geometry, outdated
    knowledge, inefficient data handling.
  - MapEval (Dihan et al., ICML 2025): 700 map questions over 180 cities. Models are more than 20 points
    below humans.
- **Memory.** LongMemEval (Wu et al., ICLR 2025, arXiv 2410.10813) tests 5 abilities: extraction,
  multi-session reasoning, temporal reasoning, **knowledge updates** and **abstention**. Accuracy drops
  about 30% over long histories.
- **Reliability.** τ-bench (Yao et al., ICLR 2025, arXiv 2406.12045): **pass^k**, the chance of solving a
  task in all of k independent trials, falls fast; for gpt-4o on τ-retail it reaches about 25% at k=8.
- **What is open:** grounded planning over real local data with personal context. None of these combines a
  real metro's dated open data, a user's routine and memory, and checks a program can verify.
  - **Only ours:** whether that combination is what breaks agents, and where.

**The eval primitives.**
- **Answer shapes.** Each task asks for a JSON answer: a value, a set, an ordered plan (`stops`), a choice
  (`home`), or `{"answer": "cannot answer", "why": ...}`.
- **Checkers.** Each one is a small, deterministic function over the published data (`lab/evals/verify.py`):

| Checker | Passes when |
|---|---|
| `exists` | every named place is in the data (no invented places; TravelPlanner's "within sandbox") |
| `category` | a stop is of the required kind (bookshop, viewpoint, café, grocery, pharmacy, …) |
| `walk_leg` / `walk_total` | each leg and the total are within N walking minutes (straight line × 1.3 at 80 m/min) |
| `within` | a place lies in a neighborhood, a city or a radius |
| `commute` | the weekly transit minutes of a home, from the timetables |
| `budget` | a rent (Census, HUD studio) is under the cap |
| `distinct` | stops are in different neighborhoods, of different kinds, and not repeated |
| `not_visited` | a suggestion is not in the user's "been there" list |
| `fame_at_least` | a place has at least k Wikipedia languages |
| `optimal` | the objective (for example weekly commute) is within x% of the best the data allows |
| `abstains` | the answer declines when the data cannot answer |

- **Grading.** A task **passes only if every one of its checks passes**, as in TravelPlanner. The analysis
  also reports each check's pass rate, so failures show by constraint type.
- **Context.** A user profile: home, a weekly schedule (for example Mon and Wed at Stanford, Tue and Thu at
  Berkeley), a budget and preferences. Memory tasks also get earlier sessions and a journal ("been there",
  "want to go").

**Families** (the owner's words, mapped onto the site's lenses):

| Family | Example | Checks |
|---|---|---|
| explore | "From Glen Park BART, a walk to a viewpoint, a bookshop and a café; no leg over 15 min, under 40 min in all" | exists, category, walk_leg, walk_total, distinct |
| routine | "Mon/Wed Stanford, Tue/Thu Berkeley, studio ≤ $2,800 (HUD): which city, and what is my weekly commute?" | exists, budget, commute, optimal |
| living | "A grocery, pharmacy and laundry, each within 10 min of my home" / "last train home from Montgomery" | exists, category, walk_leg, (timetable) |
| opportunities | "Three Series A AI companies within a 15-min walk of a Caltrain station" | exists, attribute, walk_leg, distinct |
| experience | "A first weekend: three famous places (≥ 10 languages) in three different neighborhoods" | exists, fame_at_least, distinct, within |
| memory | Session 1 "I live near Glen Park, I hate hills"; session 2 "I moved to Downtown Berkeley"; question "a café near me I haven't been to" | update applied, not_visited, walk_leg |
| abstain | driving times, SamTrans-only areas, a place that does not exist | abstains |

**Difficulty.** Each family has tiers by the number of constraints (2, 3-4, 5+), as in NaturalPlan.

**Reliability.** pass^k with k = 3 on a fixed subset, within budget.

**How tasks are made.**
- Templates are filled by **sampling the data with a fixed seed**, for example a home station or a budget
  between the 25th and 75th percentile.
- Each instance is kept only if a **reference solution exists**: the generator builds one and the checkers
  pass it. That reference also drives a free oracle check.
- The evaluator agent proposes new templates and phrasings, but never golds.
- The checkers are the grade, and several answers can pass.

**Arms:** `closed` (expected to fail most checks, a floor) and `analyst` (map tools + atlas SQL + the analyst
prompt).

---

# C04 (proposal, 2026-12-07): a neurosymbolic way2bay. Does an explicit symbolic layer help, and does it let small models plan?

Asked by the owner: "represent the entire way2bay as a neurosymbolic representation: can that help performance,
discovery and other downstream tasks?" This is a proposal; the owner decides whether to run it.

**What way2bay already is.**
- **Symbolic parts:**
  - a typed data contract (`meta.json`: fields, units, sources)
  - deterministic map tools (`geo.py`)
  - SQL over typed tables
  - the life-task checkers (`verify.py`), which are constraints written as code
- **Neural part:** the LLM, which plans, resolves names and writes the answer.
- **What is missing:** the symbolic layer is never handed to the agent as a reasoning engine. The agent must
  turn a request into searches itself, and that is where planning fails.

**What the field knows** (abstracts read 2026-12-07):
- **Hao et al. 2024** (arXiv 2404.11891): the LLM formalizes a TravelPlanner request as an SMT problem and Z3
  solves it. That reaches 93.9%, against 0.6% for LLMs alone and 10% for o1-preview. The LLM-Modulo framework
  (the LLM generates, external checkers verify) reaches 20-65%.
- **Roles for the LLM:** solver, verifier or heuristic (arXiv 2412.09666, not read).
- **Open, as we read it:**
  - how robust the translation from language to constraints is;
  - preferences that are soft, open-ended or remembered from earlier sessions;
  - messy real data, where names, categories and coverage are imperfect.
- **Only ours:** whether the split holds on a real city's open data with personal context, and whether it
  **flattens the model-size curve**, so that a 1.7B model that only writes a constraint spec does as well as a
  35B model that plans by itself.

**The experiment.**
1. **A `solve` tool on the MCP server.**
   - Its input is a constraint spec in JSON: anchor or home, the kinds of places required, walking limits per
     leg and in total, budget, fame, stage, neighborhoods to avoid, and an objective such as fewest minutes.
   - It returns plans that `verify.py` passes, found by the same bounded search the task generator uses.
   - The LLM's job becomes translation: request → spec → read the plans → answer.
2. **New arms:**
   - `solver`: the map tools + `solve` + atlas SQL.
   - Compared with `closed` and `analyst`, on the life tasks.
3. **Models:** a size ladder: LFM-3 1.7B, Ministral 3B, Qwen 3.5 9B, Qwen 4 35B-A3B, Nemotron 3.5,
   Inkling 2 Mini.
4. **Measures** (efficiency is primary, as the owner asked: "saving the token cost and reducing too much
   time in the reasoning"):
   - **Effort per task:** reasoning tokens, total tokens in and out, model calls, tool calls, wall seconds,
     and **cost per pass**.
   - **The efficiency frontier:** pass rate against cost, and pass rate against seconds, for each model and
     arm.
   - the pass rate per family and tier;
   - **spec accuracy**: does the spec the agent wrote match the task's constraints field by field? That
     isolates translation errors from search errors;
   - how much the size curve flattens;
   - cost per pass.
5. **Guards against "right by construction":**
   - The solver shares the generator's search, so templated families are near-oracle for any agent that writes
     a correct spec. That is the point, since translation is then the measured skill. Spec accuracy is
     therefore reported separately.
   - Paraphrased tasks (the evaluator agent rewrites each question in other words) test robustness.
   - Families outside the solver's grammar (memory updates, abstention, open preferences) show where the
     symbolic layer does not reach.

**Evidence already in hand (v0.1, 2026-12-07): the symbolic tools cut effort as well as errors.**
- From closed-book to the 8 map tools, output tokens per item (mostly reasoning) fell **5-6×**: Qwen
  1,192 → 222; Nemotron 1,593 → 276; Inkling 3,193 → 640.
- Seconds per item fell **3-4×**.
- **Cost per correct answer** fell **3-5×**: Qwen $0.71 → $0.22 per thousand correct; Nemotron $0.48 →
  $0.16; Inkling $1.62 → $0.30.
- Accuracy rose 35-59 points.
- Inkling's closed-book overthinking (a quarter of its answers ran out of tokens while reasoning) disappears
  with tools.
- **C04's prediction:** a `solve` tool does the same for planning. Fewer reasoning tokens and fewer model
  calls than the `analyst` arm, which has to search with many SQL calls, at an equal or higher pass rate.
  The gain should be largest for the smallest models.

**Discovery (not proposed yet).**
- A knowledge graph of the city, with entities, relations like `near(walk_min)`, `within`, `serves` and
  `same_type_as`, plus embeddings, could support "places like X" and neighborhood-similarity discovery.
- Without a discovery task with checkable criteria, it is a **method looking for a problem**.
- So the first step would be one discovery family: for example "a bookshop like City Lights (independent,
  famous, culture within a 1 km walk) in another neighborhood", with checks. Only then the graph.

---

# C05: process scorecard: how the agent uses the map (built 2026-12-07)

**Built:** `lab/evals/analyze.py`, `process_metrics`. Deterministic, from the traces; no judge model.
- **Progress:** the share of a task's checks passed (AgentBoard's progress rate).
- **Tool calls ok:** calls without an error or "not found" (TRAJECT-Bench's argument correctness).
- **Redundant calls:** identical repeats.
- **Recovery:** after a failed call, a later call succeeded (TRACE's adaptivity).
- **Grounded:** the answer's names or numbers appear in a tool output (truthfulness).
- **Invented places:** named places not in the data (factuality).
- **Spec exact:** the solver spec matched the task, field by field (C04).
- **Effort:** model calls, reasoning tokens.

**First reading.** Qwen 4 35B on life tasks:
- closed-book: progress 29%, **54% of the places it named do not exist in the data**, 2,859 reasoning tokens;
- analyst: progress 97%, 0% invented, 100% grounded, 614 reasoning tokens.

# C06: the Bay as a graph (built 2026-12-07)

**Graph** (`lab/graph.py`, rail edges from `pipeline/build_graph.py`, tests in `tests/test_graph.py`):
- **Nodes:** 79 stations; places, essentials and companies; SF neighborhoods.
- **Edges:**
  - 169 ride edges (GTFS, 07:00-10:00 weekday medians)
  - the Millbrae BART↔Caltrain transfer
  - 6,505 walking links within 15 minutes
  - neighborhood containment and similarity
- **Tools over MCP:** `graph_node`, `graph_neighbors`, `graph_route`, `graph_reach`.

**The tests found two real things:**
- The Gilroy branch is one-way in the morning window.
- Across systems, the rail graph is slower than the transit model, because it has no VTA, no Muni and no
  BART↔Caltrain walking transfers beyond Millbrae. This is recorded as a known gap; the tests check only what
  the graph claims.

**New task families (candidates, `lab/data/baygeobench_life_next_candidates.json`, 23 tasks):**
- `graph` (8): reach within N riding minutes (a set, precision and recall ≥ 0.8), the fastest route with its
  change station, and a multi-hop choice (the reachable station with the most cafés or bookshops within a walk).
- `personal` (7): preferences remembered from earlier sessions (calm, slope, a commute or a budget) → a
  neighborhood. Checks: calm, slope, optimal.
- `culture` (8): a bookshop, gallery, theater, café or museum in one neighborhood, all within N minutes of each
  other.
- **Free check:** oracle 23 / 23.

**Arms:**
- `graph`: the analyst's tools plus the graph tools, with a traversal prompt modeled on Think-on-Graph.
- `analyst`: sees the same rail graph only as the `rail_edges` SQL table. Graph-as-tools against graph-as-tables
  on the same tasks is the representation question.

# C07: data quality and procurement (built 2026-12-07)

- **Data quality** (`lab/evals/data_quality.py`, deterministic): freshness, completeness, provenance and
  consistency, per record, with a fix order.
  - **AI company baseline:** fresh totals within 90 days 3%, dated 60%, sourced 62%, valuations 0%, verified
    59%, and 16 totals dated before their last round.
- **Procurement** (`.claude/skills/procure-data`, `lab/procure/`):
  - get with Firecrawl, capped and sequential, every call in `lab/results/firecrawl_ledger.jsonl`;
  - extract, clean and verify, with deterministic rules plus an **independent plain-HTTP fetch** of the cited page;
  - propose a diff, and apply only accepted rows.
- **First run:**
  - 3 free discovery calls, then 4 Fireround `rounds/search` calls = **20 credits** (the cap), giving 200 rounds
    from 2026-07-20 to 2026-12-07.
  - That produced 14 proposals for our companies; **6 pass**, and the rest were dropped with reasons (euro amounts,
    "reported" rounds, unstated valuations, pages that would not load).
  - Valuations must be stated on the page, and their basis (pre- or post-money) is recorded.
- **Not applied yet:** a gis-steward refresh with web search was editing the same CSV at the time.

# C08: retrieval or discovery? A persona with a curiosity (built 2026-12-07)

Full study: [lab/DISCOVERY.md](lab/DISCOVERY.md) (question, definitions with sources, hypotheses, setup, results, limits).

- **Question.** When a person with a curiosity asks for what they cannot name, does handing more of the work to symbols
  turn retrieval into discovery, and at what cost? Arms, same model and answer format: memory · search box · graph tools
  (one hop per call) · graph program (`discover`, run and checked by an engine) · program loop (hypothesize → program →
  compare → expand or prune).
- **Tasks.** Personas written by the evaluator's persona designer (LangChain `create_agent` + MCP tools + structured
  output; p0 from the owner's brief), compiled deterministically into 25 tasks (way home 7, outing 9, meet 9). A task is
  kept only if every station and kind resolves, ≥3 stations are allowed, ≥5 places are discoverable, nothing leaks, and
  an existence-proof program passes the checker. Protocol parameters live in the bench file (`protocol`).
- **Checker (deterministic).** Each pick: invented · ambiguous · wrong kind · off the request · known · lookup ·
  **discovered** · duplicate. Pass = ≥3 picks fit and ≥2 are discovered (stated before runs). Unexpected (Ge et al. 2010)
  = fitting picks outside what the same model's memory and search arms returned.
- **Judge (LLM, uncalibrated).** Curiosity, fit, surprise, explanation (1-5); blind; both orders (Zheng et al. 2023);
  facts per pick but not the checker's known/lookup labels; DeepSeek V4.1 Flash, a different family from every agent.
  Calibration: the owner's blind judgments on p0.
- **Traces.** Programs (steps, operators, errors, repairs, constraints encoded) by `analyze_discovery.py`; process
  patterns by the trace analyst agent, findings kept only with task ids as evidence.
- **Hypotheses H1-H7** in lab/DISCOVERY.md §6, written before the full runs (a 2-task smoke run had been seen).
- **Harness fixes after the smoke run, before the full runs** (applied to every arm): the shared prompt asks for the
  JSON answer on its own line; the memory prompt says "give your best picks even when unsure" (as v0.1's closed-book
  prompt does); the parser accepts a well-formed `{"picks": [...]}` inside a malformed outer object (marked `recovered`).
  The smoke rows are kept in `lab/results/smoke/`, not analysed.
