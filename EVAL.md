# Evaluation spec — way2bay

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
