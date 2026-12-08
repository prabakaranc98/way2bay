---
name: refresh-reports
description: Bring way2bay's README, results pages, figures and diagrams in line with the stored results with the report-steward agent - trace every number to an analysis file, regenerate figures and diagrams, back-links, semantic labels. Use after an experiment finishes, or when the owner says "update the README", "refresh the figures", "check the diagrams".
---

# refresh-reports

Starts the protocol in `.claude/agents/report-steward.md`.

1. Free: `make exp-analyze figures diagrams` and `.venv/bin/python lab/evals/nav.py`.
2. Delegate to the `report-steward` subagent: stale numbers, generators to fix, paragraphs to rewrite.

Guardrails: numbers only from analysis files; diagrams show meaning, not files; no commit, push or deploy without the owner.
