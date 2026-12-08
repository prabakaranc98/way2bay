---
name: run-experiments
description: Run way2bay's experiment system with the experiment-steward agent - price and run the missing cells of registered experiments (lab/experiments/plan.json) within a cap, or register a new experiment with its question, hypothesis and source; then regenerate the analyses and the status matrix. Use for "run the experiments", "finish the ladder", "what should we test next", "price the backlog".
---

# run-experiments

Starts the protocol in `.claude/agents/experiment-steward.md`.

1. Free: `make exp-status`, then `make exp-plan IDS="<ids>"` for the price.
2. Say the price to the owner; run only what they agree to: `make exp-run IDS="<ids>"`.
3. Delegate the bookkeeping (analyses, DECISIONS.md, BENCH.md backlog) to the `experiment-steward` subagent.

Guardrails: the task-quality gate and `selfcheck.py` pass before agents run on a bench; the ledger and the key's limit are
checked before every cell; repeats (pass^k) for any headline claim.
