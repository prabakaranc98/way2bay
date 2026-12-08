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
- **Weak link to the checker.** Surprise tracks the checker's discovered count at r = 0.28 (Haiku) and 0.43 (DeepSeek),
  without memory's empty lists. The judges prefer the search box's and the loop's picks on curiosity; the checker counts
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
