---
name: audit-evals
description: Audit way2bay's evaluation with the eval-auditor agent - checker soundness, metrics defined once and computed right (pass with intervals, pass^k, cost per pass, failure modes, paired tests), judge and auditor bias, leakage and Goodhart. Use before reporting a result, when the owner asks "are the evals right", or for a scheduled loop.
---

# audit-evals

Starts one cycle of the protocol in `.claude/agents/eval-auditor.md`.

1. Free checks: `.venv/bin/python lab/evals/selfcheck.py` → `lab/results/HARNESS_CHECK.md`; `make exp-analyze` →
   `lab/results/SCOREBOARD.md`.
2. Delegate to the `eval-auditor` subagent with both reports.

Guardrails: one problem per cycle, written in `DECISIONS.md` first; fix eval modules and re-score stored answers (no new
model calls); frozen benches are flagged, never edited; paid judging only with a cap the owner agreed.
