# The evaluators: what they are, what the runs showed, and how to tune them (a note for later)

[← way2bay](../README.md) · [Lab](README.md) · [All results](RESULTS.md) · [Discovery study](DISCOVERY.md) <!-- nav -->

*Status: a note, 2026-12-08. Nothing here is done yet; it collects what the C08 runs taught us about our own evaluators, so
the tuning can be planned and measured rather than improvised. Evidence: [ANALYSIS_DISCOVERY.md](results/ANALYSIS_DISCOVERY.md)
("How good is the judging?"), [TRACE_FINDINGS_DISCOVERY.md](results/TRACE_FINDINGS_DISCOVERY.md), [DISCOVERY.md](DISCOVERY.md) §9.*

## The evaluators

| Evaluator | What it decides | How |
|---|---|---|
| **Checker** (`evals/verify_discover.py`, `evals/verify.py`) | is a pick real, a kind they like, within the limits, known, a search result, discovered | deterministic, from the data |
| **Judges** (`agents/evaluator/judge.py`) | does a list speak to the curiosity, fit the person, surprise them, explain itself (1-5) | two LLMs from other families (Claude Haiku 5.5, DeepSeek V4.1 Flash), blind, both orders, with a written critique |
| **Persona designer** (`agents/evaluator/personas.py`) | who asks, and what | an LLM with the MCP tools; structure checked by the compiler, voice not |
| **Trace analyst** (`agents/evaluator/trace_analyst.py`) | patterns in the process | an LLM reading traces; findings kept only with task ids as evidence |

## What the runs showed

- **Position bias.** Claude Haiku never chose the first list shown and chose the last 37% of the time (chance 20%); its
  "best list" held in both orders only 14 of 50 times. DeepSeek was steadier (13 of 19; 20% first, 25% last).
- **Scores are steadier than verdicts.** Scores averaged over both orders agree between the two judges within one point on
  89% of surprise scores; single "best list" verdicts do not.
- **No link to the checker on the blind part.** Surprise tracks the checker's discovered count at r = 0.54 (Haiku) and
  0.44 (DeepSeek) without memory's empty lists, but 0.00 and −0.02 once the fit verdicts the judge is shown are held fixed
  (eval audit, 2026-12-08). Next judging: raw facts (kind, nearest allowed station, walk) instead of verdict strings. The judges prefer the search box's and the loop's picks on curiosity; the checker counts
  more discoveries for programs. Either the definitions differ (likely: words in names vs kinds of place), or the judges
  reward wording.
- **Blinding leaks.** The loop's reasons name their hypothesis ("From the creek hypothesis: …"), which identifies its lists;
  DeepSeek's critiques refer to lists by label ("more generic than A's").
- **Different comparison sets.** For Qwen, DeepSeek judged the program and loop lists alongside the round-2 setups (four
  lists), Haiku in the main five-setup set; their scores are not strictly comparable.
- **The literature agrees this is hard.** LLM judges of novelty agree with people barely above chance (Si et al. 2024);
  LLM serendipity scores correlate about 0.2 with users (Kang et al. 2025). Our judges are uncalibrated.
- **The checker has blind spots too.** A real place missing from OpenStreetMap counts as invented; "known" (their kinds
  within 10 minutes of home) and "lookup" (our search box's top 10) are proxies; names resolve leniently.
- **The persona designer copied its prompt's example** once (7 of 9 curiosities); fixed by asking for a spread of
  curiosity kinds, and measured (word overlap 0.076 → 0.039).

## Which model judges (judge panel, 2026-12-08)

Nine models were given the same prompts, schemas and seeded sample: 24 tasks for the task audit and 16 decision
trajectories for the process judge, half of them passed. Details are in [JUDGE_PANEL.md](results/JUDGE_PANEL.md). There is
no gold yet, so "agreement" means agreement with the rest of the panel; the owner's blind ratings decide.

**Task audit**
- **GPT-6 Luna** returned a valid verdict for all 24 tasks, agreed with the panel at 0.82 and cost $0.0004 a task. It is
  now the primary auditor.
- **Muse Ember** agreed most (0.95) but cost twice as much.
- **Haiku**, the auditor until today, agreed least among the reliable models (0.61).
- **Solar Pro 4** was cheapest ($0.0002) but agreed at only 0.45.
- **GLM-5.3 Flash and HY4 Flash** lost a batch of 8; **MiMo** failed every audit.

**Process judge**
- **Solar Pro 4** returned all 16 verdicts, cost $0.0003 a trajectory, took 2 s, and scored passes above failures by
  +0.95, the widest gap. It is now the default.
- **GPT-6 Luna** (+0.58) and **Muse Ember** (+0.60) agreed most with the panel (0.86-0.87).
- **DeepSeek** separated passes from failures well (+0.52) but took 22 s a trajectory and cost $0.0016.

**Jev** (TypeSafe's typed decision model)
- It answers each rubric scale as a score question over five ordered levels. The answer is a probability per level, an
  expected score and a confidence, in one pass with no text.
- It is by far the cheapest: $0.00007 a task, $0.00013 a trajectory ($0.042 per million input tokens).
- It agrees with the LLM auditors on short QA tasks (0.70 with Haiku), but not on long persona tasks or across the
  panel's audit sample (−0.11).
- It separates passes from failures weakly (+0.25), and it reports low confidence on most rubrics.
- Read: a cheap screen with an honest "unsure" flag for short items, not yet a judge of long trajectories. Its outputs stay
  out of training data and out of the published datasets.

**Choice now:** GPT-6 Luna audits tasks, Solar Pro 4 judges processes, and Haiku and Jev are kept as second raters. All of
them are uncalibrated until the owner rates a sample; the panel narrows the choice, it does not settle it.

## Calibration, ready when the owner is

`make calibration-page` writes a blind rating page with the judge panel's sample: 24 tasks and 16 decision trajectories,
on the same anchored scales the judges used, with no judge's score, verdict or setup shown. Ratings save in the browser;
"Download ratings" writes `owner_ratings.json`, which goes in `lab/data/`. Then `make calibrate` ranks every judge
against the owner on Spearman, mean absolute error and share within one point: the nine panel models, Jev, and the
auditor and process judge in use. That table picks the auditor, the process judge and the task-quality gate. The page
stays local (gitignored) because the sample includes the owner's own persona.

## How to tune them (in order)

1. **Calibrate against a person.** The owner judges their own persona's lists blind
   ([data/owner_judging/p0_sheet.md](data/owner_judging/p0_sheet.md)); compare each judge per dimension (Spearman, and
   Cohen's kappa on "best list"). Keep a judge only where it agrees with the owner better than chance.
2. **Close the blinding leaks.** Strip hypothesis tags and arm-specific wording from reasons before judging; renumber lists
   per call so labels carry nothing.
3. **Judge in pairs, count only consistent wins** (Zheng et al. 2023): A vs B in both orders; a win counts only when it holds
   in both. Keep 1-5 scores for the profile, averaged over orders.
4. **Anchor the rubric.** Add two or three worked examples per scale (a list that fits but is famous; a surprising list that
   misses the limits); few-shot anchors raised order consistency from 65% to 77.5% in Zheng et al.
5. **Test the judges on known contrasts.** A small fixed set of paired lists where the better one is obvious by
   construction (discovered vs invented; on the route vs off it): a judge that fails these is not used.
6. **One comparison set per model.** Judge the same lists together for every judge, so scores are comparable.
7. **Audit the checker.** Sample 20 picks marked invented and check them by hand or with a capped web lookup: how many are
   real places missing from the map? Report the rate; feed misses to the steward's gap list.
8. **Track the cost** of every judging round in the ledger, as now.

Re-measure after each change on the same 25 tasks, and record the change in [DECISIONS.md](../DECISIONS.md).
