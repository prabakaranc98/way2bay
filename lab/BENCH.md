# way2bay-Bench: a spatial-agent benchmark for one real place (specification, draft 2026-12-08)

[← way2bay](../README.md) · [Lab](README.md) · [All results](RESULTS.md) · [Discovery study](DISCOVERY.md) <!-- nav -->

*Not a replication of anything. Inspired by the shape of TourismQA (a fixed set of places, many checkable questions) and by
Spatial-RAG's point that spatial questions need both spatial constraints and semantic relevance (Yu et al. 2025,
arXiv:2502.18470; abstract read), and built from what way2bay already has: one metro's open data, personas with a
curiosity, checks done by code, and a ladder of agent systems. Small on purpose: a few hundred items, each one checkable.*

## What it measures

Six families, each a different job a person moving to the Bay gives an agent. Every item has a persona (or none, for plain
questions), a request in plain words, the limits it is graded by, and a checker that decides from the data.

| Family | The job | Ground truth | Size | Status (2026-12-08) |
|---|---|---|---|---|
| **QA** | look up a fact: which neighborhood, how far, how many, which is hillier | one answer, computed from the data | 148 + 148 in a person's words | v0.1.1 frozen; qa2 candidates (same golds) |
| **Analytics** | GIS analytics across layers: aggregate, compare groups, correlate, rank under limits, count within a distance, what changed | a SQL query's output, run twice by the curator | 35 | candidates (GPT-6 Luna author, realistic askers) |
| **Decision** | choose under several objectives that trade off: where to live, where to meet | the **Pareto frontier**, computed by the engine | 22 + 22 realistic | candidates |
| **Experience / life** | plan a walk, a day, a routine; remember; abstain; the Bay as a graph | per-stop constraints, checked by code | 51 + 23 graph | candidates (passes the quality gate) |
| **Fellowship** | two people with different homes, tastes and walks: one fair place, or every fair option | Pareto frontier over the longer ride, total ride and each person's liked places | 32 (+ 8 one-friend meets) | candidates (passes the quality gate) |
| **Discovery** | find what a person with a curiosity would value but could not name | real, within limits, new to them; judged for curiosity and surprise | 25 + 25 realistic | candidates |

**Sizes today:** 23,360 places in 58 categories; 531 tasks over six families (520 published on Hugging Face as
`prabakaranchandran/way2bay-bench`: all but the owner's own persona and flagged items).
The realistic versions keep the checkable core and put the person's profile and priorities in the agent's context.
Coverage and gaps by task dimension: [TASK_AUDIT.md](results/TASK_AUDIT.md); results by family and skill:
[CAPABILITIES.md](results/CAPABILITIES.md).

## Analytics (GIS reasoning)

Questions an analyst answers with the layers, not a single look-up. Each has one gold, computed by a read-only SQL query over
the published tables (the evaluator agent proposes the question and the query; the curator runs it twice, rejects ties,
leaks, empty results and duplicates; lab/agents/evaluator/curate.py).

| Kind | Example |
|---|---|
| aggregation and density | which SF neighborhood has the most bookshops per km²? |
| comparison of groups | is median rent higher in neighborhoods within 20 minutes of Stanford than in the rest? |
| correlation | across SF neighborhoods, does tree cover rise or fall with incidents per km²? (sign) |
| ranking under constraints | the cheapest city with a weekly Stanford and Berkeley commute under 4 hours |
| spatial join and buffer | how many libraries are within a 10-minute walk of a Caltrain station? |
| change and freshness | which AI companies raised a round in 2026, and near which station are they? |

## Multi-objective decisions: the Pareto frontier

A person's decision rarely has one best answer: shorter rides cost rent, more culture costs calm. The benchmark states the
objectives a persona cares about (from their own structure: weekly trips, tastes, walk limit), computes every candidate's
score on each from the data, and keeps the **non-dominated** candidates, those no other candidate beats on every objective.

- **Pass** = the agent's choice satisfies the hard limits and is on the frontier (no candidate is better on every objective).
- **Frontier recall and precision** when the request asks for all the reasonable options.
- **Trade-off honesty** (judged): does the agent say what it gave up, and is that true of the data?
- A choice off the frontier is wrong in a way anyone can check: the checker names a candidate that beats it everywhere.

## Systems compared (the ladder)

memory · keyword search · BM25 · dense · hybrid · knowledge-graph RAG · Spatial-RAG-style (spatial filter, then Pareto
ranking of distance and relevance) · agentic RAG patterns (decompose the request, retrieve per facet, check each candidate
against the limits, revise) · graph tools · graph programs (with `match` and a request check) · program loop with critics.
Same base prompt and answer format per family; only tools and one prompt paragraph change.

## Metrics (each defined once, used everywhere)

| Metric | Definition | Families |
|---|---|---|
| **Pass** | the item's checker returns true: QA, the answer equals the gold (numbers within the stated tolerance); Analytics, the gold from SQL; Experience, every check passes (TravelPlanner's final pass); Decision and Fellowship, feasible and on the Pareto frontier; Discovery, 3+ picks fit and 2+ are discovered | all |
| **Pass rate** | passes / items, with a Wilson 95% interval | all |
| **Fit** | a pick is real (resolves to a place in the data), of a kind the person likes, and within their walk of a station the request allows | Discovery, Fellowship |
| **Discovered** | a pick that fits, is not known (their kinds within 10 minutes of home) and is not a lookup (the keyword search box's top 10 for the request); reported per request (0-5) | Discovery |
| **Unexpected** | a fitting pick outside what memory and the keyword search box picked for the same request and model (Ge et al. 2010's primitive model); the stronger version against every retrieval rung's output is planned | Discovery |
| **Coverage** | share of the stations a request allows whose surroundings the agent examined (searched near, hopped to, or enumerated) | Discovery |
| **Empty-call rate** | share of tool calls that returned nothing (or an error) | all with tools |
| **New places per call** | discoverable places first shown in a call, averaged; the progress curve is its running total | Discovery |
| **Pareto validity** | the choice is feasible and no feasible option is at least as good on every objective and better on one | Decision, Fellowship |
| **Frontier precision / recall** | options on the frontier / options listed; frontier options listed / frontier size; pass at ≥ 0.8 and ≥ 0.6 | Decision |
| **Judge scores** | curiosity, fit, surprise, reasons on 1-5, mean of both orders, per judge; with order agreement and the correlation with *discovered* | Discovery (and trade-off honesty for Decision) |
| **Cost, tokens, time** | per item and per pass: OpenRouter's reported cost, output and reasoning tokens, wall-clock seconds | all |
| **Paired tests** | same items, two systems: McNemar exact on pass, sign test on per-item counts; Bonferroni over the tests reported | all |
| **Reliability** | pass^k over k repeated runs (τ-bench) | key comparisons |

## Standards

- **Items:** JSON, one schema per family (`id, family, persona, text, limits, gold or verify, reference`), versioned;
  candidates until reviewed, then frozen (never edited; fixes go to a new version, as v0.1 → v0.1.1).
- **Splits:** `dev` (shown in the README, used to build prompts) and `test` (held out, never used to tune anything).
- **Checkers:** code, documented per family; every gold or frontier is recomputed from the published data.
- **Judges:** only for what code cannot decide (curiosity, surprise, trade-off honesty); calibrated per
  [EVALUATORS.md](EVALUATORS.md).
- **Reporting:** per family and system: pass with Wilson intervals, cost, tokens and time per item, paired tests between
  systems, repeats for the key comparisons, and every trace published.
- **Datasheet:** sources, dates, licences and known gaps from [DATA_CARD.md](../DATA_CARD.md).

## Backlog (what to explore next, roughly in order)

Items 1-5, 7 and 11 are registered as experiments X1-X7 in [plan.json](experiments/plan.json) and run by the experiment
system; their status is in [EXPERIMENTS.md](results/EXPERIMENTS.md).

**Status, 2026-12-08:**
- **Done:** 1 (Qwen; Inkling gated out: it runs out of calls with every retrieval tool), 4 and 5 (agentic RAG and
  Spatial-RAG-style, on Qwen and Nemotron), 7 (Nemotron) and 11 (Nemotron; the program's first run used an older tool, so pass^k folds only its two same-setup runs: program 14/25 vs dense 10/25 in both, p = 0.29, not significant).
- **Partly done:** 2 (Nemotron complete; Qwen held until the decision tasks are rewritten).
- **Not started:** 3 (Analytics), held behind the task-quality gate.

**Ahead of all of them, new item 0, the tasks themselves:**
- [TASK_AUDIT.md](results/TASK_AUDIT.md) finds every family template-like.
- The three-part rewrite (request · profile and priorities · house rules) is piloted on the decision family.
- See [PRACTICES.md](PRACTICES.md) for the practices behind it.

| # | Exploration | Why | Cost |
|---|---|---|---|
| 1 | Finish the retrieval ladder on all three models (Qwen dense and KG-RAG; Inkling BM25, dense, KG-RAG) | the claim "structure, not retrieval" must hold on every model | ~$0.35 |
| 2 | Run the Decision and Fellowship families across the ladder (memory, search, hybrid, KG-RAG, graph tools, SQL analyst, programs with `pareto`) | first multi-objective results; does any retriever find the frontier? | ~$0.60 |
| 3 | Write and run the Analytics family (~40 SQL-gold items) | GIS analytics is the missing family | ~$0.10 to write, ~$0.40 to run |
| 4 | Agentic RAG patterns on the hybrid and KG tools: decompose the request into facets and stations, retrieve per facet, check each candidate against the limits with a constraint tool, revise (corrective RAG) | is it the pattern, not the retriever, that is missing? | ~$0.30 |
| 5 | Spatial-RAG-style retriever: spatial filter from the request, then Pareto ranking of distance and relevance (instead of fused ranks) | the published design for spatial QA, as a rung | ~$0.15 |
| 6 | Retrieve-then-program: KG-RAG seeds the curiosity's places; a program states the limits around them | combine the judges' "curiosity" with the checker's "discovered" | ~$0.20 |
| 7 | Index v2 for the retrieval rungs (creeks, trails, streets, locations) in the agents' runs, not only the audit | fair to retrieval on curiosity | ~$0.30 |
| 8 | The full Bay graph: Muni and VTA ride edges, the street walk network for SF, creeks and trails as "along" edges | discovery beyond rail stations; the owner will live in SF | free compute |
| 9 | Evaluator tuning ([EVALUATORS.md](EVALUATORS.md)): owner calibration on p0, leaks closed, pairwise judging, anchored rubric | the judged metrics are not trustworthy yet | ~$0.20 |
| 10 | Grow tasks: 30 personas, 100 requests, open exploration ("something I don't know about my own neighborhood"), persona priors for surprise as belief change | sizes for real intervals | ~$1.50 |
| 11 | Repeats (pass^k) for program vs the best retrieval rung | reliability of the headline comparison | ~$0.40 |
| 12 | Online: a ladder page with every rung on every request, the knowledge-graph explorer, downloadable traces | share the benchmark | free |
