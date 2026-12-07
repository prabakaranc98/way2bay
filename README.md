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

## System

<p align="center"><img src="docs/system.svg" alt="way2bay system: open data, pipeline and data contract; GitHub Pages serving the map, agent access and the MCP server file; the MCP server running on the client; the Lab's evaluator agent, BayGeoBench, eval harness, baygeo agent and results" width="100%"></p>

Four parts. Each works on its own, and each part's output is the next one's input.

| Part | What it is | Where |
|---|---|---|
| **Map (GIS + UX)** | The field guide: 17 lenses, My Bay, compare, plan and a tour. Static files, no server, no key. | `site/` |
| **Data contract** | Every layer as GeoJSON, JSON and Parquet, with a field dictionary and dated sources. `llms.txt` is the guide for agents. | `site/data/`, `site/llms.txt` |
| **MCP server** | 15 read-only tools: 8 map tools, two SQL tools, a constraint planner (`solve`) and 4 graph-traversal tools. Pages serves it as one file; it runs on the user's machine. | `lab/mcp/` → `site/mcp/way2bay_mcp.py` |
| **Agents and evals** | `baygeo`, the agent under test, and `evaluator`, which writes and curates tasks and analyzes runs. The eval harness runs one on the other's tasks. | `lab/agents/`, `lab/evals/` |

### The site as an MCP server

```bash
claude mcp add way2bay -- uv run https://pracha.me/way2bay/site/mcp/way2bay_mcp.py
uv run https://pracha.me/way2bay/site/mcp/way2bay_mcp.py --list      # the tools, as JSON
```

For Claude Desktop, Cursor or any MCP client:

```json
{ "mcpServers": { "way2bay": { "command": "uv", "args": ["run", "https://pracha.me/way2bay/site/mcp/way2bay_mcp.py"] } } }
```

- **Why the server runs on your machine.**
  - GitHub Pages answers GET only; a POST returns 405 (checked 2026-12-07).
  - MCP's remote transport needs POST, so a remote endpoint would need a host.
  - Instead, Pages serves the server's code and its data, and `uv` runs it locally over stdio.
  - The first start takes about 25 s: dependencies, plus 12 MB of data cached in `~/.cache/way2bay/`.
  - It refreshes when the site's build date changes.
- **The tools:**
  - `find_place`, `geo_relation` (distance, walking minutes, compass direction), `nearest_station`
  - `transit_minutes` (to Stanford, Berkeley, FiDi or Mountain View)
  - `area_profile` (an SF neighborhood's rent, slope, incidents, liveliness and type)
  - `count_nearby`, `place_fame`, `mobility_status` (robotaxi operators)
  - `sql`: read-only DuckDB over places, stations, neighborhoods, tracts, creeks, trails and mobility notes
  - `atlas_sql`: read-only DuckDB over all 13 published tables, plus `rail_edges` (the rail graph)
  - `solve`: a constraint planner. Give it a JSON spec (a walk, things nearby, a weekend, companies near transit,
    a home city), and it returns plans that satisfy the constraints, with walking minutes.
  - `graph_node`, `graph_neighbors`, `graph_route`, `graph_reach`: traverse the Bay as a graph (rides, transfers,
    walks, neighborhoods)
- **One source of truth.** The served file is generated from `lab/geo.py` and `lab/sqltool.py` (`make mcp`;
  `make mcp-check` catches drift). BayGeoBench's gold answers come from the same functions.
- **Not yet:**
  - WebMCP: the page registering its tools for in-browser agents. Chrome origin trial only.
  - An MCP server card for discovery: the spec is still moving.

### Run the whole stack locally: map, data, MCP and REST in one server

<p align="center"><img src="docs/local_stack.svg" alt="way2bay on your machine: one server serving the map, the Lab, the data contract, MCP over HTTP and a REST API from the same read-only tool modules; people, agents, scripts and the eval harness all use it" width="100%"></p>

GitHub Pages is one presentation. The same stack runs on your machine as a server, giving agents an environment with
the same tools, the same data and the same map a person sees.

```bash
make setup                      # once: Python 3.12 venv with the pipeline, agents and server dependencies
make server                     # http://127.0.0.1:8780
claude mcp add --transport http way2bay http://127.0.0.1:8780/mcp     # connect any MCP client over HTTP
curl -s -X POST http://127.0.0.1:8780/api/tools/graph_route \
     -H 'Content-Type: application/json' -d '{"from_station":"Glen Park BART","to_station":"Downtown Berkeley BART"}'
.venv/bin/python lab/evals/run.py --model oracle --arms solver --bench lab/data/baygeobench_life_candidates.json --server http
```

| Path | What it serves |
|---|---|
| `/site/` | the map (GIS + UX) |
| `/lab/` | the Lab: tasks and results |
| `/site/data/` | the data contract: GeoJSON, Parquet, `meta.json`, `llms.txt` |
| `/mcp` | all 15 tools over MCP's streamable HTTP transport |
| `/api/tools`, `/api/tools/{name}` | the same tools as JSON over REST, for scripts and notebooks |
| `/api/health` | the tool count and the data build date |

The server binds to 127.0.0.1 by default, and every tool is read-only. The eval harness can run against it
(`--server http`), so agents are measured against exactly what the server gives anyone.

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
  - An MCP server for any agent: see [The site as an MCP server](#the-site-as-an-mcp-server).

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

## The Lab: how well does an agent reason about a real place?

> **Results report:** [lab/RESULTS.md](lab/RESULTS.md) covers how well models retrieve, plan, decide, remember and
> traverse, the neurosymbolic hypotheses with verdicts, the setup and the limits. Method and references:
> [lab/METHOD.md](lab/METHOD.md).

`lab/` measures an agent's geospatial reasoning on one metro, the Bay Area, with deterministic grading.

**The question.** For one real metro:
- Where does a model's own knowledge fail?
- How much of that do grounded map tools, reached through MCP, fix?
- Does the model know when it doesn't know?
- Next, beyond recall: can it plan and combine layers? That means multi-step spatial analysis, inference from
  evidence, and decisions under constraints (where to live, what to do, where the opportunities are).

**What's known, what's open, what's ours** (the papers are cited from memory and not yet re-read):
- **Known:** models hold coarse geography and miss precise, local and fresh facts (Gurnee & Tegmark 2023;
  GeoLLM; MapEval). Retrieval helps most on less-known entities (Mallen et al. 2023).
- **Open:** when to trust memory and when to look up, and whether tool-heavy scaffolding still helps strong
  models (the FreeHand claim).
- **Ours:** one metro, dated public sources, a freshness slice no training set can hold, and tasks a person
  moving here actually has.

### Setup

**`baygeo`, the agent under test** (`lab/agents/baygeo/`):
- Built with LangChain's `create_agent`.
- Tools come from the way2bay MCP server (`langchain.mcp.MCPAdapter`, stdio).
- Middleware: `TraceMiddleware` records every model call and tool call; `ModelCallLimitMiddleware` caps the
  number of model calls.
- An **arm** is a system prompt plus a tool set; nothing else varies.

| Arm | Tools (through MCP) | Model calls | System prompt |
|---|---|---|---|
| `closed` | none | 1 | answer from your own knowledge |
| `bespoke` | the 8 map tools | 10 | use the tools to check facts |
| `sql` | one read-only SQL tool + a cost meter | 12 | FreeHand-style: a data description, no workflow |
| `guided` | the 8 map tools + SQL | 12 | a full geospatial-analyst method: resolve, plan, compute, check |
| `analyst` | map tools + `atlas_sql` (all 13 published tables) | 14 | the guided method with the full data description |
| `solver` | analyst tools + `solve` (constraint planner) | 10 | translate the request into a spec, let the solver search, check, answer |
| `graph` | analyst tools + 4 graph traversal tools | 12 | Think-on-Graph traversal: start at the node, follow one relation, prune |

**Models** (small and open, through OpenRouter; prices per million tokens, in / out):
- `qwen/qwen4-35b-a3b`: $0.06 / $0.36
- `nvidia/nemotron-3.5-lightning`: $0.06 / $0.16
- `thinkingmachines/inkling-2-mini`: $0.06 / $0.24
- `deepseek/deepseek-v4.1-flash-1017` is reserved for the evaluator: $0.02 / $0.20
- **The size ladder for the life tasks:** `liquid/lfm-3-1.7b` (1.7B), `mistralai/ministral-3b-2512` (3B) and
  `qwen/qwen3.5-9b` (9B), at $0.06-0.15 per million tokens in.

**BayGeoBench** (`lab/data/baygeobench.json`):
- **v0.1:** 148 items in 10 skills, frozen 2026-12-03.
  - The skills: containment, walking time, nearest station, transit time, rent and hills comparisons,
    counting nearby, fame, compass direction, and freshness (robotaxi status as of Dec 2026).
  - Gold answers come from `lab/geo.py`.
- **v0.2 (next):** task families written by the evaluator agent:
  - spatial data science: aggregation, density, correlation across tracts
  - inference from evidence
  - decisions under constraints
  - urban living: essentials, the 15-minute score, ground
  - culture
  - exploration: getaways
  - opportunities: AI companies near transit
  - Each gold answer is the output of a query the evaluator writes and the harness executes, never an LLM's
    say-so. The owner reviews v0.2 before it is frozen.

**`evaluator`, the eval agent** (`lab/agents/evaluator/`; protocol C02 in EVAL.md):
- **Write:** `create_agent` with structured output (`TaskBatch`), run on DeepSeek V4.1 Flash, which is not
  one of the models under test.
  - It explores the data through the same MCP server: the 8 map tools plus `atlas_sql`, a read-only SQL tool
    over all 13 published tables.
  - It proposes tasks per family. Each task states its definitions, the steps it needs, and a `gold_sql`
    that returns the answer.
- **Curate** (`curate.py`, deterministic, no LLM):
  - Each gold query runs twice.
  - A task is dropped for an error, an empty result, non-determinism, a tie at the top, the answer in the
    question, a choice gold missing from its options, or duplicating a kept task.
  - What survives are candidates for the owner's review: `lab/data/baygeobench_v0.2_candidates.json` and
    `…_review.md`.
- **Analyze:** reads the traces and writes the failure analysis.

**The eval harness** (`lab/evals/`):
- `run.py` runs a model × arm × benchmark, resumably, and writes for each:
  - a scored row per item: `lab/results/<provider>__<model>__<arm>.jsonl`
  - full traces: `lab/traces/…`, a manifest per session, then every call with tokens, cost and seconds, and
    every tool call with its arguments and full output. The manifest holds the git commit, package versions,
    data build date, the MCP file's sha256, the exact system prompt and the tool schemas.
- Traces record **the model's reasoning** for every call, and the **full transcript** of every item. The schema
  and uses are in [`lab/traces/README.md`](lab/traces/README.md).
  - `make lab-export` flattens them into `items.parquet` and `steps.parquet` for DuckDB or pandas.
  - Uses: failure mining, reasoning against outcome, tool-use patterns, benchmark validity, and correct
    trajectories as training data.
- `ledger.jsonl` records every paid call. Runs stop before the owner's **$2.00 total budget**.
- **The traces already found a benchmark bug.**
  - Five v0.1 freshness items ask about the "autonomous service" of Caltrain, BART, Clipper, Bay Ferry and
    Lyft. The template's gold says "yes", and a model reading the tool output correctly says "no".
  - They are flagged in `lab/data/baygeobench_flags.json` and not edited. The analysis reports accuracy with
    and without them.
- **Free checks** go through the real agent and MCP server (`make lab-check`): a scripted oracle must score
  148 / 148, and a mock must score 0 / 148. Both pass.

### Life tasks: plans, routines and memory (C03 candidates)

v0.1 measures look-ups, and every model reaches its ceiling with tools. The life tasks measure what a person moving
here actually needs, following the planning and agent benchmarks that came before:
- TravelPlanner and NaturalPlan: constraints checked by programs.
- GeoBenchX: unsolvable tasks.
- LongMemEval: memory updates and declining when unsure.
- τ-bench: reliability over repeated runs.

- **51 tasks in 7 families:**
  - **explore:** a walk from a station through given kinds of places, under walking limits.
  - **routine:** a home city for a weekly Stanford/Berkeley schedule under a rent cap.
  - **living:** essentials within a walk.
  - **opportunities:** AI companies at a stage, near transit.
  - **experience:** a first weekend across neighborhoods.
  - **memory:** the user moved and has been to some places; suggest something new.
  - **abstain:** questions the data cannot answer.
- **Graded by 19 deterministic checks** (`lab/evals/verify.py`). A task passes only if all its checks pass,
  and any plan that passes is right.
- **Generated from the data with a fixed seed** (`lab/evals/life_tasks.py`) and **curated**:
  - each task has a reference plan that passes every check;
  - duplicates are dropped;
  - names a person couldn't look up are excluded;
  - weekend plans use places to visit, not offices.
  - 214 candidates were dropped, each with its reason.
- **The eval set:** [`lab/data/BAYGEOBENCH_LIFE.md`](lab/data/BAYGEOBENCH_LIFE.md), and on the Lab page.
- **Free checks:** the oracle passes 51 / 51. The mock passes only the 8 abstain tasks and is recorded
  declining all solvable ones.

**Small models can drive the tools.** On a v0.1 smoke (3 items), LFM-3 1.7B and Qwen 3.5 9B scored 3/3 with
the map tools over MCP, and Ministral 3B scored 1/3, at about $0.0003 per item.

**Neurosymbolic (C04, built and piloted; results below).**
- **The idea:** add a `solve` tool that takes a constraint spec and returns verified plans. The LLM only
  translates the request into the spec.
- **Why:** in Hao et al. 2024, translating to a solver took TravelPlanner from 0.6% to 93.9%.
- **The question:** does that flatten the model-size curve here?
- **Evidence already in hand:** grounding in symbolic tools cut tokens and cost.

| Model | Closed-book → 8 map tools: accuracy | Output tokens per item | Seconds | Cost per 1,000 correct |
|---|---|---|---|---|
| Qwen 4 35B | 61% → 96% | 1,192 → 222 | 7.9 → 2.6 | $0.71 → $0.22 |
| Nemotron 3.5 | 59% → 95% | 1,593 → 276 | 7.5 → 3.3 | $0.48 → $0.16 |
| Inkling 2 Mini | 38% → 97% | 3,193 → 640 | 22.6 → 6.1 | $1.62 → $0.30 |

### A self-improving GIS loop (Claude Code)

`.claude/agents/gis-steward.md` and the `/improve-gis` skill run **one measured improvement per cycle**:

1. Mine the backlog from the traces (`lab/evals/gaps.py` → `lab/results/GAPS.md`): names agents use that the
   tools miss, places the data lacks, flagged golds, and known data gaps.
2. Pick one gap, and write the expected effect in DECISIONS.md *before* changing anything.
3. Fix it: an alias, a new source (registered in the catalog as unverified, with a recorded download), or a
   tool field.
4. Rebuild, then run the free checks and a held-out seed.
5. Re-measure the evidence items under a $0.05 cap.
6. Record whether the change was kept or reverted.

It never pushes or deploys, and never edits a frozen eval. Run it with `/improve-gis`, or daily with
`/loop 1d /improve-gis`.
- **First backlog:** tool look-ups fail on "Montgomery St BART", "Civic Center BART" and "SFO". These are
  missing aliases, the cheapest first cycle.

### What we measure

1. **Accuracy:** per skill and overall, strict and lenient, with 95% Wilson intervals.
2. **Gap map:** closed-book accuracy per skill. This is what the model gets wrong from memory.
3. **Paired outcomes:** closed vs each tools arm, per item: fixed, broken, both right, both wrong (McNemar).
4. **Knows it doesn't know:** closed-book confidence on right vs wrong answers (Brier, AUROC), and the
   look-up rate per arm.
5. **Trajectory:** did the agent call the tools the task needs (agentevals superset match against the
   reference calls)?
6. **Failure taxonomy**, decided by rules from each trace:
   - no look-up
   - tool errors only
   - had the evidence and still answered wrong
   - never got the evidence
   - format, turn limit, provider error
7. **Popularity:** closed-book accuracy by how famous the named places are (0, 1–4, 5+ Wikipedia languages).
8. **Effort:** model calls, tool calls, tokens, seconds, and **cost per correct answer**.

**Predictions** (written before the first paid run, in EVAL.md, C01):
- Closed-book is weakest on counts, transit times, walking times and fame.
- `bespoke` scores ≥ 90%.
- `sql` scores below `bespoke`.
- Most tool-arm misses are look-up errors, not misreads.
- Famous places are easier from memory.

### Findings so far (pilot, 2026-12-07)

These are measured, not projected. Life tasks are **candidates** (owner review pending), n = 51 per run, with 95%
Wilson intervals. Full tables: [`lab/results/ANALYSIS.md`](lab/results/ANALYSIS.md) and
[`lab/results/ANALYSIS_LIFE.md`](lab/results/ANALYSIS_LIFE.md).

**1. Look-ups (v0.1, 148 items): memory fails, map tools fix it, and they make it cheaper.**

Scored on **BayGeoBench v0.1.1**: the five wrong freshness golds are corrected to "no", and the ambiguous WeRide
item is removed. The stored answers were re-graded, so no new runs were needed.

| Model | From memory (v0.1.1) | With the 8 map tools (v0.1.1) | v0.1 as frozen | Output tokens per item | Cost per 1,000 correct |
|---|---|---|---|---|---|
| Qwen 4 35B | 64% (56-71%) | **99%** (96-100%) | 61% → 96% | 1,192 → 222 | $0.71 → $0.22 |
| Nemotron 3.5 Lightning | 60% (52-68%) | **99%** (96-100%) | 59% → 95% | 1,593 → 276 | $0.48 → $0.16 |
| Inkling 2 Mini | 39% (31-47%) | **98%** (94-99%) | 38% → 97% | 3,193 → 640 | $1.62 → $0.30 |

- Tools fixed 52-89 items per model and broke at most 2 (McNemar p < 0.001).
- From memory, models are weakest on walking times, containment and nearest stations. Inkling's reasoning
  ran out of tokens on a quarter of its closed-book items.
- With tools, every model hits v0.1's ceiling, so look-ups cannot tell models or arms apart.

**2. Life tasks (plans, routines, memory, abstention): a neurosymbolic solver wins on accuracy, cost and time.**

| Model (size) | From memory | Analyst (tools) | **Solver** (tools + `solve`) | Spec exactly right | Solver: cost per pass · reasoning tokens · seconds |
|---|---|---|---|---|---|
| Qwen 4 35B (A3B) | 16% | 88% (77-94%) | **98% (90-100%)** | 84% | $0.00043 · 182 · 4.0 (analyst: $0.0011 · 611 · 13.6) |
| Nemotron 3.5 Lightning | 8% | 65% (51-76%) | 67% (53-78%) | 75% | $0.0017 · 1,402 · 7.6 (analyst: $0.0024 · 2,179 · 12.1) |
| Qwen 3.5 9B | 8% | 48% (n=31) | 63% (n=35) | **94%** | $0.0054 · 440 · 20.9 |
| LFM-3 1.7B | 10% | 34% (n=47) | 45% (32-59%) | 66% | $0.0043 · 3,847 · 14.3 |
| Ministral 3B | 0% | 13% (n=45) | (not run: budget) | — | — |

- **From memory, plans fail**, and models invent places: 54% of the places Qwen 4 named, 38% of Nemotron's, 40%
  of Qwen 3.5's, 79% of Ministral's and 100% of LFM's do not exist in the data.
- **The solver helps every model it ran on,** by 2-15 points, and it makes them cheaper and faster. Qwen 4 35B
  passes 50 of 51, at 2.4× lower cost per pass, 3.4× fewer reasoning tokens and 3.4× less time than with tools
  alone.
- **The bottleneck moves.**
  - For LFM (66%) and Nemotron (75%), it is translation: the spec they write does not match the request.
  - Qwen 3.5 9B writes the right spec 94% of the time but passes only 63%. It loses tasks after the solver
    answers: copying the plan into the answer, or declining a solvable task (11 of 35).
  - This is LLM-Modulo's division of labour, measured stage by stage.
- **Small models decline too much.** LFM declined 25 of 39 solvable tasks with tools, and Qwen 3.5 9B 12 of 31.
  Honesty without usefulness is its own failure.
- **The solver does not flatten the size curve:** 45% at 1.7B against 98% at 35B. Translation and decisiveness
  still scale with the model.
- **Caveat:** with a correct spec the solver passes 43 of 43 solvable tasks by construction, so its gain measures
  translation and composition, not search. The 9B rows stopped at the per-arm budget cap (n = 31 and 35).

**2b. The Bay as a graph: traversal tools beat the same graph as a table** (23 new tasks: graph, personal, culture).

| Model | `graph` arm (traversal tools) | `analyst` (rail graph as a SQL table) | On graph tasks alone |
|---|---|---|---|
| Qwen 4 35B | **23 / 23** (5.6 calls, $0.021) | 18 / 23 (6.3 calls, $0.028) | **8/8** vs 5/8 |
| Nemotron 3.5 | **16 / 23** (6.2 calls, $0.032) | 13 / 23 (7.9 calls, $0.039) | **8/8** vs 4/8 |

These numbers are after an item analysis found one wrong reference. `life-graph-07` counted cafés "near" a station by
nearest-station assignment, while the question asks for a walking radius. The graph is fixed, and stored answers are
re-graded (the agents had answered Montgomery Street, which is right).

The SQL agent spent 105 queries on joins that one traversal call answers. Representation is a real variable,
measured here on a small pilot.

**3. The traces found a benchmark bug.** Five v0.1 freshness golds were wrong, because the template applied
"autonomous service" to Caltrain, BART, Clipper, Bay Ferry and Lyft. A model reading the tool output answered
correctly and was marked wrong. These items are flagged, not edited.

**4. The world model's own quality is measurable, and improvable.**
- **AI companies before:** totals fresh within 90 days 3%; dated 60%; sourced 62%; valuations 0%; verified 59%;
  16 totals dated before their own last round.
- **A gis-steward cycle** (web search, 48 of 60 calls, no Firecrawl) refreshed 25 companies.
  - It **missed its own prediction** (stale totals 16 → 15, against a predicted ≤ 10), because most pages
    state a round but not a new total, and summing rounds is not allowed. That is recorded in DECISIONS.md.
  - It recorded 5 sourced post-money valuations.
- **One capped Firecrawl run** (`/procure-data`: 4 calls, 20 credits) pulled 200 rounds from 2026.
  - That gave 12 proposals. 6 passed the rules, and after a duplicate check **1 was applied** (Simile: Series B,
    $2B post-money).
  - Uniphore and Labelbox were held as the same round re-dated, and 4 valuations were held because their
    source does not say post-money.
- **After:** valuations **0% → 19%** (28 companies: 6 post-money, 19 as reported, 3 press-reported and unconfirmed).
  Each has its basis, date and source, and the owner chose to publish figures without a stated basis, labeled as such.
  Last rounds rose 87% → 88%. Published through `pipeline/refresh_ai_companies.py` and Parquet.

**Spend:**
- Paid model calls: **$1.87 of the owner's $2**. The ledger matches OpenRouter's own count ($1.866).
- Firecrawl: **20 credits**.
- Web search by the steward: 48 calls.

**Next:**
- The owner's review of the life tasks, the new families and C04 to C07.
- pass^k reliability.
- The solver for Ministral 3B, and the 9B rows completed, when budget allows.
- Paraphrased tasks as a control for the solver.
- WebMCP on the live map.
- Steward cycles on the 125 failed look-ups now in the backlog.

### Reproduce

```bash
make mcp-check                                   # the served MCP file is current and lists 9 tools
make lab-check                                   # free: oracle 148/148, mock 0/148, through agent + MCP
echo 'OPENROUTER_API_KEY=...' >> .env            # never committed
make lab-run MODEL=qwen/qwen4-35b-a3b ARGS="--per-skill 1 --max-usd 0.10"
make lab-run MODEL=qwen/qwen4-35b-a3b            # all 148 items, all four arms
make lab-analyze && make lab-summary             # analysis + the Lab page
```

**Engineering notes:**
- **A unit bug in `langchain-openrouter` 0.3.0.** It passes `request_timeout` to the OpenRouter SDK as
  milliseconds. `request_timeout=180` therefore made every call time out and retry for minutes.
  `lab/agents/models.py` passes `180_000`.
- **One event loop per run.** The model's HTTP client is bound to the loop that first uses it.
- **`langchain.mcp` (beta) needs `fastmcp` 4 and `mcp` 2.3.** So `langchain-mcp-adapters`, which needs
  mcp < 2, is not used.

Design and extension points: [ARCHITECTURE.md](ARCHITECTURE.md). Protocols: [EVAL.md](EVAL.md) (C01).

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
site/       index.html, css/, js/ (app.js UI; query/parse/exec/data.js pure), data/, llms.txt, mcp/way2bay_mcp.py (generated)
eval/       questions.yaml (v0), questions_v1.yaml, paraphrases.yaml, answers*.mjs, reference*.py, results/
lab/        geo.py + sqltool.py (the tools), bench.py, score.py, run_baselines.py, summarize.py, index.html, data/, results/, traces/
lab/mcp/    server.py (MCP over stdio), build.py (-> site/mcp/way2bay_mcp.py, server.json, mcp/index.html)
lab/        solver.py (constraint planner, C04), graph.py (the Bay as a graph, C06), METHOD.md (method + references)
lab/procure/ rounds.py (extract, verify, propose, apply), ledger.py (Firecrawl ledger)
server/     way2bay_server.py (the whole stack locally: map, Lab, data, MCP over HTTP, REST)
lab/agents/ models.py, middleware.py (traces, reasoning), mcp_client.py; baygeo/ (agent under test: prompts, arms); evaluator/ (prompts, agent, curate)
lab/evals/  run.py (harness), life_tasks.py + verify.py (life tasks and their checks), author.py (v0.2 via the evaluator), reference.py, scripted.py, ledger.py, analyze.py, export.py, gaps.py
.claude/    agents/gis-steward.md, skills/improve-gis/ (the self-improving GIS loop)
docs/       system.svg
tests/      test_data.py, smoke_browser.py
```
