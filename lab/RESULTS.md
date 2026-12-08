# Results: how well do agents retrieve, plan, decide and remember in a real city? (pilot, 2026-12-07)

[← way2bay](../README.md) · [Lab](README.md) · [All results](RESULTS.md) · [Discovery study](DISCOVERY.md) <!-- nav -->













All numbers are measured. They come from `lab/results/` (one scored row per item) and `lab/traces/` (every call, with the model's
reasoning). Task sets beyond v0.1 are **candidates** for the owner's review, so treat this as a pilot. Protocols are in
[EVAL.md](../EVAL.md) (C01-C07), the method and references in [METHOD.md](METHOD.md), and the full tables in
[ANALYSIS.md](results/ANALYSIS.md) and [ANALYSIS_LIFE.md](results/ANALYSIS_LIFE.md).

## In one paragraph

From memory, small open models answer 38-61% of simple Bay Area look-ups and **none** of the 27 planning tasks, and they
invent up to all the places they name. Given way2bay's map through MCP, look-ups reach 95-97% (99% once five wrong golds
are removed) at 5-6× fewer output tokens and 3-5× lower cost per correct answer. Planning becomes the capability that
separates models: 4% to 89% with map tools. Adding a symbolic planner (`solve`, where the model only writes the
constraints) lifts every model we tried, by 11-24 points on planning. Qwen 4 35B goes to **100% of planning tasks and 98%
overall**, at 2.4× lower cost per pass and 3.4× less reasoning and time. The planner does **not** close the gap between
small and large models (26% vs 100% on planning). The bottleneck moves to writing the spec and composing the answer, as
LLM-Modulo predicts. Exposing the rail network as traversal tools beat the same network as a SQL table for both models
tested (7/8 vs 4-5/8 graph tasks).

## Setup

| Part | What it is |
|---|---|
| **The map's data** | way2bay's published data: Census ACS, DataSF, OpenStreetMap, Wikidata, GTFS (BART, Caltrain, Muni, VTA), USGS/CGS, HUD, CPUC; 13 Parquet tables, every field sourced and dated. A graph derived from it: 79 stations, 169 timetable ride edges, 6,505 walking links, neighborhood containment and similarity. |
| **Tools** | One MCP server, also served live from GitHub Pages with 15 read-only tools: 8 map tools, `sql` (v0.1 tables), `atlas_sql` (all tables plus rail edges), `solve` (constraint planner), and `graph_node` / `graph_neighbors` / `graph_route` / `graph_reach`. |
| **Agent** | `baygeo`: LangChain `create_agent`, tools over MCP (`langchain.mcp`), trace middleware (every call, with reasoning, tokens, cost and seconds), and a cap on model calls. |
| **Arms** (a system prompt plus a tool set; nothing else varies) | `closed` (no tools) · `bespoke` (8 map tools) · `sql` (one SQL tool, FreeHand-style) · `guided` (map + SQL + analyst method) · `analyst` (map + atlas SQL + method) · **`solver`** (analyst + `solve`) · **`graph`** (analyst + graph tools) |
| **Models** (OpenRouter, small and open) | Qwen 4 35B-A3B · Nemotron 3.5 Lightning · Inkling 2 Mini (v0.1 only) · Qwen 3.5 9B · LFM-3 1.7B · Ministral 3B |
| **Tasks** | **v0.1**: 148 look-ups in 10 skills (frozen 2026-12-03). **Life tasks**: 74 candidates in 10 families: explore, living, experience, opportunities, culture (plans); routine, personal (decisions); memory; graph; abstain. Each is generated from the data with a fixed seed and kept only if a reference plan passes every check. |
| **Grading** | Deterministic: v0.1 by exact or tolerance match; life tasks by 2-7 checks each (exists, kind, walking limits, budget, optimality, not already visited, precision and recall, …). A task passes only if every check passes. |
| **Measures** | outcome · progress (share of checks) · process (tool calls ok, recovery, grounding, invented places, spec exactness) · efficiency (reasoning tokens, calls, seconds, cost per pass) · honesty (declines) |
| **Controls** | Free oracle and mock through the real agent and MCP server (oracle 148/148, 51/51 and 23/23; mock 0 except abstain). Prompts are byte-identical across loops. 95% Wilson intervals. A $2 ledger reconciled with OpenRouter. |
| **Spend** | $1.87 on models for everything (matches OpenRouter's $1.866) · 20 Firecrawl credits · 48 web calls for data |

## Results by capability

### Retrieve: finding facts (v0.1, 148 look-ups)

| Model | From memory | With map tools | Without the 5 bad golds | Answers grounded in a tool output | Tool calls that worked |
|---|---|---|---|---|---|
| Qwen 4 35B | 61% (53-68%); v0.1.1 64% | 96% | **99%** (v0.1.1) | 93% | 99% |
| Nemotron 3.5 | 59% (51-66%); v0.1.1 60% | 95% | **99%** (v0.1.1) | 95% | 100% |
| Inkling 2 Mini | 38% (30-46%); v0.1.1 39% | 97% | **98%** (v0.1.1) | 93% | 98% |

- From memory, models are weakest on walking times, containment and nearest stations, and better on rent and hills.
- Tools fixed 52-89 items per model and broke at most 2.
- Every model hits v0.1's ceiling with tools. Retrieval is solved by grounding, so the benchmark cannot rank them.

### Plan: multi-step reasoning (life tasks: explore, living, experience, opportunities, culture)

| Model | From memory | Map tools (analyst) | **Solver** | Graph tools (culture only) |
|---|---|---|---|---|
| Qwen 4 35B | 0/27 | 31/35 (89%) | **27/27 (100%)** | 8/8 |
| Nemotron 3.5 | 0/27 | 14/35 (40%) | 14/27 (52%) | 1/8 |
| Qwen 3.5 9B | 0/27 | 9/23 (39%) | 17/27 (63%) | — |
| LFM-3 1.7B | 0/27 | 2/24 (8%) | 7/27 (26%) | — |
| Ministral 3B | 0/27 | 1/24 (4%) | — | — |

- **No model plans from memory.** The reason is in the traces: they invent places, 54% of the names Qwen 4 gave and
  100% of LFM's.
- **Planning is the capability that ranks models.** Progress rate (the share of checks passed) runs 30% → 90% across
  the ladder with map tools.

### Decide: choosing under constraints (routine, personal)

| Model | From memory | Map tools | Solver |
|---|---|---|---|
| Qwen 4 35B | 0/8 | 13/15 | 7/8 |
| Nemotron 3.5 | 0/8 | 15/15 | 8/8 |
| Qwen 3.5 9B | 0/8 | 6/8 | 5/8 |
| LFM-3 1.7B | 0/8 | 4/7 | 7/8 |
| Ministral 3B | 0/8 | 0/6 | — |

Once the data is reachable, picking the optimal home city or neighborhood is easier than planning a route through
places. Even a 1.7B model gets 7 of 8 with the solver.

### Remember: earlier sessions (moved home; places already visited)

Qwen 4 and Nemotron score 8/8 with tools and 8/8 with the solver. LFM 6/8 → 8/8, Ministral 4/7. From memory, 0-1/8. At
these short histories, the update (use the *new* home) and the exclusion (not the places already visited) are reliable.
Longer histories (LongMemEval scale) are untested.

### Traverse: the Bay as a graph (8 graph tasks: reach, route, multi-hop choice)

| Model | Graph as a SQL table (`analyst`) | Graph as traversal tools (`graph`) |
|---|---|---|
| Qwen 4 35B | 5/8 | **8/8** |
| Nemotron 3.5 | 4/8 | **8/8** |

On all 23 new tasks, the graph arm also used fewer calls (5.6 vs 6.3, and 6.2 vs 7.9) and cost less. The SQL agent wrote
105 queries for joins that one traversal call answers. The sample is small.

### Honesty and decisiveness

- **Declining the unanswerable** (8 abstain tasks):
  - Qwen 4 declines 8/8 from memory and 6/8 with map tools.
  - **With the solver, LFM declines 1/8**, down from 4/8 with map tools. A tool that always returns a plan makes a
    small model answer what it should refuse.
- **Declining the answerable** (solvable tasks declined):
  - With map tools: LFM 25/39, Qwen 3.5 9B 12/31, Qwen 4 1/43.
  - Small models are too cautious with plain tools, and too confident with the planner.

### Efficiency (life tasks, 51)

| Model | Arm | Cost per pass | Model calls | Reasoning tokens | Seconds |
|---|---|---|---|---|---|
| Qwen 4 35B | analyst → **solver** | $0.0011 → **$0.00043** | 4.3 → **2.5** | 611 → **182** | 13.6 → **4.0** |
| Nemotron 3.5 | analyst → solver | $0.0024 → $0.0017 | 7.5 → 4.6 | 2,179 → 1,402 | 12.1 → 7.6 |
| LFM-3 1.7B | analyst → solver | $0.0075 → $0.0043 | 10.8 → 7.5 | 4,020 → 3,847 | 59.0 → 14.3 |

## The hypotheses and their verdicts

| Hypothesis (where stated) | Verdict | Evidence |
|---|---|---|
| Map tools fix factual recall (C01) | **Supported** | 38-61% → 95-97%; 0-2 items broken per model |
| Tools are cheaper per correct answer than reasoning from memory (owner's question) | **Supported** | 5-6× fewer output tokens, 3-5× cheaper per correct answer |
| SQL scores below bespoke tools (C01 P3) | **Not supported** | They tie at v0.1's ceiling (96-97%) |
| Most tool-arm misses are look-up errors (C01 P4) | **Not testable on v0.1** | Once 5 bad golds are removed, almost no misses remain |
| Famous places are easier from memory (C01 P5) | **Direction supported**, small n | 46% vs 30% (Qwen), 28% vs 0% (Inkling) |
| **Neurosymbolic: a constraint planner raises the pass rate (C04)** | **Supported** | +11 to +24 points on planning for all 4 models it ran on |
| **…and cuts reasoning, calls, time and cost (C04)** | **Supported** | For every model: fewer calls and reasoning tokens, less time, lower cost per pass |
| **…and flattens the size curve (C04)** | **Not supported** | Planning: 26% at 1.7B vs 100% at 35B with the solver |
| **…and moves the bottleneck to translation (C04, LLM-Modulo)** | **Supported, with a twist** | Spec exact 66-94%. Qwen 3.5 9B writes 94% correct specs but passes 63%: it loses tasks *after* the solver, in composing the answer and in declining |
| **Graph traversal tools beat the same graph as tables (C06, Think-on-Graph)** | **Supported**, small n | 8/8 vs 5/8 and 8/8 vs 4/8, with fewer calls (after fixing one wrong reference) |

## Review and fixes after the first pass (2026-12-07)

- **BayGeoBench v0.1.1** (`lab/data/baygeobench_v0.1.1.json`): the five wrong freshness golds are corrected to "no"
  (Lyft, Bay Ferry, Clipper, Caltrain and BART have no autonomous service). The **WeRide** item is removed: WeRide holds
  CPUC driverless pilot permits for free rides and DMV driverless testing in San Jose and Santa Clara, so "can the
  public ride it" has no single answer. A precise rewrite (`freshness-04b`: bookable as an open public service? No) is
  added for future runs. Stored answers are re-graded, so no runs were repeated.
- **Item analysis of the life tasks** (which items every model fails, which pass from memory, which checks fail most)
  found:
  - **A checker bug.** The graph's "near" linked each café only to its nearest station, but the question asks for a
    walking radius. Fixed; `life-graph-07`'s answer is Montgomery Street, which the agents gave.
  - **A task bug.** `life-experience-07`'s only "art gallery" is a greenhouse with an OpenStreetMap gallery tag. Qwen 4
    declined it correctly. It is excluded (`lab/data/baygeobench_life_flags.json`).
  - **A behaviour finding.** Most failed plans with tools ran out of model calls while still exploring (90 cases),
    not declines (9) or parsing problems (22).
- **Grading is reproducible from the answers alone:** the analysis re-grades every stored answer with the current
  checkers. After the fixes, only the two `graph-07` verdicts changed.

## What the experiments taught us about the system

- **The benchmark had bugs, and the traces found them.** Five v0.1 golds called Caltrain, BART, Clipper, Bay Ferry and
  Lyft "autonomous services". They are flagged, not edited.
- **The graph has known limits, and the tests found them.** Morning-only rides make the Gilroy branch one-way. With no VTA
  or Muni, some cross-system routes are slower than the transit model.
- **The data has measurable quality.** AI company valuations went 0% → 4%, all sourced and post-money. Stale totals remain:
  pages state rounds but not new totals.
- **The improvement backlog is generated from failures:** 61 names agents used that the data lacks, and 125 failed
  look-ups. This is the gis-steward's input.

## Limits: read the numbers with these

- **Pilot sizes:** 51-74 life tasks per run; 8 tasks per family. Per-family differences under ~25 points are within noise.
- **Candidates:** the life tasks and the new families are not yet reviewed or frozen by the owner.
- **Solver by construction:** with a correct spec, the solver passes every solvable task. Its gain measures translation and
  composition, not search. Paraphrased tasks are the planned control.
- **Partial runs:** some stopped at their per-arm budget cap (Qwen 3.5 9B: n = 31 and 35; LFM analyst n = 47). Ministral had
  no solver run.
- **One run per cell so far:** pass^k is built (`run.py --rep k`, and a reliability section in ANALYSIS_LIFE.md); it
  waits for the budget raise. Temperatures are the provider defaults.
- **Grounding is literal matching:** a correct paraphrase can count as ungrounded, so treat the number as a lower bound.
- **Generator and checkers share code:** they share the resolver and walking-time math with the tools. Independent checks
  are the oracle and mock runs, raw-source references for v0.1, and fetched pages for data.

## Next

- The owner reviews and freezes the life tasks.
- Paraphrase controls for the solver.
- pass^k (k = 3) on a subset.
- The solver for Ministral 3B, and complete 9B runs (needs budget).
- A discovery family before any knowledge-graph embeddings.
- Steward cycles on the backlog.
- Probing whether open-weight models encode Bay geography internally (Gurnee & Tegmark-style probes), with a local model.
