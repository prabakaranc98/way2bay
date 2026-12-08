"""The spend ledger: every paid model call of every run and of the evaluator agent, append-only.

lab/results/ledger.jsonl, one line per item or task: time, who (run or agent), model, cost, estimated flag.
`remaining(cap)` is checked before every paid item; the default cap is the owner's whole budget, $10.00 (raised from $2 to $5 on 2026-12-07, to $10 on 2026-12-08)
(WAY2BAY_BUDGET_USD overrides). A small reserve keeps in-flight items from crossing it.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

LEDGER = Path(__file__).resolve().parents[1] / "results" / "ledger.jsonl"
RESERVE = 0.03


def cap() -> float:
    return float(os.environ.get("WAY2BAY_BUDGET_USD", "10.00"))  # owner: $2 -> $5 (2026-12-07) -> $10 (2026-12-08)


def spent() -> float:
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(l).get("cost_usd", 0) for l in LEDGER.read_text().splitlines() if l.strip())


def remaining() -> float:
    return cap() - spent() - RESERVE


def record(who: str, model: str, cost: float, estimated: bool = False, **extra) -> None:
    if cost <= 0:
        return
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as f:
        f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "who": who, "model": model,
                            "cost_usd": round(cost, 8), "estimated": estimated, **extra}) + "\n")
