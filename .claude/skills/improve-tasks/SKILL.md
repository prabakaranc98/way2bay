---
name: improve-tasks
description: Improve way2bay-Bench's tasks with the bench-curator agent - realistic needs in a person's words, spread over the task dimensions, checkable by code. Reads the task audit, picks one gap (a family below the quality gate or an uncovered dimension), changes a writer, generates, checks, re-audits. Use for "improve the tasks", "make the questions realistic", "cover more dimensions".
---

# improve-tasks

Starts one cycle of the protocol in `.claude/agents/bench-curator.md`.

1. Free: `.venv/bin/python lab/evals/audit_tasks.py --report` → `lab/results/TASK_AUDIT.md`.
2. Delegate to the `bench-curator` subagent with the audit and the family or dimension the owner cares about.

Guardrails: writers produce tasks, code checks them, the auditor rates them; nothing hand-written; candidates only,
frozen files never edited; audit spend capped (`--max-usd 0.05`, about $0.002 per 8 tasks).
