# way2bay

**A map of the San Francisco Bay Area built by stacking open GIS data, and a workbench of tools and a harness for testing
what AI agents can discover in it.**

[The map](https://pracha.me/way2bay/) · [Tools for agents (MCP)](https://pracha.me/way2bay/site/mcp/) ·
[The Bay as a graph](https://pracha.me/way2bay/site/graph/) · [Discovery replay](https://pracha.me/way2bay/site/discovery/) · [The Lab](https://pracha.me/way2bay/lab/) ·
[Discovery study](lab/DISCOVERY.md) · [All results](lab/RESULTS.md)

I started way2bay by stacking GIS data to explore San Francisco and the Bay and find interesting places in and around
them. It is what I do with any big city: build a mental model of where things are, and of how to explore them.

way2bay has since become a workbench for building and experimenting with agents, around one question: **what can an
agent discover when it is given the map, and how is discovery different from retrieval?** To ask it, I built a system
around the map: an MCP server with 17 tools, a harness of agents and evaluations, and a set of experiments with three
open models (Qwen, Inkling and Nemotron). The data, more than 15 layers, is published as a web page to explore, and the
whole stack can also run locally, so a model can do its work against it.

The experiments test whether a model can explore and discover as a search, as a walk on a graph, as a program, or as a
continuous loop of programs, judged by code and by LLM judges. One number from the persona-based evaluation: **given the
map as graph programs, Qwen found 3.9 new places per request, against 2.2 with a search box and none from memory.**

| | What it is | For whom | Where |
|---|---|---|---|
| **A map** | a field guide in the browser: 17 lenses, tours, a personal "My Bay", the rail network as a graph | people moving here | [the map](https://pracha.me/way2bay/) · [what it does](#the-map-what-it-does) |
| **Tools and a harness for agents** | the same data as 17 read-only tools over MCP: map look-ups, SQL, a constraint planner, graph traversal, a search box, and `discover`, a small language of graph programs | any AI agent: Claude, Cursor, your own | [the tool server](https://pracha.me/way2bay/site/mcp/) · [how it runs](#the-site-as-an-mcp-server) |
| **A lab** | LangChain agents, benchmarks with deterministic checks, a trace of every call, and studies of how agents look up, plan and discover | researchers, and the owner deciding where to live | [lab/README.md](lab/README.md) · [results](#results-at-a-glance) |

### What we built, and what we learned

- **Data, built and checked.** Census, DataSF, OpenStreetMap, Wikidata, four transit timetables, ground hazards and AI-company
  funding, joined and tested into one data contract (13.5k places, 79 stations, 169 rail links). [DATA_CARD.md](DATA_CARD.md) ·
  [the agents' guide, llms.txt](site/llms.txt) · [data quality](lab/results/DATA_QUALITY.md)
- **A tool server any agent can run** from the website as one file (`uv run`), or locally with the map and a data API in one
  process. [How it runs](#the-site-as-an-mcp-server) · [run it locally](#run-the-whole-stack-locally-map-data-mcp-and-rest-in-one-server)
- **Two agents.** *baygeo*, the agent under test, in 12 setups (a system prompt and a tool set each); *evaluator*, which writes
  tasks and personas, judges answers blind, and reads traces. [lab/README.md](lab/README.md)
- **Three benchmarks**, every answer checked by code: look-ups (148 questions), life tasks (plans, routines, decisions; 74),
  and discovery (25 requests from personas with a curiosity). [EVAL.md](EVAL.md) · [lab/METHOD.md](lab/METHOD.md)
- **way2bay-Bench**, the benchmark taking shape: six families (QA, Analytics, Decision with Pareto frontiers, Experience,
  Fellowship, Discovery), 23,360 places, 269 items so far, every metric defined, a systems ladder from memory to graph
  programs, and a backlog. [lab/BENCH.md](lab/BENCH.md) · [stats](lab/results/BENCH_STATS.md)
- **Eight studies** (C01-C08), from "can tools fix memory?" to "can graph programs discover what a person didn't know to ask
  for?". [lab/RESULTS.md](lab/RESULTS.md) · [lab/DISCOVERY.md](lab/DISCOVERY.md) · [decisions](DECISIONS.md)
- **A self-improving loop.** A Claude Code steward mines the traces for data gaps, fixes one, and re-measures.
  [The steward](#a-self-improving-gis-loop-claude-code) · [the gap list](lab/results/GAPS.md)

**Contents:** [Results at a glance](#results-at-a-glance) · [Discovery](#discovery-retrieval-or-discovery) ·
[Earlier studies](#earlier-studies-look-ups-plans-and-the-graph) · [How it works](#how-it-works) · [Run it](#run-it) ·
[Data](#data) · [Known gaps](#known-gaps) · [Layout](#layout)

## Results at a glance

Three questions, one real place (the San Francisco Bay Area), three open models, deterministic checks and full traces.

| Can an agent... | From its own memory | With the best setup | What made the difference |
|---|---|---|---|
| **look up** a fact about the Bay? (148 checkable questions) | 39-64% right | **98-99%** with the 8 map tools | grounded tools; 5-6× fewer output tokens |
| **plan** a day, a routine, a move? (51 life tasks) | 0-16% | **98%** (Qwen 4 35B) with a symbolic planner | the planner does the search: $0.00043 instead of $0.0011 per pass |
| **discover** what a person didn't know to ask for? (25 persona tasks) | 0 places | **3.7 new places** per request (Qwen) with graph programs, 22/25 requests passed | the engine does the search: 5 calls instead of 22 with a search box |
| **analyse** the Bay across layers? (35 GIS analytics tasks) | 31% (Nemotron) | **74%** with SQL over every table | joins across tables: the bespoke map tools alone got 26% |
| **decide** under trade-offs? (22 Pareto tasks) | 0-5% | **82%** (Qwen, graph program with Pareto: 18/22, 7 calls a task) | the engine measures every option; retrieval reaches 32-41% with up to 37 calls; luck alone passes about 2.5 of the 15 one-choice tasks |
| **coordinate two people** with different homes and tastes? (32 fellowship tasks) | 6% | **69%** (Nemotron, a people-aware graph program: 22/32) | stating every person in the program; every setup sat at 25% before, and listing the fair options went from 1 to 10 of 16 |

### Family by family

<p align="center"><img src="docs/figures/capability_map.svg" alt="Dumbbell chart, mean over each family's skills of the best pass rate from memory alone vs with tools: look-ups 68% to 100%; look-ups in a person's words 60% to 98%; plans 16% to 96%; the Bay as a graph 0% to 96%; decisions 5% to 60%; decisions realistic 5% to 45%; fellowship 6% to 28%; GIS analytics 38% to 91%; discovery 0% to 91%; discovery realistic to 57%" width="100%"></p>

*Each family's line is the mean over its skills of the best setup per skill (any model), an optimistic summary. Memory
was not run on the realistic discovery tasks (it scored 0% on the original ones). Every skill, with the setup that
reached it, is in [CAPABILITIES.md](lab/results/CAPABILITIES.md).*

- **Solved with tools:** look-ups (98-100% per skill, also when asked in a person's words: 144 vs 146 of 147), plans and
  routines, and the Bay as a graph.
- **Solved only with the right tool:**
  - GIS analytics: SQL over every table 74%; the bespoke map tools 26%, below memory's 31%.
  - Discovery: graph programs 76-88%.
- **Hard, and solved by stating the whole problem to an engine:**
  - Decisions under trade-offs: a graph program with Pareto passes 18 of 22 (Qwen). Retrieval and graph tools reach 7-11
    with up to 37 calls.
  - Fellowship: every setup sat at 25%. A people-aware program prompt lifts Nemotron to 22 of 32 (McNemar p = 0.0005).
    On the held-out split it goes from 2 to 8 of 12, and listing the fair options from 1 to 10 of 16.
- **One skill where tools hurt:** saying "the data cannot answer". Memory abstains on 8 of 8; with tools, the best setup
  does on 6 of 8, because tools tempt agents to answer anyway.

### Key takeaways (2026-12-08)

1. **Tools turn guessing into answers for look-ups and plans.**
   - 148 checkable questions: 39-64% right from memory, 98-99% with the map tools.
   - Life plans: 0-16% from memory, 98% (Qwen) with a symbolic planner.
2. **For discovery, structure beats retrieval, because of where it looks.**
   - Graph programs pass 19-22 of 25 requests and find 3.0-3.7 new places per request in 3-5 calls.
   - Plain retrieval passes 11-15 of 25 and finds about 2 new places in 7-23 calls.
   - One search with the request's words returns places that fit the request 8-12% of the time. The same hybrid search
     run near every station the request allows returns places that fit 100% of the time.
   - Retrieval does not lack meaning; it lacks the region and the limits.
3. **The retrieval pattern matters more than the retriever.**
   - Keyword, BM25, dense and hybrid search all land at 11-15 of 25.
   - Stating the region (Spatial-RAG-style, 16-18) or checking each candidate against the limits (agentic RAG, 17-18)
     closes most of the gap to programs.
4. **Small models need structure most.** Inkling 2 Mini passes 0/25 with the search box and 2/25 with hybrid search (it
   loops until it runs out of calls), but 12/25 with a graph program.
5. **Trade-off decisions need an engine that measures every option.**
   - A graph program with Pareto passes 18 of 22 (Qwen), in 7 calls.
   - Retrieval and graph tools reach 7-11, with up to 37 calls; luck alone gives about 2.5 of the 15 one-choice tasks.
   - The process judge finds many of hybrid search's passes lucky.
6. **Realistic tasks expose the agents.**
   - We kept the same checker and moved the person's profile into context, with the request in their own words. Nemotron's
     program dropped from 19 to 8 of 25.
   - The agents follow the words and ignore the profile. The old spec-sheet tasks had handed them the constraints.
7. **The harness matters as much as the setup.**
   - A final answer step at the call limit plus plain working rules (harness v2) brings the program back to 15 and agentic
     RAG from 1 to 12.
   - On the original tasks, v2 lifts dense search from 14 to 18.
8. **Measure the measurer.** Our own audit overturned three claims:
   - The repeats compared two versions of the program. Same-setup repeats: 14 vs 10 of 25, p = 0.29, not significant.
   - Nemotron's p = 0.02 results do not survive 52 tests.
   - The LLM judges agree with the checker only through the verdicts they are shown.

   The checker was tightened (a generic name no longer passes) and everything was re-scored.
9. **Every family has its own right tool.**
   - Analytics needs SQL over every table: 26 of 35, against 9 with the map tools.
   - Fellowship, two people's homes, tastes and limits at once, needed the program told how to state every person:
     from 8 to 22 of 32. The engine could always do it; the prompt had not shown how.
   - Look-ups do not care how they are asked.
10. **Judges: cheap, current, still uncalibrated.**
   - A nine-model panel picked GPT-6 Luna for the task audit and Solar Pro 4 for the process ($0.0003 a run).
   - TypeSafe's Jev scores rubrics with a confidence for $0.0001, but reads long trajectories weakly.
   - The owner's blind ratings decide.

<p align="center"><img src="docs/figures/systems_ladder.svg" alt="Dot plot: share of 25 discovery requests passed by setup and model. Memory 0% for all; retrieval (keyword, BM25, dense, hybrid) 44-60% for Qwen and Nemotron and near 0% for Inkling; knowledge-graph RAG 48-72%; Spatial-RAG-style and agentic RAG 64-72%; graph tools 48-80%; graph program 76-88% (Inkling 48%); program loop 76-80%" width="100%"></p>
<p align="center"><img src="docs/figures/realism.svg" alt="Nemotron, discovery pass rate on original tasks, realistic tasks with harness v1, and realistic tasks with harness v2: graph program 76% to 32% to 60%; agentic RAG 67% to 6% to 48%; Spatial-RAG-style 64% to 28% to 48%; dense search 56% to 16% to 30%" width="100%"></p>

**How the setups differ, in one line each** (full table and every number in [LADDER.md](lab/results/LADDER.md)):

| Setup | How it finds places | Who keeps the region and the limits |
|---|---|---|
| keyword search | the map's search box: words and kinds near one place, ranked by fame | the agent, one place at a time |
| BM25 · dense · hybrid (semantic search) | words and meaning matched against a written description of every place | the agent, one place at a time |
| knowledge-graph RAG | link words to places, then expand along rides and walks in the Bay graph | a radius around one station |
| Spatial-RAG-style | the agent states the region; relevance and distance are ranked inside it | the tool (region), the agent (limits) |
| agentic RAG | break the request into parts, retrieve per part, check each candidate's facts, revise | the agent, candidate by candidate |
| graph tools | walk the graph one hop per call | the agent, hop by hop |
| graph program | write the whole request once; the engine checks every station | the engine, everywhere at once |
| program loop | programs as hypotheses: run, critique, expand or prune | the engine, plus the agent's critique |

**Open datasets:**
- [way2bay-bench](https://huggingface.co/datasets/prabakaranchandran/way2bay-bench): 520 tasks over six families.
- [way2bay-agent-traces](https://huggingface.co/datasets/prabakaranchandran/way2bay-agent-traces): 4,922 agent runs, for
  distillation and process supervision.
- All results are development results.

**Every measure:** [scoreboard](lab/results/SCOREBOARD.md) · [task audit](lab/results/TASK_AUDIT.md) ·
[process](lab/results/PROCESS_EVAL.md) · [format](lab/results/FORMAT_COMPARE.md) · [judges](lab/results/JUDGE_PANEL.md) ·
[trace health](lab/results/TRACE_HEALTH.md) · [experiments](lab/results/EXPERIMENTS.md).

<p align="center"><a href="https://pracha.me/way2bay/site/discovery/?task=disc-p0-way_home"><img src="docs/figures/replay/p0-way_home.png" alt="One request, two setups, on the map: a persona's way home from Stanford, curious about buried creeks; the graph program's picks (4 of 5 discovered) and the program loop's (3 of 5), with each judge's scores and critique" width="100%"></a></p>
<p align="center"><i>One persona request, answered by a graph program and by a program loop, with the checker's verdict and both judges' critiques.
<a href="https://pracha.me/way2bay/site/discovery/">Replay any request</a> · <a href="docs/figures/replay/p0-meet.png">another card</a></i></p>

<p align="center"><img src="docs/figures/program_vs_loop_meet.svg" alt="Program vs program loop on one request: the program is a funnel that narrows from 26 stations to 12 places, 4 of 4 picks discovered; the loop is a tree of hypotheses, each starting from one station, mostly unfiltered, 3 of 5 picks discovered" width="100%"></p>

| Go to | What it is |
|---|---|
| [pracha.me/way2bay](https://pracha.me/way2bay/) | the map |
| [the graph page](https://pracha.me/way2bay/site/graph/) | the Bay as a graph: what you can reach, by rail and on foot |
| [the discovery replay](https://pracha.me/way2bay/site/discovery/) | watch agents discover, step by step on the map, setup against setup |
| [the MCP server](https://pracha.me/way2bay/site/mcp/) | the tools, for any agent: `uv run https://pracha.me/way2bay/site/mcp/way2bay_mcp.py` |
| [the Lab page](https://pracha.me/way2bay/lab/) · [lab/README.md](lab/README.md) | benchmarks, results, and how the code is laid out |
| [lab/DISCOVERY.md](lab/DISCOVERY.md) · [lab/RESULTS.md](lab/RESULTS.md) | the studies: discovery (C08); retrieval, plans, the solver and the graph (C01-C07) |
| [way2bay-bench](https://huggingface.co/datasets/prabakaranchandran/way2bay-bench) · [way2bay-agent-traces](https://huggingface.co/datasets/prabakaranchandran/way2bay-agent-traces) | the tasks and every agent run, on Hugging Face |

### This sprint: how the work is set up (2026-12-07 → 2026-12-08)

<p align="center"><img src="docs/lab_loop.svg" alt="The Lab loop: personas become tasks through writer agents and code checks, a task audit gates them; registered experiments run agents whose every call is traced; checkers score outcomes and code plus a blind judge score the process; one scoreboard; traces feed an explorer and datasets; development agents improve the tasks" width="100%"></p>

**Tasks.**
- Six families, 531 tasks: look-ups, GIS analytics, plans and the Bay as a graph, decisions, fellowship, discovery.
- Each family has a realistic version: a short request in the person's words, with their profile and priorities in the
  agent's context and the house rules stated once.
- Writer agents produce the text; code checks every fact; an auditor rates realism and coverage and gates a bench before
  agents run on it ([task audit](lab/results/TASK_AUDIT.md), [benchmark spec](lab/BENCH.md)).

**Experiments.**
- A registry of experiments X1-X14, each with its question, hypothesis, source and cap ([plan](lab/experiments/plan.json)).
- A runner that prices cells from past costs and runs only what is missing, with models in parallel.
- Gates stop a model that never answers. Budget checks run before every cell, a watchdog kills runs that hang, and a run
  never mixes two setups ([status](lab/results/EXPERIMENTS.md)).

**Harness.**
- Agents use LangChain `create_agent` with tools from the MCP server.
- Harness v2 adds a final answer step at the call limit and plain working rules. This is the single biggest fix for
  realistic tasks.

**Evaluation.**
- Every metric is defined once ([scoreboard](lab/results/SCOREBOARD.md): pass over the items run, pass^k from same-setup
  repeats, endings, calls, tokens, cost per pass).
- A [self-check](lab/results/HARNESS_CHECK.md) of every checker, and process evaluation by code and a blind judge
  ([process](lab/results/PROCESS_EVAL.md)).
- Judges chosen by a [nine-model panel](lab/results/JUDGE_PANEL.md): GPT-6 Luna audits, Solar Pro 4 judges the process,
  TypeSafe's Jev is a cheap typed second rater.
- Our own [eval audit](DECISIONS.md) corrected the claims it overturned.

**Calibration, ready when the owner is.**
- `make calibration-page` builds a blind rating page with the 40 items every judge rated (local only).
- `make calibrate` ranks every judge against the owner's ratings.

**Observability.**
- Every model and tool call is traced: tokens, cost, reasoning, outputs.
- [Trace health](lab/results/TRACE_HEALTH.md) checks the traces themselves.
- A local trace explorer (`make traces lab-serve`, then `/lab/trace_explorer/`) shows any item step by step, with two
  setups side by side.

**Open data.**
- [way2bay-bench](https://huggingface.co/datasets/prabakaranchandran/way2bay-bench): 520 tasks.
- [way2bay-agent-traces](https://huggingface.co/datasets/prabakaranchandran/way2bay-agent-traces): 4,922 runs, in chat
  format with outcomes.

**Development agents** (`.claude/agents/`, started by skills). Each runs one measured cycle at a time and audits
against [the field's practices](lab/PRACTICES.md), read from Anthropic's guides, LangChain, LangGraph, LangSmith,
LangChain Academy, agentevals and DSPy:

| Skill | Agent | What it works on |
|---|---|---|
| `/improve-gis` | GIS steward | the map |
| `/review-harness` | harness reviewer | the agent harness |
| `/audit-evals` | eval auditor | the evals |
| `/improve-tasks` | bench curator | the tasks |
| `/run-experiments` | experiment steward | experiments |
| `/refresh-reports` | report steward | the write-ups |

**What it cost.** About $9.15 of the $10 OpenRouter budget over the whole project, plus about $0.10 of Jev. Every paid
call is in the [ledger](lab/results/ledger.jsonl).

**Next.**
- The owner's blind ratings: they calibrate the judges and the gate.
- Fellowship on new persona pairs, as a clean held-out check of the people-aware program.
- The realistic formats on more models.
- Discovery's open questions in [DISCOVERY_NEXT.md](lab/DISCOVERY_NEXT.md).

## Discovery: retrieval or discovery?

*Study C08, pilot 2026-12-07: 3 models × 5 setups × 25 tasks, plus a second round. Full write-up: [lab/DISCOVERY.md](lab/DISCOVERY.md).*

<p align="center"><a href="https://pracha.me/way2bay/site/discovery/"><img src="docs/figures/discovery_replay.gif" alt="Discovery replay on the map: the same request answered by a graph program and by a program loop, step by step: stations touched, places shown (green: worth discovering), and the final picks labelled on the map" width="100%"></a></p>
<p align="center"><b><a href="https://pracha.me/way2bay/site/discovery/">Open the interactive replay</a></b>: any of the 25 requests, any two setups, any model, step by step on the map.</p>
<p align="center">Share cards (the picks, the checker's verdict and the judges' critiques): <a href="docs/figures/replay/p0-way_home.png">the way home</a> ·
<a href="docs/figures/replay/p0-meet.png">meeting a friend</a> (<a href="docs/figures/replay/p0-meet.gif">replay</a>). Recorded by <code>make replay</code>.</p>

### The problem

A person with a life of their own (home station, weekly trips, tastes, how far they walk) and a
**curiosity**, a gap in what they know ("which buried creeks still show above ground?"). They cannot name what would
answer it, so a search for their request cannot either. **Discovery** = picks that are real, within their limits, new to
them (neither what they already know nor what a search for their request returns), and explained by a path.

### The setup

Personas are written by the evaluator agent (p0 from the owner's brief) and compiled into 25 checkable
tasks: the way home from a weekly place, a free afternoon within a ride, meeting a friend halfway. The same model answers
each task five ways. They share one base prompt and answer format and differ only in how much of the work is handed to
symbols:

<p align="center"><img src="docs/discovery_setups.svg" alt="How each setup splits the work: memory recalls and checks in its head; the search box matches words near one place while the model guesses where to look and checks results; graph tools take one hop per call while the model keeps the frontier; a graph program states the whole request and the engine returns every place that fits; the program loop tests one program per hypothesis" width="100%"></p>

### Results

Discovered places per task, and tasks passed of 25 (pass = 3+ picks fit and 2+ are discovered, stated before
the runs):

| | memory | search box | graph tools | **graph program** | program loop |
|---|---|---|---|---|---|
| Qwen 4 35B | 0 (0) | 2.1 (15) | 3.3 (20) | **3.7 (22)** | 3.2 (20) |
| Nemotron 3.5 Lightning | 0 (0) | 2.0 (13) | 1.7 (12); 2.6 (16) with 2× calls | **3.0 (19)** | 2.4 (19) |
| Inkling 2 Mini | 0.1 (0) | 0 (0) | 0.5 (3) | **2.1 (12)** | 2.0 (11) |
| calls per task (Qwen) | 0 | 21.8 | 28.7 | **5.3** | 6.1 |

*Re-scored 2026-12-08 with the stricter checker (a generic or chain name no longer counts as a discovery): about one pass
less per setup. Every retrieval rung, Spatial-RAG-style and agentic RAG are in [LADDER.md](lab/results/LADDER.md).*

Program vs search on the same tasks (sign test on discovered places): Qwen p < 0.001 and Inkling p < 0.001 hold after a
Bonferroni correction over all 52 paired p-values (p < 0.00096); Nemotron p = 0.02 vs search and vs graph tools is
**suggestive only**. Repeats (Nemotron, two runs of the same setup): the program passes 14/25 in both, dense search 10/25,
not a significant difference (McNemar p = 0.29); one run's ranking is not yet a reliable one (eval audit, 2026-12-08).

- **The program arm discovers the most, with the fewest calls,** on all three models.
- **Structure matters most for the small model.** Inkling cannot discover with a search box (0 of 25) or graph tools (3);
  with programs it passes half the tasks.
- **Memory never passes.** Models deliberate until the output budget runs out; with 4× the tokens they answer, but almost
  nothing they name fits.

### Where each setup looked

One request (the owner's persona, the way home from Stanford), on the rail graph:

<p align="center"><img src="docs/figures/discovery_traversal.svg" alt="Where each setup looked: the search box touched stations south of Palo Alto, the wrong way home, and all five picks fall outside the request; graph tools and the loop stay mostly on the route; the program touches exactly the stations on the way home and four of five picks are discovered" width="100%"></p>
<p align="center"><img src="docs/figures/discovery_one_task.svg" alt="One request, five processes: the calls each setup made and its picks by the checker's status" width="100%"></p>

### How a graph program works, step by step

The agent's own program for that request, run one step at a time: the way
home gives 14 stations; places of the kinds the person likes within their walk, 83; without famous places, 80; without
what they know around home, 62; the agent narrows to 15 and picks 5, 4 of them discovered.

<p align="center"><img src="docs/figures/discovery_program_steps.svg" alt="How a graph program works, step by step: route gives 14 stations on the way home; near gives 83 places of the liked kinds within the walk; long tail 80; exclude around home 62; the agent narrows to 15; 4 of 5 picks discovered" width="100%"></p>

### Two examples

Qwen 4 35B; more in [EXAMPLES_DISCOVERY.md](lab/results/EXAMPLES_DISCOVERY.md).

- *The owner's persona, on the way home from Stanford, curious which buried creeks still show.* The search box made 21
  searches and none of its 5 picks fit: two museums (not a kind they like), three places outside the way home. The
  program `route(Palo Alto → 24th St Mission) | near(community gardens, historic; ≤12 min) | long_tail | exclude(near home)`
  found Morse's Corners (ride 16 min to San Mateo, walk 3), Historic El Camino Real (Colma), Tanforan Memorial
  (San Bruno) and Geneva Community Garden (Balboa Park): 4 of 5 discovered.
- *p6, meeting a friend across the bay for "something green, then a view".* The search box made 46 searches and gave no
  answer; the program found Grove Shafter Park, the 43rd and 44th Street Community Garden, Webb Block, the Ohlone Greenway
  and Fox Square, each a few stops and a short walk away: 5 of 5 discovered.

### Question by question

All 25 requests, five setups, three models. Outings are the easiest request for every setup.
The way home is the hardest for the search box (0.9 discovered per task, against 1.9 on outings: it must guess which
stations lie on the way), for graph tools and for programs (2.1 against 3.6); for the loop, meeting a friend is the
hardest (2.3), the request where it drops the friend's station.
Every question with its full text and results: [QUESTIONS_DISCOVERY.md](lab/results/QUESTIONS_DISCOVERY.md).

<p align="center"><img src="docs/figures/discovery_questions.svg" alt="Question by question: discovered picks for each of the 25 requests, per setup and model; memory answers none; programs are darkest; way-home rows are lightest, especially for search" width="100%"></p>

### Why many calls find little

Every tool call, classified from the traces:

<p align="center"><img src="docs/figures/discovery_calls.svg" alt="What each tool call achieved: for Qwen, 24% of search calls found a new place and 31% looked outside the request; graph tools spent 36% of calls planning hops; 80% of program calls found new places" width="100%"></p>

- **The search box makes the model carry the request.** It must guess which stations are on the way, which words to use,
  and check every result in its head. Qwen searched outside the request's stations on 31% of its calls (Inkling 43%,
  including stations south of Palo Alto on the way *home* from Palo Alto), and 40% of its calls found nothing new.
- **Graph tools make the model run the search by hand.** One hop per call, the frontier kept in context: a third of the
  calls go to planning (route, reach, node lookups), and a small model runs out of calls before it finishes (Inkling 21 of 25).
- **A program hands the whole search to the engine.** The model states where (route or reach), what (near: kinds and
  walk), minus what they know (exclude), minus what is famous (long tail), and spread (diversify); the engine returns every
  place that fits, with its path. 80% of Qwen's program calls found new places, and 98% of its picks come from what the
  engine returned.

### Discovery as a process, and the programs themselves


<p align="center"><img src="docs/figures/discovery_process.svg" alt="Discovery as a process: discoverable places the agent has been shown after each tool call; programs reach their plateau in a few calls, search and graph tools climb slowly" width="100%"></p>
<p align="center"><img src="docs/figures/discovery_programs.svg" alt="The graph programs the agents wrote: the program arm writes full pipelines; the loop arm writes short exploratory ones and filters by hand" width="100%"></p>

<p align="center"><img src="docs/figures/discovery_iterations.svg" alt="How the program and the loop iterate: on the meet task the program keeps reaching from both homes and adjusts kinds and filters; the loop jumps between single stations (Downtown Berkeley, 19th Street Oakland, Lake Merritt), losing the both-can-reach constraint" width="100%"></p>

- **The loop is not a better program, yet.** Its hypotheses are about kinds of place, so its programs are short (route ›
  near) and the request's structure drops out: on *meet* tasks Nemotron's loop never reached from both people's stations
  (0 of 9). The trace analyst agent's reading agrees: iterations "retry with a different vocabulary or kind set" rather
  than test hypotheses ([its 9 findings](lab/results/TRACE_FINDINGS_DISCOVERY.md), each with task ids as evidence).
- **Round 2 (Qwen): words for the curiosity, and a check on the request.** `match` lets a program filter by words in
  names and Wikidata descriptions; the engine warns when a program does not encode the request. The agents used `match`
  in 28-34% of programs (creek, mural, depot, slough, estuary) and the check fired 16-21 times. The checker counts
  slightly fewer discoveries for programs (3.9 → 3.3 per task: matching narrows the pool); the judge (DeepSeek, blind,
  both orders) scores them higher on every dimension (program: curiosity 3.76 → 4.14, fit 3.42 → 3.91), better on 21
  tasks and worse on 9 for fit (sign test p = 0.04, not significant after correction). Suggestive, not settled.

<p align="center"><img src="docs/figures/program_vs_loop_way_home.svg" alt="Program vs program loop on the way home from Stanford: a funnel from 14 stations to 62 places, 4 of 5 discovered; a tree of four hypotheses by kinds of place, 3 of 5 discovered" width="100%"></p>

### Program vs program loop: how a place gets from the map to a pick


1. *The model writes a program*: where (the route home, or what both people can reach), what (the kinds they like, within
   their walk), minus what they know (around home), minus what is famous (long tail), spread (one per station).
2. *The engine enumerates* every place in the graph that satisfies it, with the path to each, and shows the agent at most
   15 per call.
3. *The model refines or chooses.* Most picks come from a refined, later program (Qwen 67%), from near the top of its list
   (median rank 3-6); almost none come from memory (1-8%).
4. *The checker verifies* each pick against the data, independently of the path the agent claims.

The two arms differ in step 1. **The program arm** writes one program that encodes the whole request, then tightens it,
so the engine's list is mostly discoverable already (71-82% of what it shows) and the model's picks are 81-95%
discovered. **The loop** writes a short, broad program per hypothesis (route › near, without the "what they know" and
"famous" filters), so it is shown more places (41-45 per task) of which fewer are discoverable (55-65%); the model has to
filter by hand, and its picks are 67-77% discovered. Its hypotheses are about places, so the request's structure can drop
out (on *meet* tasks it reached from one station at a time). In both arms the model chooses better than the list it is
shown: the discovered share rises from what was shown to what was picked.

<p align="center"><img src="docs/figures/discovery_picking.svg" alt="How places get picked: most picks come from a later, refined program and almost none from memory; the discovered share rises from what the engine showed to what the model picked, from a higher starting point in the program arm than in the loop" width="100%"></p>

### How good is the judging?

What the checker cannot decide (does a pick speak to the curiosity, would it surprise this
person) goes to two LLM judges from other model families, blind, each comparison in two orders:

<p align="center"><img src="docs/figures/discovery_judging.svg" alt="How good is the judging: Claude Haiku 5.5 names the same best list in both orders 28% of the time and never picks the first list shown; DeepSeek V4.1 Flash is more consistent (68%) and unbiased; both judges' surprise scores track the checker weakly to moderately" width="100%"></p>

| judge | same best list in both orders | picks the first · last list (chance 20%) | surprise vs checker (r, without memory) | holding fit fixed |
|---|---|---|---|---|
| Claude Haiku 5.5 | 14 of 50 | 0% · 37% | 0.54 | 0.00 |
| DeepSeek V4.1 Flash | 13 of 19 | 20% · 25% | 0.44 | −0.02 |

The judges are told which picks are invented, off the request or of the wrong kind; all their agreement with the checker
comes from that. On what they were blind to (whether a pick was already known or a search result), they agree with the
checker not at all. Recomputed in the eval audit (2026-12-08); the next judging gives raw facts, not verdicts.

- A single "best list" verdict is not reliable (Haiku prefers whatever it reads last); **scores averaged over both orders
  are**: the two judges agree within one point on 89% of surprise scores.
- The judges rate the search box's and the loop's picks as closer to the curiosity than the program's, while the checker
  counts more discoveries for the program. Search can match curiosity words in names; programs, until round 2, only knew
  kinds of place.
- The judges are uncalibrated until the owner judges their own persona's lists blind.

<p align="center"><img src="docs/figures/discovery_standing.svg" alt="Verifiable vs judged: discovered places per task against the judge's curiosity score, one point per arm" width="100%"></p>

### How it is validated

(1) *Tasks:* compiled from the data; kept only if every station and kind resolves, 5+ places are
discoverable, nothing leaks, and a reference program passes the checker; the free oracle passes every task through the
real agent and MCP. (2) *Picks:* the checker recomputes everything from the data and does not trust the agent's stated
path. (3) *Baselines:* "unexpected" = outside what the same model's memory and search arms returned (Ge et al. 2010);
paired McNemar and sign tests. (4) *Traversals:* the engine rejects invalid programs with typed errors; the analysis
checks whether each program encodes the request; limits were raised to see whether a conclusion depends on them.
(5) *Judgments:* two judges, both orders, biases measured, owner calibration to come.

### Next

The evaluators need tuning before their verdicts carry weight: what the runs showed and the plan are in
[lab/EVALUATORS.md](lab/EVALUATORS.md). The owner judges p0's lists blind (the judges' calibration); repeats for the key comparisons and for round 2;
Muni and walking routes in the graph. Study, hypotheses, sources: [lab/DISCOVERY.md](lab/DISCOVERY.md) · all numbers:
[ANALYSIS_DISCOVERY.md](lab/results/ANALYSIS_DISCOVERY.md) · every program: [PROGRAMS_DISCOVERY.md](lab/results/PROGRAMS_DISCOVERY.md) ·
personas: [PERSONA_PROFILE.md](lab/results/PERSONA_PROFILE.md).

## Earlier studies: look-ups, plans and the graph

*Studies C01-C07, pilot 2026-12-07. Full report: [lab/RESULTS.md](lab/RESULTS.md).*

<p align="center"><img src="docs/figures/ladder.svg" alt="Planning by model: life tasks passed from memory, with tools, and with the solver" width="100%"></p>
<p align="center"><img src="docs/figures/capabilities.svg" alt="Qwen 4 35B by capability: retrieve, plan, decide, remember, traverse" width="100%"></p>
<p align="center"><img src="docs/figures/efficiency.svg" alt="Look-ups: output tokens and cost per correct answer, from memory vs with map tools" width="100%"></p>
<p align="center"><img src="docs/figures/behaviour.svg" alt="How tool-using runs end, by model: small models run out of calls exploring" width="100%"></p>


These are measured, not projected. Life tasks are **candidates** (owner review pending), n = 51 per run, with 95%
Wilson intervals. Full tables: [`lab/results/ANALYSIS.md`](lab/results/ANALYSIS.md) and
[`lab/results/ANALYSIS_LIFE.md`](lab/results/ANALYSIS_LIFE.md).

**1. Look-ups (v0.1, 148 items): memory fails, map tools fix it, and they make it cheaper.**

<p align="center"><img src="docs/figures/qa_skills.svg" alt="Look-ups by kind of question, from memory vs with the map tools: walk time 18% to 100%, nearest station 29% to 96%, transit time 40% to 100%, containment 38% to 100%; rent and fame comparisons are already 78-80% from memory" width="100%"></p>

The 148 questions are ten kinds of look-up, 15 each: which neighborhood a place is in, walking minutes, the nearest
station, transit minutes with the wait, rent and hill comparisons between neighborhoods, cafés within a walk, fame,
compass direction, and whether a fact is still true. Memory is weakest exactly where geometry is involved (walk time,
nearest station, transit time, containment); the tools fix those. With SQL instead of map tools, the agents write the
spatial joins themselves (stations, places, a walking radius) and reach the same 96-97%.

**Not covered yet: GIS analytics.** These are single-step look-ups. Questions that need analysis across layers
(aggregation and density by neighborhood, correlations such as rent against transit time, ranking under several
constraints, spatial joins and buffers) are not in any benchmark yet. The evaluator agent already has the families for
them (spatial data science, inference, decisions, multi-step geospatial), each with a SQL gold computed from the data and
curated deterministically; running it is the next study.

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

**4. The data's own quality is measurable, and improvable.**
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

## How it works

One data contract, three ways in: a map for people, a tool server for agents, and a Lab that measures them.

### The system

<p align="center"><img src="docs/system.svg" alt="way2bay system: open data is built and checked into one data contract; the map, the tool server (MCP) and a data API read it; in the Lab, agents use the tools, the evaluation checks and traces them, the analysis finds patterns and gaps, and a steward fixes data and re-measures" width="100%"></p>

Four parts. Each works on its own, and each part's output is the next one's input.

| Part | What it is | Where |
|---|---|---|
| **Map (GIS + UX)** | The field guide: 17 lenses, My Bay, compare, plan and a tour. Static files, no server, no key. | `site/` |
| **Data contract** | Every layer as GeoJSON, JSON and Parquet, with a field dictionary and dated sources. `llms.txt` is the guide for agents. | `site/data/`, `site/llms.txt` |
| **MCP server** | 17 read-only tools: 8 map tools, two SQL tools, a constraint planner (`solve`), 4 graph-traversal tools, a place search box and `discover` (small graph programs). Pages serves it as one file; it runs on the user's machine. | `lab/mcp/` → `site/mcp/way2bay_mcp.py` |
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
| `/mcp` | all 17 tools over MCP's streamable HTTP transport |
| `/api/tools`, `/api/tools/{name}` | the same tools as JSON over REST, for scripts and notebooks |
| `/api/health` | the tool count and the data build date |

The server binds to 127.0.0.1 by default, and every tool is read-only. The eval harness can run against it
(`--server http`), so agents are measured against exactly what the server gives anyone.

### The map: what it does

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

### The Lab: how it is set up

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

#### Setup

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

#### Life tasks: plans, routines and memory (C03 candidates)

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

#### A self-improving GIS loop (Claude Code)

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

#### What we measure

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

### Deploy (GitHub Pages)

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
