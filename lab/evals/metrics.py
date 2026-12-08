"""Every metric way2bay-Bench reports, defined once (lab/BENCH.md, "Metrics"), used by the scoreboard and the analyses.

A *row* is one item's result as run.py writes it: correct, answer, stop (answer | turn_limit | length | format | error),
calls [{tool, args, error}], tokens [input, output], cost_usd, seconds. Rows that errored (the harness, not the model)
are left out of every metric and run again. Pass rate and its Wilson interval are over the items that ran; a cell that
did not run every item is marked partial (an unrun item is unknown, not a failure).

Beyond accuracy, following what the field measures for tool-using agents (lab/PRACTICES.md: [T] tool calls, tokens,
runtime and tool errors; [LG]/tau-bench repeats): ending kinds, calls, repeated calls, tool errors, tokens, seconds,
dollars per item and per pass, and pass^k over repeated runs.
"""
from __future__ import annotations

import json
import math
from collections import Counter

ENDINGS = ["answer", "turn_limit", "length", "format"]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval for k successes in n trials."""
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, c - h), 3), round(min(1.0, c + h), 3))


def binom_two_sided(k: int, n: int) -> float:
    """Exact two-sided binomial p-value with p = 0.5 (McNemar's exact test and the sign test)."""
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n)


def ok_rows(rows) -> dict:
    """{id: row} without harness errors."""
    rows = rows.values() if isinstance(rows, dict) else rows
    return {r["id"]: r for r in rows if r.get("stop") != "error"}


def pass_rate(rows, n_items: int) -> dict:
    R = ok_rows(rows)
    k = sum(bool(r.get("correct")) for r in R.values())
    ran = len(R)
    status = "complete" if ran >= n_items else "partial" if ran else "not run"
    # the interval is over the items that ran: an item never run is unknown, not a failure (eval audit, 2026-12-08)
    return {"pass": k, "n": n_items, "ran": ran, "status": status, "rate": round(k / ran, 3) if ran else 0.0, "ci95": wilson(k, ran)}


def pass_hat_k(reps: list) -> dict | None:
    """pass^k (tau-bench): share of items that pass in every one of k runs; pass@k: in at least one. Only items present
    in every run count."""
    reps = [ok_rows(r) for r in reps if r]
    if len(reps) < 2:
        return None
    ids = set.intersection(*(set(r) for r in reps))
    if not ids:
        return None
    every = sum(1 for i in ids if all(r[i].get("correct") for r in reps))
    some = sum(1 for i in ids if any(r[i].get("correct") for r in reps))
    return {"k": len(reps), "items": len(ids), "pass_hat_k": round(every / len(ids), 3), "pass_at_k": round(some / len(ids), 3),
            "per_run": [round(sum(bool(r[i].get("correct")) for i in ids) / len(ids), 3) for r in reps]}


def endings(rows) -> dict:
    """How items ended: an answer, out of calls, out of output tokens, or an answer that did not parse."""
    c = Counter(r.get("stop") for r in ok_rows(rows).values())
    return {e: c.get(e, 0) for e in ENDINGS}


def effort(rows) -> dict:
    """Means per item: tool calls, repeated calls (the same tool with the same arguments again), tool errors, output
    tokens, seconds and dollars; and dollars per pass."""
    R = list(ok_rows(rows).values())
    if not R:
        return {}
    calls = [r.get("calls") or [] for r in R]
    n_calls = sum(len(c) for c in calls)

    def repeats(cs):
        seen, rep = set(), 0
        for c in cs:
            key = (c.get("tool"), json.dumps(c.get("args"), sort_keys=True, default=str))
            rep += key in seen
            seen.add(key)
        return rep
    cost = sum(r.get("cost_usd") or 0 for r in R)
    passes = sum(bool(r.get("correct")) for r in R)
    tok = [r.get("tokens") or [0, 0] for r in R]
    return {"calls": round(n_calls / len(R), 2),
            "repeated_call_share": round(sum(repeats(c) for c in calls) / n_calls, 3) if n_calls else 0.0,
            "tool_error_share": round(sum(1 for c in calls for x in c if x.get("error")) / n_calls, 3) if n_calls else 0.0,
            "output_tokens": round(sum(t[1] for t in tok) / len(R)), "input_tokens": round(sum(t[0] for t in tok) / len(R)),
            "seconds": round(sum(r.get("seconds") or 0 for r in R) / len(R), 1),
            "usd_per_item": round(cost / len(R), 5), "usd_per_pass": round(cost / passes, 4) if passes else None}


def answered(rows) -> int:
    return sum(r.get("answer") not in (None, "", {}) for r in ok_rows(rows).values())


def mcnemar(a_rows, b_rows) -> dict | None:
    """Paired comparison of two setups on the same items: items only A passes, only B passes, exact p."""
    A, B = ok_rows(a_rows), ok_rows(b_rows)
    ids = [i for i in A if i in B]
    if not ids:
        return None
    b = sum(1 for i in ids if A[i].get("correct") and not B[i].get("correct"))
    c = sum(1 for i in ids if B[i].get("correct") and not A[i].get("correct"))
    return {"items": len(ids), "a_only": b, "b_only": c, "p": round(binom_two_sided(min(b, c), b + c), 4)}


def summary(rows, n_items: int) -> dict:
    """Everything the scoreboard shows for one setup, model and run."""
    return {**pass_rate(rows, n_items), "answered": answered(rows), "endings": endings(rows), **effort(rows)}
