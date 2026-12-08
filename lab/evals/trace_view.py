"""Export the traces for the trace explorer (lab/trace_explorer/): one compact JSON per run, plus an index. Free.

    .venv/bin/python lab/evals/trace_view.py      # or `make traces`; then `make lab-serve` and open
                                                  # http://localhost:8001/lab/trace_explorer/

Each item keeps what explains its result: the request, how it ended, the checker's verdict per check, cost, tokens and
seconds, and every step in order (model calls with their reasoning and text, tool calls with arguments, output and
errors). Long texts are cut to a few thousand characters. The exported data stays local (gitignored): it holds persona
texts, one of them the owner's own.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from agents.baygeo.agent import system_of  # noqa: E402

OUT = LAB / "trace_explorer" / "data"
CUT = {"reasoning": 2500, "text": 2500, "output": 3000, "question": 6000}


def cut(s, n):
    s = s if isinstance(s, str) else json.dumps(s, default=str)
    return s if len(s) <= n else s[:n] + f" … [{len(s) - n:,} more characters]"


def compact(t):
    steps = []
    for e in t.get("events", []):
        if e.get("type") == "model":
            steps.append({"k": "model", "turn": e.get("turn"), "s": e.get("seconds"), "in": e.get("tokens_in"), "out": e.get("tokens_out"),
                          "rt": e.get("reasoning_tokens"), "usd": e.get("cost_usd"), "finish": e.get("finish_reason"),
                          "reasoning": cut(e.get("reasoning") or "", CUT["reasoning"]), "text": cut(e.get("text") or "", CUT["text"]),
                          "calls": [c.get("name") for c in (e.get("tool_calls") or []) if isinstance(c, dict)]})
        elif e.get("type") == "tool":
            steps.append({"k": "tool", "turn": e.get("turn"), "s": e.get("seconds"), "name": e.get("name"),
                          "args": e.get("args"), "error": e.get("error"), "output": cut(e.get("output") or "", CUT["output"])})
    checks = [{"check": c.get("check"), "ok": c.get("ok"), "note": c.get("note")} for c in (t.get("checks") or [])]
    return {"id": t["id"], "skill": t.get("skill"), "question": cut(t.get("question") or "", CUT["question"]), "stop": t.get("stop"),
            "correct": bool(t.get("correct")), "answer": t.get("answer"), "gold": t.get("gold"), "checks": checks,
            "usd": t.get("cost_usd"), "s": t.get("seconds"), "tokens": t.get("tokens"), "rt": t.get("reasoning_tokens"), "steps": steps}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for p in sorted((LAB / "traces").glob("openrouter__*.jsonl")):
        prov, mid, label = p.stem.split("__")
        arm, _, fam = label.partition("@")
        items, manifest = {}, None
        for l in p.read_text().splitlines():
            if not l.strip():
                continue
            t = json.loads(l)
            if t.get("type") == "item":
                items[t["id"]] = compact(t)
            elif manifest is None:
                manifest = {k: t.get(k) for k in ("git", "git_dirty", "started", "limits", "system_prompt_sha256", "data_build_date")}
                manifest["tools"] = [x.get("name") for x in (t.get("tools") or []) if isinstance(x, dict)]
                manifest["system_prompt"] = cut(t.get("system_prompt") or "", 8000)
        if not items:
            continue
        name, pattern = system_of(arm)
        (OUT / f"{p.stem}.json").write_text(json.dumps({"manifest": manifest, "items": list(items.values())}, default=str))
        index.append({"file": f"{p.stem}.json", "family": fam or "qa", "setup": arm, "name": name, "pattern": pattern,
                      "model": mid.replace("_", "/", 1), "items": len(items), "passed": sum(i["correct"] for i in items.values())})
    (OUT / "index.json").write_text(json.dumps(index, indent=0))
    size = sum(f.stat().st_size for f in OUT.glob("*.json"))
    print(f"{len(index)} runs, {sum(r['items'] for r in index)} items -> {OUT.relative_to(LAB.parent)} ({size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
