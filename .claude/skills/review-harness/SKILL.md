---
name: review-harness
description: Run one measured review cycle on way2bay's agent harness with the harness-reviewer agent - LangChain/LangGraph use, the MCP tool surface, tracing, and the failure modes in the traces (ran out of calls or tokens, unparsed answers, empty tool calls). Use when the owner says "check the harness", "how well are we using LangGraph", "why do agents run out of calls", or for a scheduled loop (/loop 1w /review-harness).
---

# review-harness

Starts one cycle of the protocol in `.claude/agents/harness-reviewer.md`.

1. Clean tree (`git status`); branch `harness/$(date +%F)-<slug>` once a weakness is chosen.
2. Free state: `make exp-analyze` and `.venv/bin/python lab/evals/selfcheck.py`.
3. Delegate to the `harness-reviewer` subagent with the state and any owner preference ("no paid runs", "focus on tools").

Guardrails: one weakness per cycle; cycle card in `DECISIONS.md` before the change; re-measure on evidence and held-out
items with `--max-usd 0.05`; never edit tasks, golds, checkers or judges; no push or deploy.
