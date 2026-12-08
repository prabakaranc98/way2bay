# C08 · Retrieval or discovery? A persona with a curiosity, and five setups

[← way2bay](../README.md) · [Lab](README.md) · [All results](RESULTS.md) · [Discovery study](DISCOVERY.md) <!-- nav -->

*Status: pilot, 2026-12-07. Tasks are candidates (owner review pending). Hypotheses below were written before any
full-run result was read (only a 2-task smoke run on one model had been seen). Results: [§8](#8-results).*

![The study: personas with a curiosity, compiled into tasks, answered by five arms, graded three ways](../docs/discovery_study.svg)

## 1. Problem statement

**Who.** A person in the Bay Area with a life of their own (a home station, weekly trips, tastes, how far they will walk
and ride) and a **curiosity**: a gap in what they know ("which buried creeks still show above ground?", "who decides
where a mural goes?").

**The gap.** They cannot name what would answer their curiosity. If they could, a search would do. Retrieval returns
what a request names; it cannot return what the person did not know to ask for.

**What we want from an agent.** *Discovery*: picks that are **real**, **within the person's limits**, **new to them**
(neither what they already know nor what a search for their request returns), and **explained** by a path they can
follow (ride to this station, walk this far).

**The question.** An agent with a map of the Bay can hand more or less of the work to symbols: none (its own memory), a
lookup (a search box), one hop at a time (graph tools), the whole search (a graph program an engine runs and checks),
or programs inside a hypothesize-test-revise loop. **Does handing more of the work to symbols turn retrieval into
discovery, for which kinds of request, at what cost, and does it change what the agent does, not just what it returns?**
That is the neurosymbolic hypothesis, stated for discovery.

**Why it matters beyond a toy.** The owner moves to San Francisco in January 2027; a newcomer's real problem is not
knowing what exists. The graph is real (GTFS riding minutes, 13.5k OpenStreetMap places), and every pick is checkable.

## 1b. Hypotheses, and how each one shaped the design

Written before the full runs (only a 2-task smoke run had been seen). Each hypothesis names the comparison that tests it,
the measure, and the one thing the design varies to isolate it. Status as of 2026-12-07 for all three models (Inkling's loop arm pending); 25 tasks per arm, so every status is provisional.

| | Hypothesis | Comparison | Measure | What the design varies to isolate it | Status (2026-12-07; three models, 25 tasks each) |
|---|---|---|---|---|---|
| H1 | Handing more of the search to symbols yields more discovery: memory < search < graph tools ≤ program | arms 1-4, same model | discovered picks per task; pass | only the toolset and one prompt paragraph | **Supported on Qwen and Inkling; suggestive on Nemotron** (its p = 0.02 does not survive the correction over 52 p-values; two same-setup repeats: program 14/25 vs dense 10/25 in both runs, p = 0.29). Qwen 0 · 2.1 · 3.3 · 3.7; Nemotron 0 · 2.0 · 1.7 (2.6 at 2× calls) · 3.0; Inkling 0.1 · 0 · 0.5 · 2.1 (re-scored with checker v2, 2026-12-08). Program > search on the same tasks (sign test Qwen p < 0.001, Nemotron p = 0.02) |
| H2 | Memory invents places and stays famous | arm 1 | invented share; long tail | no tools | **A different failure:** models run out of output deliberating (Qwen 25/25, Nemotron 24/25); with 4× tokens they answer but nothing passes (Nemotron 0/25) |
| H3 | Search stays near the stations the person named | arm 2 | lookup share; where it searched | the lookup set is what the box returns near named stations | **Not supported:** search looks elsewhere, often *outside* the request (Qwen 31% of calls, Inkling 43%) |
| H4 | Programs are cheaper per discovery than graph tools | arms 3 vs 4 | $ per discovered pick; calls | the same graph, as hop tools or one program | **Supported:** Qwen 5.3 vs 28.7 calls per task; Nemotron $0.00033 vs $0.00098 per discovery |
| H5 | The loop raises quality (judge), not quantity | arms 4 vs 5 | judge scores; discovered | only the loop paragraph | **Mixed:** fewer discoveries (Nemotron 3.4 → 2.6; Qwen 3.9 → 3.5); both judges score the loop's picks higher on curiosity for Nemotron |
| H6 | The judge agrees with the checker in direction | judge vs checker | surprise vs discovered count | the judge never sees known or lookup labels | **Not supported on the blind part.** r = 0.54 (Haiku) and 0.44 (DeepSeek) without memory, but 0.00 and −0.02 holding fixed the fit verdicts the judge is shown: the judge never sees known or lookup labels, and that is exactly where it does not agree (eval audit, 2026-12-08) |
| H7 | Structure narrows the gap between models | arms 2 vs 4 across models | spread of pass rates | same tasks and limits | **Supported:** search passes 15 · 14 · 0 (Qwen, Nemotron, Inkling); programs 22 · 20 · 12 |

**New, from the pilot (post hoc; to test, not yet tested):**
- **H8 · a loop needs a critic for the request, not only for the program.** The loop arm named hypotheses in 23 of 25
  traces, but its hypotheses were about kinds of place; on *meet* tasks it never reached from both people's stations
  (0 of 9), and only 8% of its programs excluded what the person already knows. The engine checks that a program is
  valid, not that it encodes the request. Test: add a hard check that the program's head matches the request (route
  for *way home*, reach from both for *meet*) and see whether the loop recovers.
- **H10 · programs serve the limits; words serve the curiosity.** The search box matches curiosity words in names
  ("creek", "mural"); the program language only knew kinds of place, and the judges rated search's picks closer to the
  curiosity. **Round 2 (Qwen):** `match` (a word filter over names and Wikidata descriptions) and a request check the
  engine enforces. The agents used `match` in 28-34% of programs (creek, mural, depot, slough, estuary) and stated the
  request in every call (16-21 warnings fired). Checker: program 3.9 → 3.3 discovered per task (matching narrows the
  pool), loop 3.5 → 3.5. Judge (DeepSeek, the four program arms together, blind, both orders): higher on every dimension
  (program curiosity 3.76 → 4.14, fit 3.42 → 3.91; loop curiosity 4.16 → 4.27, fit 3.27 → 3.69); per task, fit better on
  21 and worse on 9 for the program arm (sign test p = 0.04), curiosity 19 vs 9 (p = 0.09); loop curiosity unchanged.
  **Suggestive, not settled:** nothing survives a correction for the number of tests; needs repeats and the owner's
  judgments.
- **H9 · one-hop traversal is budget-bound.** Graph tools went from 13 to 17 passes when given twice the calls, at about
  the same cost per task; programs reached 20 with no extra budget. Test: equal-cost comparison across a range of limits.

**How the hypotheses shaped the prompts and tools.** One base prompt for all five arms (who they are, their curiosity,
the limits, what a good pick is, the JSON answer), plus one paragraph per arm that says only how to use its tools.
The loop paragraph is the only difference between arms 4 and 5. The search box ranks like a search engine (relevance,
then prominence, then distance) so that *lookup* means what a person would get. The judge is told the facts about each
pick but not the checker's labels, so H6 is a real test. Prompts: [§4b](#4b-the-prompts).

## 2. Definitions, from the field

| Term | Definition used here | Source (read level) |
|---|---|---|
| Lookup vs exploratory search | Lookup returns "discrete and well-structured objects"; learning and investigating need comparing and combining results. Our requests are exploratory by construction. | Marchionini 2006, CACM (**unverified**: wording from extracts; full text not opened) · Medlar et al. 2023, arXiv:2312.13695 (section) |
| Curiosity | "a form of cognitively induced deprivation that results from the perception of a gap in one's knowledge"; a gap = what one knows vs. what one wants to know. Persona = known places K + curiosity R. | Loewenstein 1994, Psych. Bulletin (sections) |
| Unexpected, serendipitous | Unexpected = recommendations outside what a primitive model returns (RS \ PM); serendipitous = unexpected *and* useful. Our PM = what the memory and search arms return for the same task and model. | Ge, Delgado-Battenfeld & Jannach 2010, RecSys (full) |
| Novel to an observer | Open-ended = novel and learnable *with respect to an observer*; "the choice of observer is a free parameter." Our observer is the persona. Learnable ≈ the path is checkable (station, walk). | Hughes et al. 2024, arXiv:2406.04268 (section 2) |
| Interesting | Unexpectedness and actionability, "in general, independent." Actionable here = reachable within the person's limits. | Silberschatz & Tuzhilin, KDD-95 companion (full); the 1996 TKDE paper not opened |
| Accuracy is a gate | The most accurate recommendations "are sometimes not the recommendations that are most useful." Real-and-fits gates every pick; it is not the outcome. | McNee, Riedl & Konstan 2006 (abstract) |

**Operational, per pick** (lab/evals/verify_discover.py): *invented* (not in the data) → *ambiguous* → *wrong kind* →
*off the request* (not within the walk of an allowed station) → *known* (their kinds within 10 min of home) → *lookup*
(what a search box returns for the literal request: each liked kind near each station they named, top 10) →
**discovered** (fits, neither known nor lookup). After the runs, **unexpected** (Ge) = fitting picks outside what the
same model's memory and search arms returned.

## 3. What the field knows, what it lists as open, what is only ours

- **Known:** retrieval accuracy is not usefulness (McNee 2006); serendipity = unexpected × useful (Ge 2010); LLM agents
  can traverse knowledge graphs hop by hop (Think-on-Graph, ICLR 2024) or plan relation paths first (Reasoning on Graphs,
  ICLR 2024); offloading computation to an interpreter helps (PAL, Program of Thoughts); generate-test-critique with a
  sound external verifier is the LLM-Modulo position (Kambhampati et al. 2024, arXiv:2402.01817).
- **Open (field):** "experimental studies of serendipity are very rare" (Ge 2010); exploratory search is defined
  "indirectly" and rarely contrasted with lookup (Medlar et al. 2023); LLM judges of novelty are unreliable (best LLM
  judge 53.3% vs 56.1% human–human agreement, Si et al. 2024; LLM serendipity scores correlate 0.215 with users, Kang et
  al. 2025).
- **Only ours (new to us, not to the field):** whether a small model can compile a persona's curiosity into a traversal
  program over a real city graph, and whether program structure, not just tool access, is what produces discovery.
- **Beyond a toy:** the owner moves to San Francisco in January 2027; a newcomer cannot name what they do not know
  exists. The graph is real (GTFS riding minutes, 13.5k OpenStreetMap places), and every pick is checkable.
- **Risk, flagged:** "discovery" can become a method looking for a problem if the program arm only wins on a metric we
  defined. That is why the judge is independent of the checker (it never sees *known* or *lookup*), why unexpectedness
  is also measured against the arms' own outputs, and why the owner's blind judgments on their own persona (p0) are the
  calibration.

## 4. Where the arms sit: how much is handed to symbols

All five arms share one base prompt and one answer format; they differ only in tools and the reasoning protocol
(lab/agents/baygeo/prompts.py). In Kautz's taxonomy (AI Magazine 2022, read) arms 2-5 are all *Neuro[Symbolic]*
(type 6: a symbolic engine as a subroutine of the neural system), so the taxonomy does not separate them; what varies
is **how much of the work goes to the symbolic subroutine**:

| Arm | Tools | What the symbols do | Closest prior work |
|---|---|---|---|
| 1 · memory | none | nothing (parametric only; Kautz type 1) | closed-book QA |
| 2 · search | `search_places` | one lookup per call, ranked like a search box | retrieval |
| 3 · graph tools | `graph_node`, `graph_neighbors`, `graph_route`, `graph_reach` | one hop per call; the model does the search | Think-on-Graph |
| 4 · program | `discover` | the whole search: route/reach, near, long tail, exclude, diversify | PAL / Program of Thoughts; Reasoning on Graphs |
| 5 · program loop | `discover` | the same, inside hypothesize → program → compare → expand or prune | Hypothesis Search (Wang et al., ICLR 2024); LLM-Modulo |

The engine (lab/discover.py) is the hard critic: an invalid program gets a typed error that says which step failed and
how to fix it.

## 4b. The prompts

The base, shared by every arm (`lab/agents/baygeo/prompts.py`, `DISCOVER_BASE`):

> You help one person discover places in the San Francisco Bay Area: places they would enjoy and would not have found by
> searching, that speak to what they keep wondering about. Read who they are, their curiosity, what they ask, and the
> limits they give (stations, riding and walking minutes, what they already know). Good picks are real places named
> exactly, fit the limits, are new to this person, differ from each other, and each comes with a reason this person can
> follow. Finish with the JSON answer object the request asks for, on its own line.

The one paragraph each arm adds:

| Arm | Added paragraph (abridged) |
|---|---|
| memory | Answer from your own knowledge of the Bay Area. Give your best picks even when unsure. |
| search | You have `search_places`, a place search box … Search, read the results, search again where useful, then choose. |
| graph tools | Work step by step: start at the stations the person names, find the stations the request allows (route or reach), follow `near` to places of the kinds they like, prune by the limits, then choose. |
| program | Translate the person into one program: the stations the request allows (route or reach), what they like (near), what they already know (exclude near home), what a search would already show them (long_tail), and variety (diversify). Run it, read the results and their paths, fix the program if it errs or returns too little or too much, then choose from what it returned. |
| program loop | Hypothesize two or three short hypotheses about what would answer the curiosity; test each as a program; compare, then expand the promising one and drop the weak ones; choose, saying which hypothesis each pick came from. |

A task, as the agent sees it, is the persona's own words (written by the persona designer agent), their curiosity, the
request, then the limits stated plainly ("if my words and these differ, these hold") and the answer format. One full
example is in [BAYGEOBENCH_DISCOVERY.md](data/BAYGEOBENCH_DISCOVERY.md).

## 5. Setup

| Layer | Module | What it does |
|---|---|---|
| Tools | `lab/discover.py` (MCP: `discover`, `search_places`) | the program engine and the search box, served by the way2bay MCP server to every agent |
| Personas | `lab/agents/evaluator/personas.py` | the evaluator agent (LangChain `create_agent` + MCP tools + structured output) writes people with a curiosity and three requests, and checks them with the tools; p0 from the owner's brief (public facts only) |
| Tasks | `lab/agents/evaluator/compile_discovery.py` | deterministic: stations allowed, known, lookup, discoverable pool, an existence-proof reference; drops what it cannot verify |
| Agents | `lab/agents/baygeo/` | the five arms (`discover-*`), same model per comparison |
| Checker | `lab/evals/verify_discover.py` | every pick's status; pass = ≥3 fit and ≥2 discovered (stated before runs) |
| Judge | `lab/agents/evaluator/judge.py`, `lab/evals/judge_discovery.py` | LLM-as-judge: curiosity, fit, surprise, explanation; blind, both orders, facts per pick, different model family |
| Analysis | `lab/evals/analyze_discovery.py`, `lab/evals/profile_personas.py` | the measures, by arm and situation; programs from the traces; the persona profile |
| Trace analyst | `lab/agents/evaluator/trace_analyst.py`, `lab/evals/trace_findings.py` | an agent reads the traces through local tools and reports process patterns with task ids as evidence |

**Personas and tasks:** 9 personas (DeepSeek V4.1 Flash), 25 tasks: 7 *way home* (route from a weekly place),
9 *outing* (reach within a ride limit), 9 *meet* (reach from two homes). Profile: [PERSONA_PROFILE.md](results/PERSONA_PROFILE.md).
A first batch was set aside because 7 of 9 curiosities copied the prompt's one example; the fix halved curiosity
word overlap (mean pairwise Jaccard 0.076 → 0.039).

**Models:** Qwen 4 35B-A3B, Nemotron 3.5 Lightning, Inkling 2 Mini (agents); DeepSeek V4.1 Flash (personas, judge,
trace analyst: a different family from every agent). Same limits per arm for every model; all calls through OpenRouter;
every paid call in the ledger (lab/results/ledger.jsonl, $5 cap for the whole Lab).

## 6. Hypotheses

See [§1b](#1b-hypotheses-and-how-each-one-shaped-the-design): H1-H7 stated before the full runs, H8-H9 new from the pilot.

**Limits are part of the design.** Main runs: 8,000 output tokens per model call; model calls 1 (memory), 12 (search),
14 (graph tools), 10 (program), 14 (loop). Both are run settings (`--max-tokens`, `--turns`), recorded in each run's
manifest; a run with other limits gets its own file. The arms that hit a limit were re-run with it raised (memory 4×
tokens, graph tools and search 2× calls) to check whether a conclusion depends on the budget.

## 7. Measures

Per (model, arm): pass rate with Wilson 95% interval; picks that fit, discovered and unexpected per task; status mix of
all picks; long-tail share and path-ok share of fitting picks; distinct stations; cost per task and per discovered pick;
output and reasoning tokens; seconds; tool calls. Per situation (way home, outing, meet). Judge: four 1-5 scales (mean of
both orders), best-in-both-orders counts, order agreement. Programs: per task, steps, operators, errors and repairs, and
whether each program encodes the person's kinds, walk limit, home exclusion and the right head (route for *way home*,
reach otherwise).

## 8. Results

*Pilot, 2026-12-07: 3 models × 5 arms × 25 tasks, limit re-runs on Nemotron, round 2 on Qwen. Every number regenerates
with `make disc-analyze figures`.* Full tables: [ANALYSIS_DISCOVERY.md](results/ANALYSIS_DISCOVERY.md) · every program:
[PROGRAMS_DISCOVERY.md](results/PROGRAMS_DISCOVERY.md) · personas: [PERSONA_PROFILE.md](results/PERSONA_PROFILE.md).

| discovered per task (passed of 25) | memory | search box | graph tools | graph program | program loop |
|---|---|---|---|---|---|
| Qwen 4 35B | 0 (0) | 2.2 (15) | 3.4 (20) | **3.9 (22)** | 3.5 (21) |
| Nemotron 3.5 Lightning | 0 (0) | 2.1 (14) | 1.8 (13); 2.8 (17) at 2× calls | **3.4 (20)** | 2.6 (19) |
| Inkling 2 Mini | 0.1 (0) | 0 (0) | 0.5 (3) | **2.2 (12)** | 2.1 (11) |

![How each setup splits the work](../docs/discovery_setups.svg)
![Where each setup looked](../docs/figures/discovery_traversal.svg)
![Why many calls find little](../docs/figures/discovery_calls.svg)
![Discovery as a process](../docs/figures/discovery_process.svg)
![The programs](../docs/figures/discovery_programs.svg)
![How good is the judging](../docs/figures/discovery_judging.svg)
![Verifiable vs judged](../docs/figures/discovery_standing.svg)
![Every dimension](../docs/figures/discovery_profile.svg)

**What the process shows.** The search box makes the model carry the request: it guesses which stations are on the way
(Qwen searched outside them on 31% of calls, Inkling 43%) and checks results in its head. Graph tools make it run the
search by hand: a third of the calls plan hops, and a small model runs out of calls. A program hands the whole search to
the engine: 80% of Qwen's program calls surface new places, and 98% of picks come from what the engine returned.

**What the trace analyst agent read** ([9 findings](results/TRACE_FINDINGS_DISCOVERY.md), each with task ids): memory
answers fluently from priors when given room, with the richest "why" prose of any arm for places that do not exist;
one-hop graph tools reason about the constraints correctly but pay a call per hop; iteration in the program arms retries
with a different vocabulary rather than testing hypotheses; invented names survive even in tool-grounded arms (the tool
constrains what is returned, not what the model writes); and the same few places recur across arms for a task, what
varies is their status.

**What the judging can and cannot tell us.** Haiku's single "best list" flips with order (same in both orders 14 of 50;
never the first list, 37% the last, chance 20%); DeepSeek is steadier (13 of 19). Scores averaged over both orders agree
within one point on 89% of surprise scores, and track the checker only through the fit verdicts they are shown (r 0.54 and 0.44 without memory; 0.00 and −0.02 holding fit fixed).
The judges prefer the search box's and the loop's picks on curiosity; the checker counts more discoveries for programs.

## 9. Limits

*The evaluators' own problems, and the tuning plan, are collected in [EVALUATORS.md](EVALUATORS.md).*

- 25 tasks per model and arm: intervals are wide; differences of a few tasks are not findings.
- *Lookup* is defined by our search box; a better search engine would move the line between lookup and discovered.
- *Known* is a proxy (their kinds within 10 minutes of home), not what a real person knows. Only the owner's own
  persona can be checked against a real person.
- The judge is uncalibrated: LLM judges of novelty agree with humans barely above chance in the literature. Its scores
  are reported apart from the checks, never combined with them, and never optimized.
- OpenStreetMap is the world: a real place missing from it counts as invented (the checker cannot tell the difference),
  which penalizes memory for the data's gaps. The trace analyst and GAPS.md are where such cases surface.
- Personas are LLM-written; structure (stations, kinds, limits) is checked, voice is not. CoMPosT's caricature concern
  applies; the homogeneity measure above is a light check, not their method.
- The rail graph is BART and Caltrain only (no Muni, VTA or buses).
- **Blinding leak:** the loop prompt asks each pick's reason to name its hypothesis ("From the creek hypothesis: …"),
  which identifies the loop's lists to the judges and to the owner's blind sheet. The other four arms are not identifiable
  by wording. Next time: strip hypothesis tags before judging.

## 10. Reproduce

```bash
make disc-check                               # free: recompile tasks, tests, oracle through the agent + MCP
make disc-personas ARGS="--personas 8"        # paid: the persona designer
make disc-run MODEL=qwen/qwen4-35b-a3b        # paid: five arms
make disc-judge MODEL=qwen/qwen4-35b-a3b      # paid: the judge, both orders
make disc-analyze                             # free: tables, programs, persona profile
make disc-traces                              # paid: the trace analyst agent
make figures diagrams
```

## 11. Sources

Read levels as recorded by the literature pass (2026-12-07, WebSearch/WebFetch; no Firecrawl). "Unverified" = not
opened or venue from memory.

- Ge, Delgado-Battenfeld, Jannach (2010). Beyond Accuracy: Evaluating Recommender Systems by Coverage and Serendipity. RecSys. doi:10.1145/1864708.1864761 — full.
- Hughes et al. (2024). Open-Endedness is Essential for Artificial Superhuman Intelligence. arXiv:2406.04268 — section 2 (venue unverified).
- Loewenstein (1994). The Psychology of Curiosity. Psychological Bulletin 116(1):75-98 — sections.
- Silberschatz, Tuzhilin (1995). On Subjective Measures of Interestingness in Knowledge Discovery. KDD-95 — full (the 1996 TKDE paper unverified).
- McNee, Riedl, Konstan (2006). Being Accurate is Not Enough. CHI EA. doi:10.1145/1125451.1125659 — abstract.
- Marchionini (2006). Exploratory search: from finding to understanding. CACM 49(4) — **unverified** (extracts only).
- Medlar, Kotkov, Głowacka (2023). Unexplored Frontiers: A Review of Empirical Studies of Exploratory Search. arXiv:2312.13695 — section.
- Kautz (2022). The Third AI Summer. AI Magazine 43(1). doi:10.1002/aaai.12036 — taxonomy section.
- Kambhampati et al. (2024). LLMs Can't Plan, But Can Help Planning in LLM-Modulo Frameworks. arXiv:2402.01817 — sections.
- Wang et al. (2023). Hypothesis Search: Inductive Reasoning with Language Models. arXiv:2309.05660 — abstract.
- Gao et al. (2023). PAL. arXiv:2211.10435; Chen et al. (2023). Program of Thoughts. arXiv:2211.12588 — abstracts.
- Chaudhuri et al. (2021). Neurosymbolic Programming. Foundations and Trends in PL 7(3) — abstract + §1.
- Sun et al. Think-on-Graph, arXiv:2307.07697; Luo et al. Reasoning on Graphs, arXiv:2310.01061 — abstracts.
- Edge et al. (2024). From Local to Global: A GraphRAG Approach. arXiv:2404.16130 — sections 3.2-3.3 (persona → task → question generation; LLM-judged comprehensiveness, diversity, empowerment).
- Zheng et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. arXiv:2306.05685 — abstract + §3 (position, verbosity, self-enhancement; swap both orders).
- Si, Yang, Hashimoto (2024). Can LLMs Generate Novel Research Ideas? arXiv:2409.04109 — §§2, 4.4, 7.
- Kang, Zhao, Chen (2025). Exploring the Potential of LLMs for Serendipity Evaluation in Recommender Systems. arXiv:2507.17290 — abstract.
- Panickssery, Bowman, Feng (2024). LLM Evaluators Recognize and Favor Their Own Generations. arXiv:2404.13076 — abstract.
- Cheng, Piccardi, Yang (2023). CoMPosT: Characterizing and Evaluating Caricature in LLM Simulations. arXiv:2310.11501 — sections.
- Quercia, Schifanella, Aiello (2014). The Shortest Path to Happiness. arXiv:1407.1031 — abstract.
