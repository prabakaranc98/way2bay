"""Flatten every trace into two Parquet tables for analysis, and for other uses of the runs.

    .venv/bin/python lab/evals/export.py [--free]   # -> lab/traces/items.parquet, lab/traces/steps.parquet

Scripted runs (oracle, mock) are left out unless --free. An item run more than once (an errored attempt, then a
retry) keeps its latest attempt.

items.parquet  one row per (model, arm, item): question, gold, answer, correct, stop, confidence, cost, tokens,
               reasoning tokens, seconds, number of model and tool calls, the tools used in order, the
               transcript as JSON, and the run's manifest fields (git, prompt sha256, served MCP sha256).
steps.parquet  one row per event: model calls (reasoning, text, tool calls, tokens, cost, seconds) and tool
               calls (name, arguments, output, error, seconds), in order, keyed to the item.

Query them with DuckDB, for example:
    SELECT model, arm, avg(correct) FROM 'lab/traces/items.parquet' GROUP BY ALL;
    SELECT * FROM 'lab/traces/steps.parquet' WHERE type = 'model' AND reasoning ILIKE '%not sure%';
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

TRACES = Path(__file__).resolve().parents[1] / "traces"


def main():
    items, steps = {}, {}
    for f in sorted(TRACES.glob("*__*__*.jsonl")):
        provider = f.stem.split("__")[0]
        if (provider in ("oracle", "mock") and "--free" not in sys.argv) or f.stem.endswith("__evaluator"):
            continue
        manifest = {}
        for line in f.read_text().splitlines():
            t = json.loads(line)
            if t["type"] == "manifest":
                manifest = {"git": t.get("git"), "git_dirty": t.get("git_dirty"), "prompt_sha256": t.get("system_prompt_sha256"),
                            "served_mcp_sha256": t.get("served_mcp_sha256"), "bench_version": (t.get("bench") or {}).get("version"),
                            "data_build_date": t.get("data_build_date"), "started": t.get("started")}
                continue
            ev = t.get("events", [])
            key = {"provider": provider, "model": t["model"], "arm": t["arm"], "id": t["id"]}
            k = (t["model"], t["arm"], t["id"])
            items[k] = ({**key, "skill": t["skill"], "question": t["question"], "gold": str(t["gold"]), "answer": None if t["answer"] is None else str(t["answer"]),
                          "correct": t["correct"], "correct_lenient": t["correct_lenient"], "stop": t["stop"], "error": t.get("error"),
                          "confidence": t.get("confidence") if isinstance(t.get("confidence"), (int, float)) else None,
                          "cost_usd": t.get("cost_usd"), "tokens_in": (t.get("tokens") or [None, None])[0], "tokens_out": (t.get("tokens") or [None, None])[1],
                          "reasoning_tokens": t.get("reasoning_tokens"), "seconds": t.get("seconds"),
                          "model_calls": sum(e["type"] == "model" for e in ev), "tool_calls": sum(e["type"] == "tool" for e in ev),
                          "tools_used": " > ".join(e["name"] for e in ev if e["type"] == "tool"),
                          "transcript": json.dumps(t.get("messages") or [], ensure_ascii=False), **manifest})
            steps[k] = []
            for i, e in enumerate(ev):
                steps[k].append({**key, "step": i, "type": e["type"], "turn": e.get("turn"), "seconds": e.get("seconds"),
                              "reasoning": e.get("reasoning"), "text": e.get("text"),
                              "tool_calls": json.dumps(e.get("tool_calls")) if e["type"] == "model" else None,
                              "tokens_in": e.get("tokens_in"), "tokens_out": e.get("tokens_out"), "reasoning_tokens": e.get("reasoning_tokens"),
                              "cost_usd": e.get("cost_usd"), "served_by": e.get("served_by"), "finish_reason": e.get("finish_reason"),
                              "tool": e.get("name"), "args": json.dumps(e.get("args")) if e["type"] == "tool" else None,
                              "output": e.get("output"), "error": e.get("error")})
    step_rows = [s for v in steps.values() for s in v]
    pd.DataFrame(list(items.values())).to_parquet(TRACES / "items.parquet", index=False)
    pd.DataFrame(step_rows).to_parquet(TRACES / "steps.parquet", index=False)
    print(f"items.parquet: {len(items)} rows · steps.parquet: {len(step_rows)} rows")


if __name__ == "__main__":
    main()
