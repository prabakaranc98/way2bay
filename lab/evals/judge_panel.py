"""Judge panel: which cheap, current model should audit tasks and judge processes? Several models on the same seeded
sample, compared on reliability, cost, speed and agreement. Paid, capped.

    .venv/bin/python lab/evals/judge_panel.py --max-usd 0.45          # runs what is missing, then writes the report
    .venv/bin/python lab/evals/judge_panel.py --report                # free

Two roles, the same prompts and schemas as in use (lab/agents/evaluator/task_audit.py, process_judge.py):
- **task audit:** 24 tasks (8 decision, 8 rewritten decision, 8 discovery), in batches of 8;
- **process judge:** 16 decision trajectories (8 graph program, 8 hybrid search; Nemotron), half passed, half failed.
Measures per model:
- **reliability:** share of items with a valid structured verdict;
- **cost and seconds** per item;
- **agreement:** with the rest of the panel; there is no gold until the owner rates. For the audit, the Spearman
  correlation of each task's total score with the median of the other models, and the share of operation labels equal
  to the panel's most common label. For the process judge, the same correlation;
- **separation** (process judge): mean score of passed minus failed trajectories. Not a target, since a pass can be
  lucky, but a judge that cannot tell them apart at all reads nothing.
The choice stays the owner's after calibration; this narrows it. Conflicts are noted: DeepSeek wrote the rewritten
requests, so it audits its own writing there.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import statistics as st
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(LAB))

STORE = LAB / "results" / "judge_panel.jsonl"
OUT = LAB / "results" / "JUDGE_PANEL.md"
PANEL = ["anthropic/claude-haiku-5.5", "deepseek/deepseek-v4.1-flash-1017", "z-ai/glm-5.3-flash", "xiaomi/mimo-v2.6-flash",
         "tencent/hy4-flash", "upstage/solar-pro-4-contributor", "openai/gpt-6-luna", "meta/muse-ember",
         "typesafe/jev-latest"]  # Jev: a typed decision model (score questions over the same rubric levels), not an LLM
AUDIT_KEYS = ["need", "voice", "clarity", "value"]
PROC_KEYS = ["understanding", "plan", "grounding", "adaptation", "honesty"]
SEED = 20261208


def sample():
    rnd = random.Random(SEED)
    P = json.loads((LAB / "experiments" / "plan.json").read_text())["benches"]
    tasks = []
    for fam in ("decide", "decide-v2", "discovery"):
        items = json.loads((ROOT / P[fam]).read_text())["items"]
        tasks += [{**it, "family": fam} for it in rnd.sample(items, 8)]
    from evals.trace_view import compact
    traj = []
    for arm in ("decide-program", "decide-hybrid"):
        p = LAB / "traces" / f"openrouter__nvidia_nemotron-3.5-lightning__{arm}@decide.jsonl"
        latest = {}
        for l in p.read_text().splitlines():
            t = json.loads(l)
            if t.get("type") == "item" and t.get("stop") != "error":
                latest[t["id"]] = compact(t)
        ok = sorted(i for i, t in latest.items() if t["correct"])
        bad = sorted(i for i, t in latest.items() if not t["correct"])
        pick = rnd.sample(ok, min(4, len(ok))) + rnd.sample(bad, 8 - min(4, len(ok)))
        traj += [{**latest[i], "setup": arm} for i in pick]
    return tasks, traj


def stored():
    return [json.loads(l) for l in STORE.read_text().splitlines() if l.strip()] if STORE.exists() else []


async def run(a):
    from agents.evaluator.process_judge import build_process_judge, render as render_traj
    from agents.evaluator.task_audit import build_auditor, render as render_tasks
    from agents.models import make_model
    from evals import ledger
    tasks, traj = sample()
    have = {(r["role"], r["model"], r["item"]) for r in stored() if r.get("verdict")}
    spent, sem = 0.0, asyncio.Semaphore(a.concurrency)
    lock = asyncio.Lock()

    async def call(build, mid, content):
        nonlocal spent
        model = make_model("openrouter:" + mid, 16000)
        tracer, agent = build(model, mid)
        t0, err, res = time.time(), None, None
        try:
            out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": content}]}), a.timeout)
            res = out.get("structured_response")
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"[:200]
        spent += tracer.cost
        ledger.record("evaluator:judge_panel", mid, tracer.cost, tracer.estimated)
        return res, err, tracer.cost, time.time() - t0

    def write(rows):
        with STORE.open("a") as f:
            for r in rows:
                f.write(json.dumps(r, default=str) + "\n")

    async def audit_batch(mid, batch):
        async with sem:
            if spent >= a.max_usd or ledger.remaining() <= 0:
                return
            res, err, cost, secs = await call(build_auditor, mid, render_tasks(batch))
            got = {r.id: r.model_dump() for r in (res.reviews if res else [])}
            async with lock:
                write([{"role": "audit", "model": mid, "item": it["id"], "family": it["family"], "verdict": got.get(it["id"]),
                        "error": err if it["id"] not in got else None, "cost_usd": cost / len(batch), "seconds": secs / len(batch)} for it in batch])

    async def judge_one(mid, t):
        async with sem:
            if spent >= a.max_usd or ledger.remaining() <= 0:
                return
            res, err, cost, secs = await call(build_process_judge, mid, render_traj(t["question"], t["steps"], t["answer"]))
            async with lock:
                write([{"role": "process", "model": mid, "item": f"{t['setup']}|{t['id']}", "passed": t["correct"],
                        "verdict": res.model_dump() if res else None, "error": err, "cost_usd": cost, "seconds": secs}])

    async def jev_task(it):
        from agents.evaluator.jev_judge import task_questions
        ans, cost = await asyncio.to_thread(jev.ask, render_tasks([it]), task_questions())
        v = {k: ans[k] for k in AUDIT_KEYS} | {"dimensions": {"operation": ans.get("operation")},
                                                "confidence": {k: ans.get(f"{k}_confidence") for k in AUDIT_KEYS}}
        async with lock:
            write([{"role": "audit", "model": "typesafe/jev-latest", "item": it["id"], "family": it["family"], "verdict": v,
                    "error": None, "cost_usd": cost, "seconds": None, "answered_by": ans.get("_model")}])

    async def jev_traj(t):
        from agents.evaluator.jev_judge import process_questions
        ans, cost = await asyncio.to_thread(jev.ask, render_traj(t["question"], t["steps"], t["answer"]), process_questions())
        v = {k: ans[k] for k in PROC_KEYS} | {"confidence": {k: ans.get(f"{k}_confidence") for k in PROC_KEYS}}
        async with lock:
            write([{"role": "process", "model": "typesafe/jev-latest", "item": f"{t['setup']}|{t['id']}", "passed": t["correct"],
                    "verdict": v, "error": None, "cost_usd": cost, "seconds": None, "answered_by": ans.get("_model")}])

    jev = None
    jobs = []
    for mid in a.models.split(","):
        if mid == "typesafe/jev-latest":
            from agents.evaluator.jev_judge import Jev
            jev = jev or Jev()
            jobs += [jev_task(it) for it in tasks if ("audit", mid, it["id"]) not in have]
            jobs += [jev_traj(t) for t in traj if ("process", mid, f"{t['setup']}|{t['id']}") not in have]
            continue
        todo = [t for t in tasks if ("audit", mid, t["id"]) not in have]
        jobs += [audit_batch(mid, todo[i:i + 8]) for i in range(0, len(todo), 8)]
        jobs += [judge_one(mid, t) for t in traj if ("process", mid, f"{t['setup']}|{t['id']}") not in have]
    print(f"{len(jobs)} calls to make · ledger ${ledger.spent():.4f}")
    await asyncio.gather(*jobs)
    print(f"panel ${spent:.4f} · ledger ${ledger.spent():.4f}")


def spearman(x, y):
    def ranks(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    if len(x) < 3:
        return None
    rx, ry = ranks(x), ranks(y)
    mx, my = st.mean(rx), st.mean(ry)
    sx = sum((a - mx) ** 2 for a in rx) ** .5
    sy = sum((b - my) ** 2 for b in ry) ** .5
    return round(sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / (sx * sy), 2) if sx and sy else None


def report():
    R = stored()
    tasks, traj = sample()
    n_items = {"audit": len(tasks), "process": len(traj)}
    best = {}
    for r in R:  # the latest verdict per (role, model, item)
        if r.get("verdict") or (r["role"], r["model"], r["item"]) not in best:
            best[(r["role"], r["model"], r["item"])] = r
    models = [m for m in PANEL if any(k[1] == m for k in best)]
    L = ["# Judge panel: cheaper, current models as task auditor and process judge", "",
         "*Generated by `lab/evals/judge_panel.py`: the same prompts, schemas and seeded sample for every model. There is no gold "
         "yet, so agreement is with the rest of the panel (leave-one-out median); the owner's blind ratings decide. Prices are "
         "OpenRouter's per million tokens on 2026-12-08.*", ""]
    for role, keys in (("audit", AUDIT_KEYS), ("process", PROC_KEYS)):
        tot = {m: {k[2]: sum(r["verdict"][x] for x in keys) for k, r in best.items() if k[0] == role and k[1] == m and r.get("verdict")} for m in models}
        L += [f"## {'Task audit (24 tasks)' if role == 'audit' else 'Process judge (16 decision trajectories, half passed)'}", "",
              "| model | valid | $ / item | s / item | mean score | agreement with the panel (Spearman) | " +
              ("operation label = panel's | " if role == "audit" else "passed − failed | ") + "", "|---|---|---|---|---|---|---|"]
        for m in models:
            rows = [r for k, r in best.items() if k[0] == role and k[1] == m]
            ok = [r for r in rows if r.get("verdict")]
            if not rows:
                continue
            items = sorted(tot[m])
            others = [st.median([tot[o][i] for o in models if o != m and i in tot[o]]) if any(i in tot[o] for o in models if o != m) else None for i in items]
            pairs = [(tot[m][i], o) for i, o in zip(items, others) if o is not None]
            rho = spearman([p[0] for p in pairs], [p[1] for p in pairs]) if pairs else None
            if role == "audit":
                lab = {i: r["verdict"]["dimensions"]["operation"] for k, r in best.items() if k[0] == "audit" and k[1] == m and r.get("verdict") for i in [k[2]]}
                agree = []
                for i, v in lab.items():
                    others_l = [best[("audit", o, i)]["verdict"]["dimensions"]["operation"] for o in models if o != m and best.get(("audit", o, i), {}).get("verdict")]
                    if others_l:
                        agree.append(v == Counter(others_l).most_common(1)[0][0])
                extra = f"{sum(agree)}/{len(agree)}" if agree else "—"
            else:
                p = [tot[m][r["item"]] / len(keys) for r in ok if r.get("passed")]
                f = [tot[m][r["item"]] / len(keys) for r in ok if not r.get("passed")]
                extra = f"{st.mean(p) - st.mean(f):+.2f}" if p and f else "—"
            mean = st.mean(tot[m].values()) / len(keys) if tot[m] else None
            L.append(f"| {m} | {len(ok)}/{n_items[role]} | {sum(r.get('cost_usd') or 0 for r in rows) / max(1, len(rows)):.5f} | "
                     f"{st.mean(r.get('seconds') or 0 for r in rows):.1f} | {mean:.2f} | {rho if rho is not None else '—'} | {extra} |" if mean is not None else
                     f"| {m} | 0/{n_items[role]} | — | — | — | — | — |")
        L.append("")
    OUT.write_text("\n".join(L) + "\n")
    try:
        from evals import nav
        nav.stamp()
    except Exception:  # noqa: BLE001
        pass
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", default=",".join(PANEL))
    ap.add_argument("--max-usd", type=float, default=0.45)
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--timeout", type=float, default=180)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if not a.report:
        asyncio.run(run(a))
    report()


if __name__ == "__main__":
    main()
