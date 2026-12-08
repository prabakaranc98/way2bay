# Discovery, next: what it is, and how to build and test it

[← way2bay](../README.md) · [Lab](README.md) · [All results](RESULTS.md) · [Discovery study](DISCOVERY.md) <!-- nav -->



*A design note, 2026-12-08, written to be argued with. It frames what "discovery" should mean in way2bay, what the pilot
([DISCOVERY.md](DISCOVERY.md)) taught us, and how to grow the map, the systems, the evaluation and the traces. Sources
marked (unverified) were not read in this session.*

## 1. What discovery is

**Retrieval exploits a question; discovery explores on a person's behalf.** Retrieval returns what best matches what was
asked: its success is relevance to the query. Discovery returns what the person would value but could not ask for: its
success is measured against the person, not the query. Four lenses make that precise.

- **Exploration and exploitation** (the bandit view; Sutton & Barto, unverified). Retrieval spends all its effort where the
  query points. Discovery spends some on parts of the space whose value to this person is uncertain. In an agent's trace
  this is visible: a call either opens a new region (a new station, kind or hypothesis) or refines inside one it already
  has. The ratio, and the new places each call surfaces, are measurable.
- **Information foraging** (Pirolli & Card 1999, unverified). People and agents follow *scent*: cues that a patch holds
  something good. A search box follows scent only where the words match; "buried creek" has almost no scent in place names.
  A program enumerates a whole patch (the route home) and lets the person's limits do the pruning.
- **Curiosity and surprise.** Curiosity is a gap between what one knows and wants to know (Loewenstein 1994, read). A
  discovery closes part of the gap, and the best ones close several parts at once. Surprise can be measured as how much a
  find changes what the person believes (Bayesian surprise, Itti & Baldi 2009, unverified; Silberschatz & Tuzhilin's
  belief-shift interestingness, read).
- **Serendipity and open-endedness.** Serendipitous = unexpected *and* useful, where unexpected means outside what a
  primitive retriever returns (Ge et al. 2010, read). Open-ended = novel and learnable *to an observer* (Hughes et al. 2024,
  read): the person is the observer.

**So a discovery is a pick that is** real and reachable (actionable), new to this person (not what they know, not what a
retriever returns for their words), relevant to their curiosity, and learnable (they can follow the path to it). **A
discovering system** also explores well: it covers the space the request allows, spreads across it, and gets new places
per call instead of repeating itself.

**Personalization is not decoration; it is the reference point.** The same café is retrieval for the person who lives
above it and discovery for the person who rides past it every Tuesday. That is why every task carries a persona with a
home, a weekly rhythm, tastes, limits, what they already know, and a curiosity.

## 2. What the pilot showed

- **Structure discovers; a weak retriever does not.** Graph programs found 3.4-3.9 new places per request against
  2.1-2.2 for the keyword search box (Qwen, Nemotron; paired tests). The search box looked at 21-36% of the stations a
  request allowed; programs at 95-98%.
- **But the judges see something the checker does not.** LLM judges rated the search box's and the loop's picks closer to
  the curiosity; words carry curiosity, kinds of place do not. Giving programs a word filter (`match`) raised the judges'
  scores (suggestive, not significant).
- **The retrieval ladder is the real test** (running now): BM25, dense, hybrid and knowledge-graph RAG against the same
  25 requests. If good retrieval matches programs, the claim becomes "retrieval with a graph discovers too".

## 3. The Bay as a full knowledge graph

Today the graph is BART and Caltrain stations, places within a straight-line walk, and SF neighborhoods. A full graph:

| | Today | Next |
|---|---|---|
| **Nodes** | 79 stations, 13.5k places, essentials, AI companies, 41 SF neighborhoods | + every transit stop (Muni Metro and bus, VTA, ferries), street intersections (the walk network), creek and trail segments, parks as areas, census tracts, cities, getaways |
| **Movement edges** | ride (rail, 07-10 median), walk (straight line × 1.3) | ride for every GTFS feed with headways and time of day; walk along the street network; along a creek or a trail |
| **Meaning edges** | in (neighborhood), similar (neighborhood type) | adjacent (neighborhoods sharing a border), named-after / part-of / inception date (Wikidata), similar (embedding neighbours), along (places on the same creek or trail) |
| **Text on nodes** | names, kinds, Wikidata descriptions | + OSM tags, Wikipedia summaries (capped fetch), the map's own curated notes |

**Feasibility.** The transit model already parses Muni and VTA GTFS, so more ride edges are cheap. The street network is
large for the whole Bay (about a million edges): start with San Francisco and the walk catchments of stations. Creeks and
trails are already layers (`creeks.geojson`, `trails.geojson`); "along" edges are a spatial join. Wikidata relations are a
capped, free query.

**Storage and serving.** Node and edge tables as Parquet in the data contract (versioned and documented in `llms.txt`), the
engine loading them in-process (as now), and optionally DuckDB's property-graph SQL for path queries. The website serves
the tables; the MCP server serves the engines; the graph page draws the layers.

## 4. The systems ladder

| Rung | What it adds | Status |
|---|---|---|
| memory | nothing | done |
| keyword search box | words near a place, ranked by fame | done |
| BM25 · dense · hybrid | real retrieval over every place's text | running |
| + reranker | a cross-encoder re-scores the top results | next |
| knowledge-graph RAG (local) | link words to nodes, expand along movement edges, rank by meaning and distance | running |
| knowledge-graph RAG (global) | GraphRAG-style summaries per neighborhood and corridor, retrieved for broad questions | next |
| graph tools | the agent walks the graph one hop per call | done |
| graph program | the agent states the whole request; the engine enumerates and checks | done |
| program + words (`match`) + request check | programs that carry the curiosity and are checked against the request | round 2 done (Qwen) |
| retrieve-then-program | KG-RAG finds seed places for the curiosity; a program states the limits around them | next |
| program loop with critics | hypotheses as programs, a hard critic for the request, a soft critic for the curiosity (LLM-Modulo) | next |

## 5. How to evaluate

- **Tasks.** Grow from 9 personas and 25 requests to about 30 and 100, keeping p0 (the owner) as the calibration persona;
  add open exploration requests ("something I don't know about my own neighborhood"); add the GIS-analytics benchmark
  (aggregation, correlation, ranking under constraints, spatial joins) that the evaluator agent already has families for.
- **Measures, verifiable.** Valid, discovered, unexpected against the union of all retrieval rungs (Ge's primitive model, now
  strong), coverage and spread, new places per call, explore/exploit ratio from the traces, cost, tokens and time.
- **Measures, judged.** Curiosity, fit, surprise, reasons, after the evaluator tuning in [EVALUATORS.md](EVALUATORS.md):
  calibrated against the owner, pairwise in both orders, blind with leaks closed.
- **Surprise as belief change.** Give each persona an explicit prior ("I think the Peninsula has no creeks left above
  ground", with a confidence); a discovery is scored by how much it should move that belief, judged and checked.
- **Statistics.** Paired tests on the same requests, repeats for the key comparisons (pass^k), a correction for the
  number of tests, and intervals on everything.

## 6. Traces as data

Every call is already recorded with its arguments and output. What we do with them now: provenance (where each pick came
from), the program gallery, progress curves, the call breakdown, the trace analyst agent. Next: label each call as
explore or exploit automatically; a failure taxonomy per setup; traces feeding the steward's data-gap list; and, carefully,
prompt optimisation against held-out requests only (never against the judges' scores, which would be Goodhart).

## 7. Online

The replay page (done) shows any two setups on the map with the judges' critiques; share cards are generated from it. Next:
the graph page grows into a knowledge-graph explorer (layers, edges, text); a ladder page shows every rung on every
request; traces and tables are downloadable (gzipped JSONL, Parquet).

## 8. Budget ($10 total, owner, 2026-12-08)

Spent about $4.40 by 2026-12-08. Planned: the retrieval ladder on three models (about $0.75), Inkling's ladder after the key
limit is raised (about $0.25), growing the tasks (about $1.50 for runs and personas), judging after tuning (about $0.40),
the analytics benchmark (about $0.60), and a reserve.

## 9. Open questions for the owner

1. Which graph extension first: the walk network (better "within a walk"), Muni/VTA (the owner will live in SF), or creeks
   and trails (the curiosities keep asking about them)?
2. Should the next round optimise for the checker's discoveries or for the (calibrated) judges' surprise, when they disagree?
3. Is open exploration ("show me something") a task family to add, or should every request stay anchored to a routine?
