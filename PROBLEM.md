# way2bay — Problem definition

[← way2bay](README.md) · [Lab](lab/README.md) · [All results](lab/RESULTS.md) · [Discovery study](lab/DISCOVERY.md) <!-- nav -->













Phase: 4 Productize: v0 20/24 (2026-12-03); v2 9/9 vs v1 1/9; v3 9/9 vs v2 1/9 (2026-12-06). Live: v1 at pracha.me/way2bay. Open: owner sign-off on Phase 1 objects and on the v2/v3 task wording; v2+v3 deploy
Archetype: A decision support on open data (with C: small static software)
Sector: housing, transportation, public good (relocation decisions on open city data)
Last updated: 2026-12-03

## 1. User
**Primary:** an ML engineer/researcher moving to San Francisco in January 2027 who will travel
weekly to Stanford and to Berkeley. The moments of use:
- *December evenings, before the move:* choosing which 3–5 areas to tour in the first week of
  January, trading off rent, commute to both campuses, hills, calm vs. busy, and safety.
- *First months in the city:* a Saturday morning picking a bookshop + café + hike or a builder
  event, or checking how far an area really is from a station.

**Secondary:** engineers and researchers relocating to the Bay Area with the same questions.
Not "everyone": tourists and long-time residents are out of scope.

## 2. Problem
The decision needs rent, commute time, terrain, street-level safety and cultural texture at
once, but each lives in a different tool, on a different geography, at a different date:
Zumper (city or neighborhood asking rents), Caltrain and BART planners (station to station),
SFPD maps (incident points), Census (tracts), Google Maps (places). The cross-cutting questions
("which areas within a short walk of Caltrain have rent under X and under 60 minutes to both
campuses?") can't be asked in any one of them.
- Evidence: the owner's own "Road to SF: my mental map" page (Dec 2026) — read. It assembles
  rent bands, trip times, calm/busy notes and ~35 hand-placed points by hand. It answers
  single-source questions and goes stale (rents "as of November 28"); it cannot filter, rank or
  combine. First-hand pain (FRAMEWORK §3 Phase 0 allows this source).
- Cost: a wrong neighborhood choice locks in 12 months of rent and ~100 weekly commutes.
  A 20-minute difference per one-way campus trip is ~65 hours a year.

## 3. Task
`f(query) → ranked areas and places, each with a per-criterion breakdown and a source+date`

- `query` = free text *or* structured `{filters, weights, anchor}`; filters over tract,
  neighborhood, station and place attributes (rent, minutes to a target, walk to rail, incident
  density, slope, amenity density, category, distance).
- output = map highlight + ordered list; every number shows its source and vintage.

Primary task type: **ranking/retrieval** over precomputed geodata (tooling; no learned model in v0).

Worked example:
`"calm area, rent under $2,800, under 60 min to Stanford and Berkeley"` →
`{filters: {acs_rent_median ≤ 2800, min_to_stanford ≤ 60, min_to_berkeley ≤ 60},
  weights: {calm: 1}}` → tracts ranked by calm score, each row e.g.
`Tract 06075061500 · Mission Bay · rent $2,6xx (ACS 2020–24) · Stanford 5x min · Berkeley 4x min
(BART+Caltrain+Muni GTFS, weekday 7–10 am) · incidents/km² …`

## 4. Data
Sources (full details in DATA_CARD.md):
Census ACS 5-year 2020–2024 detailed tables (tract) · TIGER/Line cartographic boundaries 2024 ·
DataSF Analysis Neighborhoods, SFPD Incident Reports, Street Tree List · BART, Caltrain and
SFMTA Muni GTFS · OpenStreetMap via Overpass (ODbL) · AWS Terrain Tiles (USGS 3DEP-derived) ·
NYC Borough Boundaries · curated notes from the owner's page.
Sample in hand? **yes** (all raw files cached 2026-12-03, see `data/raw/MANIFEST.json`).
Known gaps:
- ACS gross rent covers *all* renters, including long rent-controlled tenancies, so it runs well
  below today's asking rents. Asking rent (Zumper) is a dated hand-read snapshot only.
- Transit model covers BART, Caltrain and Muni; no SamTrans, VTA or AC Transit buses, so
  peninsula and East Bay tracts far from rail look worse than they are.
- SFPD data covers San Francisco only; other cities have no comparable layer.
- No driving times (no routing server on a static site).

## 5. Environment
Runs on: a static site on GitHub Pages; the browser does all filtering and ranking. No server,
no API keys in the client. Data is precomputed by a local Python pipeline (`make data`).
Compute / cost budget: $0/month. Pipeline < 15 min on a laptop.
Latency / freshness: first load ≤ 3 MB of way2bay data; query → result < 200 ms. Data refreshed
by re-running the pipeline (monthly is enough; ACS yearly).
Integrates with: OpenFreeMap vector tiles, AWS terrain tiles, unpkg CDN (MapLibre GL JS).
Operated by: the owner.

## 6. Objective
On the 24 frozen planning questions in `eval/questions.yaml`, way2bay produces an answer that
meets each question's pass rule for **≥ 20 of 24** (the owner's existing page is the baseline),
with every number on screen traceable to a named, dated source, and ≤ 3 MB of way2bay data on
first load.

## 7. Evaluation (full details in EVAL.md)
Metric(s): questions passed (of 24); parser accuracy (free text → structured query);
data-correctness tests; payload size.
Test set (fixed before building): `eval/questions.yaml`, frozen 2026-12-03.
Baseline: (1) the owner's "Road to SF" page; (2) the manual multi-tool route (Zumper + Google
Maps + Caltrain/BART planners + SFPD map), scored on what each can answer.
Pass threshold: ≥ 20/24 and every reference check in `eval/run_eval.py` green.

## 8. Deliverable
Form: **web app** (static, GitHub Pages) + reproducible data pipeline + machine-readable data
files with a schema (`site/llms.txt`) so any agent can query them.
"Done" means: the site loads from a fresh clone with one command (`make serve`); the pipeline
rebuilds all data with one command (`make data`); the eval runs with one command
(`make eval`) and meets the objective.

## Prior solutions
- Google Maps / Apple Maps: places and trips, no rent, no safety, no area ranking.
- Zumper, Zillow, Apartments.com: asking rents and listings, commute filter to one point only.
- Niche.com, AreaVibes: neighborhood grades, opaque scoring, not built for a two-campus commute.
- Walk Score / Transit Score: single scores, no Stanford/Berkeley targets, no data access.
- SF Planning, DataSF dashboards: one dataset at a time.
Why build anyway: none combine an explicit two-campus transit model with rent, terrain and
incident data under transparent, adjustable weights, with every number sourced. It is also
open and free to run.

## Risks
- Misuse / harm if wrong: incident density can stigmatize neighborhoods. Mitigation: show
  per-km² counts with category, say what they do and don't mean, never a "no-go" label.
- License: OSM is ODbL (attribution, share-alike on derived databases); Muni GTFS has an
  SFMTA license agreement (attribution). Zumper figures are hand-read and attributed, not scraped.
- Staleness: every layer carries its vintage; the UI shows dates.
- Maintenance: one person; pipeline must stay one command.

## Phase 1 gate
- [x] All eight objects drafted against their "defined when…" test (FRAMEWORK.md §1)
- [x] Real data sample pulled (2026-12-03)
- [x] Test set fixed (`eval/questions.yaml`), baselines named
- [x] Prior-solution check done
- [ ] Owner sign-off on objects 1, 2 and 6 (the owner owns problem choice)
