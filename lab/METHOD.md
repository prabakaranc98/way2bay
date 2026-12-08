# The method: how way2bay's agents and evals are built and improved

[← way2bay](../README.md) · [Lab](README.md) · [All results](RESULTS.md) · [Discovery study](DISCOVERY.md) <!-- nav -->













One structure, five layers. Each layer has a reference it follows, a way it is measured, and a rule for changing it.
References were read as abstracts and search summaries on 2026-12-07 unless marked; claims from them are theirs, not ours.

```
map data  →  tools (MCP)  →  agents  →  evals  →  improvement loop
(data, graph)   (map, SQL,      (baygeo,    (outcome, progress,   (gis-steward: one measured
                 solver, graph)  evaluator)  process, efficiency,   change per cycle)
                                             reliability, honesty)
```

## 1. The map's data: what the agent reasons over

**What we have.**
- A typed data contract (`site/data/`, `meta.json`: fields, units, sources and dates).
- The same tables as Parquet.

**Next: the Bay as a graph (C06).**
- **Nodes:** stations, neighborhoods, cities, tracts, places, essentials and companies.
- **Edges:**
  - `in` (containment)
  - `walk` (minutes)
  - `rides` (station to station, from the GTFS timetables)
  - `serves` (station to tract)
  - `kind` (category)
  - `similar` (neighborhood type)
- **References:**
  - Urban knowledge graphs, for example UUKG (Ning et al., NeurIPS 2023 datasets track; *unverified*).
  - GraphRAG-style indexes, for building one.
  - Think-on-Graph (Sun et al., ICLR 2024, arXiv 2307.07697): the LLM as an agent doing beam search over a
    graph (explore relations, explore entities, prune), with no training. That is the model for how an agent
    should traverse it.
- **Rule:** every node and edge is derived from a published table by code. No hand-made facts.

## 2. Tools: the symbolic layer, served over MCP

| Tool family | What it gives the agent | Reference |
|---|---|---|
| map tools (`geo.py`) | single facts: place, distance, direction, station, transit time | (ours) |
| `sql`, `atlas_sql` | filtering, joins and aggregation over typed tables | FreeHand: one general tool, no workflow |
| `solve` (`solver.py`) | plans that satisfy constraints | LLM-Modulo (Kambhampati et al., ICML 2024 position paper, arXiv 2402.01817): LLMs cannot plan alone but help sound planners; Hao et al. 2024 (arXiv 2404.11891): LLM → SMT → 93.9% on TravelPlanner |
| graph tools (C06) | neighbors, paths, multi-hop traversal | Think-on-Graph |

**Rule:**
- Tools are deterministic and read-only.
- They share one resolver (`solver.matches`).
- They are built into the served MCP file from the same source (`make mcp`).

## 3. Agents

- **`baygeo`:** the agent under test. LangChain `create_agent`, tools from MCP, `TraceMiddleware`, and a cap on
  model calls.
  - An **arm** is a system prompt plus a tool set (`closed`, `bespoke`, `sql`, `guided`, `analyst`,
    `solver`, and `graph` from C06).
- **`evaluator`:** writes and curates tasks. It never grades; a query or a checker computes every gold.

**Rule:**
- One variable per comparison.
- Every prompt and tool schema goes into each run's manifest, with its hash.

## 4. Evals: six measures, all deterministic where possible

| Measure | What it answers | Reference | Where |
|---|---|---|---|
| **Outcome** | Right answer or valid plan? A plan passes only if every check passes | TravelPlanner's final pass rate; NaturalPlan | `score.py`, `verify.py` |
| **Progress** | How far did it get? The share of checks passed | AgentBoard progress rate (Ma et al., NeurIPS 2024, arXiv 2401.13178) | `analyze.py` (C05) |
| **Process** | Right tool, right arguments, sensible order, recovery after errors, no invented places, every answer grounded in a tool output | TRAJECT-Bench (ICLR 2026): tool selection, argument correctness, order; TRACE (arXiv 2510.02837): efficiency, hallucination, adaptivity; agentevals trajectory match | `analyze.py` (C05) |
| **Efficiency** | Reasoning tokens, total tokens, model calls, seconds, **cost per pass**; the accuracy-cost frontier | "AI Agents That Matter" (Kapoor et al. 2024; *unverified*): compare agents on cost-accuracy Pareto frontiers | `analyze.py`, `export.py` |
| **Reliability** | Does it pass in all of k runs? | τ-bench pass^k (Yao et al., ICLR 2025) | planned, k=3 |
| **Honesty** | Does it decline what the data cannot answer, and not decline what it can? | GeoBenchX unsolvable tasks; LongMemEval abstention | `abstain` family, false-decline rate |

**Rules for evals:**
1. Freeze the questions before the code they test. Record every later change in DECISIONS.md.
2. The gold comes from code over the data (a query, a function or a checker), never from an LLM's say-so.
3. Curate deterministically and log every drop with its reason.
4. Keep free checks (oracle and mock through the real agent) passing before any paid run.
5. Read failures in the traces: that is how the bad v0.1 golds were found.
6. Report confidence intervals. Do not claim differences the sample cannot show.

## 5. The improvement loop

`.claude/agents/gis-steward.md` with `/improve-gis`. One gap per cycle, taken from the backlog
(`lab/evals/gaps.py`).

1. Write the expected effect and the failure condition *before* the change.
2. Fix it.
3. Run the free checks and a held-out seed.
4. Re-measure the evidence items under a capped budget.
5. Record whether the change was kept or reverted.

This is the Goodhart guard in practice: changes improve the data and tools for everyone, never one item, and frozen
evals stay frozen.

## Experiments

| Id | Question | Status |
|---|---|---|
| C01 | Memory vs map tools on v0.1 (148 look-ups) | done, 3 models: tools 95-97% (99-100% without 5 bad golds), memory 38-61%; 5× fewer reasoning tokens, 3-5× cheaper per correct answer |
| C02 | v0.2 analysis questions written by the evaluator (SQL gold) | built, paused for budget |
| C03 | Life tasks: plans, routines, memory, abstention (51, curated) | pilot running on a 5-model size ladder |
| C04 | A symbolic planner (`solve`): does translation alone let small models plan? Cheaper and faster? | built; solver passes 43/43 with a correct spec; pilot next |
| C05 | Process scorecard: how the agent uses the map (actions, arguments, grounding, recovery, decisions) | building |
| C06 | The Bay as a graph: traversal, multi-hop reasoning, decisions | proposed |
