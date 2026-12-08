# Practices: what the field recommends, and where way2bay stands

[← way2bay](../README.md) · [Lab](README.md) · [All results](RESULTS.md) · [Discovery study](DISCOVERY.md) <!-- nav -->

*A checklist the development agents audit against (`.claude/agents/harness-reviewer.md`, `eval-auditor.md`,
`bench-curator.md`). Every practice comes from a page read on 2026-12-08 (fetched and quoted; the quotes are in the
session record). Status: **✓** we follow it · **◐** partly · **✗** not yet · **—** does not apply. The "next" column is a
candidate cycle for an agent, not a decision.*

**Sources read.**
- **[W]** Anthropic, *Building effective agents* (Dec 2024).
- **[T]** Anthropic, *Writing effective tools for agents* (Sep 2025).
- **[C]** Anthropic, *Effective context engineering for AI agents* (Sep 2025).
- **[LG]** LangGraph, *Workflows and agents*.
- **[LA]** LangChain, *Agents*.
- **[LM]** LangChain, *Middleware* and *Built-in middleware* (the second only partly read verbatim).
- **[LS]** LangChain, *Structured output*.
- **[AC]** LangChain Academy, *Introduction to LangGraph* (module titles only).
- **[SM]** LangSmith, *Evaluation* and *Evaluation concepts*.
- **[SA]** LangSmith, *Evaluate a complex agent*.
- **[AE]** agentevals README.
- **[D]** DSPy (current site): *Metrics*, *GEPA optimization*, *Expanding signatures*, *Metrics and evaluation*,
  *Choosing an optimizer*, *Signatures in depth*.

Not read: LangChain's testing page, LangGraph persistence and reducers, the Academy lessons themselves.

## 1. Choosing the system

| Practice | Source | way2bay now | Next |
|---|---|---|---|
| Use the simplest solution that works; add agentic complexity only when it measurably helps | W | ✓ the systems ladder (memory → retrieval → tools → programs → loop) measures exactly this | report each rung's gain over the previous with paired tests |
| Workflows for well-defined tasks, agents when the path is unpredictable | W, LG | ◐ programs are a workflow-like engine called by an agent; the loop is evaluator-optimizer | name each setup's pattern in BENCH.md |
| Evaluator-optimizer needs clear criteria and a loop until accepted | LG, W | ✓ the program loop with a request check (hard critic) | soft critic for curiosity (backlog) |
| Parallelization for confidence: run the same task several times | LG | ✓ repeats and pass^k (X6) | repeats for every headline claim |
| Stopping conditions (max iterations) | W, LA | ◐ v1: ModelCallLimitMiddleware(exit "end") cut 293 runs off after their last tool round, losing what they had gathered; ✓ harness v2 adds a final answer step with no tools at the limit (FinalAnswerMiddleware), also for the task author | v2 measured in X10 |

## 2. Harness: LangChain and LangGraph

| Practice | Source | way2bay now | Next |
|---|---|---|---|
| Structured output through `response_format`: ProviderStrategy where the provider supports it, else ToolStrategy, with retry on validation errors (a provider-enforced schema leaves no room for tool calls first: the task author returned empty batches in one call until it moved to ToolStrategy, 2026-12-08) | LS | ◐ judges and auditor use ToolStrategy; **the agents under test answer in free text parsed by `parse_answer`**, so `format`/`length` endings count as failures | a variant with `response_format` (ToolStrategy) as its own setup files; compare unparsed endings |
| Tool errors become messages the model can act on; retries inside, error handler outside | LM, T | ◐ the discovery engine returns `{error, fix}` with closest names; the geo tools say only "not found" (447 calls) and reject the ids their own outputs return (165 calls); errors returned as `{"error"}` data were not counted until 2026-12-08 (now flagged) | suggestions in "not found"; accept own ids |
| Model refusals come back as success unless refusal middleware is used | LM | ✓ checked 2026-12-08: no refusal-like replies in any trace | — |
| A tool call limit (per tool, `continue`) lets the model adapt instead of ending | LM | ✗ only model-call limits; graph tools and keyword search spent 21-36 calls | try a per-tool limit on the setups that loop |
| Test within call budgets | LM | ✓ limits are part of each setup; raised limits are separate variants (`~cN`, `~tNk`) | — |
| Long-term memory as a profile schema in a store, loaded when needed | AC (module 5), LA, C | ✗ persona facts are pasted into every request (the auditor's top complaint) | the task redesign: persona as a profile the agent reads |
| Trace every step; compare patterns on traces | LA, LG | ✓ own TraceMiddleware: every model and tool call with tokens, cost, reasoning; JSONL + Parquet | — |

| Reasoning tokens count against the output budget; cap them per model (`reasoning.max_tokens` or `effort`, support varies) | OpenRouter reasoning-tokens guide (read by the harness reviewer, 2026-12-08) | ✗ 192 items ran out of output tokens while reasoning, most of the memory baselines | a capped-reasoning variant after a 3-item check per model |
| Repeats and resumed runs must share one setup (prompt, tools, limits) | SM (versioned datasets and pinned experiments) | ✓ since 2026-12-08: `lab/evals/manifests.py` signatures; run.py refuses a resume under a changed setup; pass^k folds only same-setup runs | — |

## 3. Tools

| Practice | Source | way2bay now | Next |
|---|---|---|---|
| A few thoughtful tools for high-impact workflows; consolidate multi-step operations | T | ✓ the discovery engine is one consolidated tool; the per-hop graph tools are the counter-example (many calls, low coverage) | — |
| Avoid overlapping tools; if a human cannot tell which tool to use, neither can the agent | T, C | ◐ each setup gets one toolset, but `bespoke`+`atlas`+`solver` overlap | check tool-choice errors in traces of the combined setups |
| Namespace tool names | T | ◐ names are descriptive, not namespaced | test only if tool-choice errors show up |
| Descriptions as for a new hire; unambiguous parameter names; strict input schemas | T, W | ◐ schemas strict (`additionalProperties: false`); descriptions uneven | the harness reviewer scores each description |
| Limit response size with sensible defaults; say how to get more | T | ✓ results capped (10-15) with counts | add "narrow with ..." hints when capped |
| Return high-signal fields, not identifiers | T | ✓ names, kinds, stations, walks | — |
| Measure beyond accuracy: tool calls, tokens, runtime, tool errors | T | ✓ recorded per item; ◐ reported unevenly across families | one metrics module and a scoreboard for every family |
| Read transcripts; let an agent analyse them and propose tool changes | T | ✓ the trace analyst and the steward's gap backlog | — |

## 4. Tasks and datasets

| Practice | Source | way2bay now | Next |
|---|---|---|---|
| Eval tasks from real workflows with realistic data, not sandbox toys | T | ✗ audit: need 2.0-3.2, voice 1.9-2.3 of 5; QA template similarity 1.00 | the task redesign (below) |
| Multi-step tasks, often many tool calls | T | ✓ life, discovery, decision tasks; ✗ QA is mostly single look-ups | — |
| Verifiable outcomes; verifiers that do not reject correct answers on format | T, SM | ✓ code checkers with lenient name resolution; ◐ free-text answers fail on format | structured output variant (above) |
| Do not over-specify the strategy in the task | T | ◐ checkers check outcomes, but life tasks spell out formulas in the request | definitions move to the task's assumptions, stated once |
| Start with curated examples covering common and edge cases; synthetic only as variants of good seeds | SM | ◐ synthetic from persona designers; no seeds from real people's questions | seed writers with real questions people ask about the Bay (owner's choice of source) |
| Turn failures seen once into regression tests | SM | ✓ gap backlog and flags | — |
| Separate datasets per evaluation type; version them; pin versions | SM | ✓ families as files; candidates → frozen versions | — |
| Each example in exactly one split; keep a test set nothing was tuned on | SM, D, T | ✗ BENCH.md promises dev/test, no item has a split yet | assign splits by persona (seeded) before any prompt tuning |
| Smallest set of high-signal tokens; just-in-time context | C | ✗ requests carry 200-300 words of persona each | profile loaded on demand |

## 5. Evaluators and statistics

| Practice | Source | way2bay now | Next |
|---|---|---|---|
| Code evaluators where possible | SM | ✓ every family has a checker | `selfcheck.py`: references pass, wrong answers fail |
| LLM judges need careful review and prompt tuning; few-shot graded examples help | SM | ◐ bias controls (blind, both orders, different family); ✗ no few-shot, no calibration | EVALUATORS.md plan: owner's blind ratings on p0 as the few-shot and the calibration set |
| Pairwise when absolute scoring is hard | SM | ◐ listwise blind comparison | pairwise for the top two setups |
| Human review first for subjective dimensions | SM | ✗ pending (owner on p0) | — |
| Evaluate final response, single step and trajectory separately; partial credit for trajectories | SA, AE | ◐ final answers by checkers; trajectories by coverage, calls, provenance; superset match on v0.1 only | trajectory match against reference programs (decision tasks have one) |
| Metric = a function scoring one prediction in [0, 1], with feedback text when optimising | D | ◐ checkers return pass and per-check notes | expose a 0-1 score + feedback per item for a later GEPA run |
| Baseline before optimising; compare against it on the same metric | D | ✓ memory and search baselines | — |
| Small eval sets: prefer instruction optimisation over demo tuning; keep a separate validation set | D | — no optimisation yet | when prompts are optimised, GEPA on dev, reported on test |

## The task redesign this points to

Four practices meet in one change:
- tasks from real workflows [T];
- the smallest set of high-signal tokens [C];
- a profile kept as memory [AC];
- definitions out of the request [T].

A task becomes three parts:
- **The request:** what the person types, short, in their words.
- **The profile:** home, rhythm, tastes, limits, what they already know. The agent can read it, as an assistant reads a
  user's saved profile; it is not pasted into every request.
- **The assumptions:** the house rules the checker uses (walking minutes, timetable), stated once per family and shown
  to agents as reference, not as part of the question.

The writers (persona designer, decision and analytics writers) then aim at the uncovered dimensions in
[TASK_AUDIT.md](results/TASK_AUDIT.md), and the auditor gates the result.
