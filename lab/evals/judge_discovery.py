"""Judge the C08 discovery runs with the evaluator's discovery judge (LLM-as-judge), blind and in both orders.

    .venv/bin/python lab/evals/judge_discovery.py --agent-model openrouter:qwen/qwen4-35b-a3b --max-usd 0.10

For each task, the judge sees the persona and request and every arm's picks for one agent model, labelled A, B, ...
(no arm names), each pick with what the data says about it (lab/agents/evaluator/judge.py). It judges twice: in a
seeded random order and in the reverse order (Zheng et al. 2023: swap, and count a preference only when both orders
agree). Writes lab/results/judge_discovery.jsonl (one row per task x agent model x judge x pass; resumable).
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from agents.evaluator.judge import build_judge, render  # noqa: E402
from agents.models import make_model  # noqa: E402
from evals import ledger  # noqa: E402

BENCH = LAB / "data" / "baygeobench_discovery_candidates.json"
OUT = LAB / "results" / "judge_discovery.jsonl"
ARMS = ["discover-memory", "discover-search", "discover-graph", "discover-program", "discover-loop"]


def arm_rows(agent_model: str, arms=ARMS) -> dict:
    """{arm: {task id: row}} from the run files of one agent model."""
    prov, mid = agent_model.split(":", 1)
    out = {}
    for arm in arms:
        p = LAB / "results" / f"{prov}__{mid.replace('/', '_')}__{arm}@discovery.jsonl"
        if p.exists():
            out[arm] = {r["id"]: r for r in map(json.loads, p.read_text().splitlines()) if r.get("stop") != "error"}
    return out


def detail(row) -> tuple[list, list]:
    picks = ((row.get("answer") or {}).get("picks") if isinstance(row.get("answer"), dict) else None) or []
    det = next((c.get("detail") for c in row.get("checks") or [] if c.get("check") == "picks"), None) or [{}] * len(picks)
    return picks, det


async def main_async(a):
    bench = json.loads(BENCH.read_text())
    arms_used = a.arms.split(",") if a.arms else ARMS
    rows = arm_rows(a.agent_model, arms_used)
    judge_id = a.judge.split(":", 1)[1]
    done = {(r["task"], r["agent_model"], r["judge"], r["pass"], r.get("set", "main")) for r in map(json.loads, OUT.read_text().splitlines())
            if not r.get("error")} if OUT.exists() else set()  # failed verdicts are judged again
    model, spent = make_model(a.judge, 16000), 0.0
    sem = asyncio.Semaphore(a.concurrency)

    async def one(item, pas):
        nonlocal spent
        arms = [arm for arm in arms_used if item["id"] in rows.get(arm, {})]
        if len(arms) < 2 or (item["id"], a.agent_model, judge_id, pas, a.set) in done:
            return
        order = arms[:]
        random.Random(int(hashlib.sha256(f"{item['id']}|{a.agent_model}".encode()).hexdigest(), 16)).shuffle(order)
        if pas == 2:  # a rotation by half: no list keeps its position (a reversal left the middle one in place)
            k = max(1, len(order) // 2)
            order = order[k:] + order[:k]
        labels = {chr(65 + i): arm for i, arm in enumerate(order)}
        lists = [(lab, *detail(rows[arm][item["id"]])) for lab, arm in labels.items()]
        async with sem:
            if ledger.remaining() <= 0 or spent >= a.max_usd:
                return
            tracer, agent = build_judge(model, judge_id)
            err, verdict = None, None
            try:
                out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": render(item["text"], lists)}]}), a.timeout)
                verdict = out.get("structured_response")
            except Exception as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {e}"[:300]
            spent += tracer.cost
            ledger.record("judge:discovery", judge_id, tracer.cost, tracer.estimated, item=item["id"])
            scores = {labels[s.label]: s.model_dump(exclude={"label"}) for s in (verdict.scores if verdict else []) if s.label in labels}
            row = {"task": item["id"], "skill": item["skill"], "agent_model": a.agent_model, "judge": judge_id, "pass": pas, "set": a.set,
                   "order": labels, "scores": scores, "best": labels.get(verdict.best) if verdict else None, "error": err,
                   "cost_usd": round(tracer.cost, 8), "tokens": tracer.tokens, "mode": "tool_strategy",
                   "reasoning": next((e.get("reasoning") for e in tracer.events if e.get("type") == "model" and e.get("reasoning")), None)}
            with OUT.open("a") as f:
                f.write(json.dumps(row, default=str) + "\n")
            print(f"  {item['id']:26s} pass {pas} best={row['best']} ${tracer.cost:.5f} {err or ''}")

    await asyncio.gather(*(one(it, p) for it in bench["items"] for p in (1, 2)))
    print(f"judge run ${spent:.4f} · ledger ${ledger.spent():.4f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent-model", required=True)
    ap.add_argument("--judge", default="openrouter:anthropic/claude-haiku-5.5")  # DeepSeek V4.1 Flash judged Nemotron first; kept as a second judge
    ap.add_argument("--max-usd", type=float, default=0.10)
    ap.add_argument("--arms", default=None, help="comma list of arms to judge together (default: the five main arms)")
    ap.add_argument("--set", default="main", help="label for this comparison set (e.g. round2); kept apart in the analysis")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--timeout", type=float, default=240)
    asyncio.run(main_async(ap.parse_args()))


if __name__ == "__main__":
    main()
