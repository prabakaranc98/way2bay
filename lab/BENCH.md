# way2bay-Bench: a spatial-agent benchmark for one real place (specification, draft 2026-12-08)

*Not a replication of anything. Inspired by the shape of TourismQA (a fixed set of places, many checkable questions) and by
Spatial-RAG's point that spatial questions need both spatial constraints and semantic relevance (Yu et al. 2025,
arXiv:2502.18470; abstract read), and built from what way2bay already has: one metro's open data, personas with a
curiosity, checks done by code, and a ladder of agent systems. Small on purpose: a few hundred items, each one checkable.*

## What it measures

Six families, each a different job a person moving to the Bay gives an agent. Every item has a persona (or none, for plain
questions), a request in plain words, the limits it is graded by, and a checker that decides from the data.

| Family | The job | Ground truth | Size (draft) | Status |
|---|---|---|---|---|
| **QA** | look up a fact: which neighborhood, how far, how many, which is hillier | one answer, computed from the data | 148 | v0.1.1 (frozen v0.1 + gold fixes) |
| **Reasoning** | GIS analytics across layers: aggregate, compare, correlate, rank, join | a SQL query over the published tables | ~40 | next (the evaluator's v0.2 families) |
| **Decision** | choose under several objectives that trade off: where to live, where to meet | the **Pareto frontier** over the persona's objectives, computed from the data | ~30 | building now |
| **Experience** | plan a walk, a day, a routine; remember what was seen | constraints (walk minutes, kinds, order) checked per stop | 74 | life tasks (candidates) |
| **Fellowship** | coordinate people: meet halfway, fair to everyone, near what all of them like | per-person ride limits; fairness and efficiency as objectives (Pareto) | ~20 | meet tasks + the Pareto variant |
| **Discovery** | find what a person with a curiosity would value but could not name | real, within limits, new to them, not what retrieval returns; judged for curiosity and surprise | 25 | C08 pilot |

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
