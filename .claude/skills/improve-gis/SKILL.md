---
name: improve-gis
description: Run one measured improvement cycle on way2bay's GIS system with the gis-steward agent - mine the gap backlog from agent traces, pick one gap, write the expected effect first, fix (alias, data source, tool), rebuild, re-measure on the evidence items and a held-out seed, record kept or reverted. Use when the owner says "improve the GIS", "close a gap", "procure more data", or for a scheduled loop (/loop 1d /improve-gis).
---

# improve-gis

One cycle of measured improvement for way2bay. The protocol lives in `.claude/agents/gis-steward.md`; this skill starts
it and keeps the guardrails in front.

## Start
1. Make sure the tree is clean (`git status`), then branch: `git switch -c steward/$(date +%F)-<slug>` once a gap is chosen.
2. Build the backlog: `.venv/bin/python lab/evals/gaps.py` → `lab/results/GAPS.md`.
3. Delegate the cycle to the `gis-steward` subagent with the backlog and any owner preference (for example "focus
   on coverage" or "no paid runs this time").

## The cycle, in short
read the state → pick one gap → write the cycle card in DECISIONS.md (expected effect, held-out check, budget, failure
condition) → change → `make test mcp mcp-check lab-check` → held-out seed for life tasks → re-measure the evidence items
(≤ $0.05, ledger) → record kept or reverted → report and stop.

## Guardrails
- One gap per cycle. No push, merge or deploy.
- Frozen evals stay frozen: flag, don't edit.
- New data: catalog entry marked `unverified`, raw download recorded with a sha256, licence noted.
- Budget: the ledger (`lab/results/ledger.jsonl`) and its cap. Firecrawl only with a call cap agreed first.
- A fix must help everyone, not one benchmark item; the held-out seed checks it.

## Running it on a schedule
`/loop 1d /improve-gis` runs a cycle a day in this session; the `schedule` skill can run it in the cloud. Each cycle
still stops at a report, and nothing ships without the owner.
