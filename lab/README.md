# The Lab: modules, by layer

[← way2bay](../README.md) · [Lab](README.md) · [All results](RESULTS.md) · [Discovery study](DISCOVERY.md) <!-- nav -->













How well does an agent reason about, plan in, and discover a real place? Everything here is one of five layers; each
layer only calls the ones above it. Studies and their results are at the bottom.

```
tools (the world, read-only)  →  MCP server  →  agents (LangChain)  →  eval harness  →  analysis
        lab/*.py                  lab/mcp/       lab/agents/            lab/evals/        lab/evals/, lab/results/
```

## 1. Tools: the map as tools (read-only, deterministic, no model calls)

| Module | What it is | MCP tools |
|---|---|---|
| [`geo.py`](geo.py) | the 8 map tools over the published data | `find_place`, `geo_relation`, `nearest_station`, `transit_minutes`, `area_profile`, `count_nearby`, `place_fame`, `mobility_status` |
| [`sqltool.py`](sqltool.py) | read-only SQL: v0.1 schema, and the atlas (every published table + `rail_edges`) | `sql`, `atlas_sql` |
| [`solver.py`](solver.py) | C04 constraint planner; also the one name resolver everything shares | `solve` |
| [`graph.py`](graph.py) | C06 the Bay as a graph: stations, rides, walks, neighborhoods | `graph_node`, `graph_neighbors`, `graph_route`, `graph_reach` |
| [`discover.py`](discover.py) | C08 the graph-program engine (route, reach, near, long tail, exclude, diversify) and a search box | `discover`, `search_places` |
| [`graph_export.py`](graph_export.py) | writes `site/data/graph_nodes.json` for the graph page | — |

## 2. MCP server

[`mcp/server.py`](mcp/server.py) serves the tools (stdio, or HTTP via `server/way2bay_server.py`);
[`mcp/build.py`](mcp/build.py) embeds the tool modules into the one file GitHub Pages serves
(`site/mcp/way2bay_mcp.py`, run with `uv run <url>`). Toolsets: `bespoke`, `sql`, `atlas`, `solver`, `graph`, `search`, `discover`.

## 3. Agents (LangChain `create_agent`, tools from the MCP server, traced)

| Module | Role |
|---|---|
| [`agents/models.py`](agents/models.py) · [`agents/middleware.py`](agents/middleware.py) · [`agents/mcp_client.py`](agents/mcp_client.py) | OpenRouter models; the trace middleware (reasoning, tokens, cost, every tool call); MCP tools as LangChain tools |
| [`agents/baygeo/`](agents/baygeo/) | **the agent under test.** An arm = a system prompt ([`prompts.py`](agents/baygeo/prompts.py)) + a toolset + a call limit ([`agent.py`](agents/baygeo/agent.py)). Arms: `closed`, `bespoke`, `sql`, `guided`, `analyst`, `solver`, `graph`, and C08's `discover-memory`, `-search`, `-graph`, `-program`, `-loop` |
| [`agents/evaluator/`](agents/evaluator/) | **the evaluator: proposes, never grades.** [`agent.py`](agents/evaluator/agent.py) + [`curate.py`](agents/evaluator/curate.py): SQL-gold task writer and its deterministic curator (v0.2, paused) · [`personas.py`](agents/evaluator/personas.py) + [`compile_discovery.py`](agents/evaluator/compile_discovery.py): persona designer and the deterministic task compiler (C08) · [`judge.py`](agents/evaluator/judge.py): blind LLM judge (C08) · [`trace_analyst.py`](agents/evaluator/trace_analyst.py): reads traces, reports process patterns with evidence (C08) |

## 4. Eval harness

| Module | Role |
|---|---|
| [`evals/run.py`](evals/run.py) | runs an arm on a benchmark: one asyncio loop, resumable, ledger-capped, writes results + traces |
| [`evals/ledger.py`](evals/ledger.py) | every paid call; the $5 cap for the whole Lab |
| [`evals/verify.py`](evals/verify.py) · [`evals/verify_discover.py`](evals/verify_discover.py) · [`score.py`](score.py) | deterministic checkers: life tasks (C03, C06) · discovery picks (C08) · v0.1 answers |
| [`evals/reference.py`](evals/reference.py) · [`evals/scripted.py`](evals/scripted.py) | reference calls and the free oracle/mock models (plumbing checks through the real agent + MCP) |
| task writers | [`bench.py`](bench.py) (v0.1, seed) · [`evals/life_tasks.py`](evals/life_tasks.py) (C03, seed 20261207) · [`evals/author.py`](evals/author.py) (v0.2 via the evaluator) · [`evals/author_discovery.py`](evals/author_discovery.py) (C08 via the persona designer + compiler) |

## 5. Analysis (no model calls unless marked)

| Module | Output |
|---|---|
| [`evals/analyze.py`](evals/analyze.py) | `results/ANALYSIS.md`, `ANALYSIS_LIFE.md` (v0.1.1 re-grading, McNemar, calibration, process scorecard, pass^k) |
| [`evals/analyze_discovery.py`](evals/analyze_discovery.py) · [`evals/profile_personas.py`](evals/profile_personas.py) | `results/ANALYSIS_DISCOVERY.md`, `PERSONA_PROFILE.md` |
| [`evals/judge_discovery.py`](evals/judge_discovery.py) (paid) · [`evals/trace_findings.py`](evals/trace_findings.py) (paid) | `results/judge_discovery.jsonl` · `results/TRACE_FINDINGS_DISCOVERY.md` |
| [`evals/figures.py`](evals/figures.py) | `docs/figures/*.svg` |
| [`evals/export.py`](evals/export.py) · [`evals/gaps.py`](evals/gaps.py) · [`evals/data_quality.py`](evals/data_quality.py) | traces as Parquet · `GAPS.md` (the steward's backlog) · `DATA_QUALITY.md` |
| [`procure/`](procure/) | the capped Firecrawl workflow for data (C07) and its ledger |

## Studies

| Study | Question | Write-up | Results |
|---|---|---|---|
| C01-C02 | look-ups: memory vs map tools vs SQL (BayGeoBench v0.1, frozen; v0.1.1 golds fixed) | [METHOD.md](METHOD.md), [../EVAL.md](../EVAL.md) | [results/ANALYSIS.md](results/ANALYSIS.md) |
| C03-C06 | life tasks: plans, routines, memory; the solver (C04) and the graph (C06) | [RESULTS.md](RESULTS.md) | [results/ANALYSIS_LIFE.md](results/ANALYSIS_LIFE.md) |
| C07 | data quality and procurement | [../EVAL.md](../EVAL.md) | [results/DATA_QUALITY.md](results/DATA_QUALITY.md) |
| **C08** | **retrieval or discovery: a persona with a curiosity, five setups** | **[DISCOVERY.md](DISCOVERY.md)** | [results/ANALYSIS_DISCOVERY.md](results/ANALYSIS_DISCOVERY.md) |
| — | the evaluators themselves: what the runs showed, how to tune them (a note) | [EVALUATORS.md](EVALUATORS.md) | — |
| **Bench** | **way2bay-Bench: six families, metrics, the systems ladder, the backlog** | **[BENCH.md](BENCH.md)** | [results/BENCH_STATS.md](results/BENCH_STATS.md) · [retrieval audit](results/RETRIEVAL_AUDIT.md) |
| — | what discovery is, the full Bay graph, systems, evaluation (a design note) | [DISCOVERY_NEXT.md](DISCOVERY_NEXT.md) | — |

## Data, results, traces

- `data/`: benchmarks (frozen v0.1, v0.1.1, life and discovery candidates), personas, flags, and each set's review page.
- `results/`: one JSONL per (provider, model, arm[, ~rep][@bench]); the analyses; `ledger.jsonl`.
- `traces/`: a manifest per session (git sha, prompt and its hash, tools, packages), then one full trace per item
  (reasoning, every model and tool call). Raw `.jsonl` is git-ignored; gzipped copies are committed (`make lab-pack`).
