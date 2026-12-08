"""Process evaluation: how agents worked, not only whether they passed. Measures from the traces by code (free) and the
process judge on a sample (paid, capped).

    .venv/bin/python lab/evals/process_eval.py                                # free: code measures for every run
    .venv/bin/python lab/evals/process_eval.py --judge --sample "decide:nvidia/nemotron-3.5-lightning:decide-program,decide-hybrid" --max-usd 0.05

Code measures, per run (lab/PRACTICES.md [AE] trajectory match, [T] read transcripts and count errors):
- **grounded:** share of the names in the final answer (picks, stations, places) that appear in some tool output the agent
  saw: an answer built from observations, not from memory;
- **recovered:** after a tool call that errored or returned nothing, share of times the next call changed its arguments;
- **reference ops:** for tasks with a reference program, share of its operations (route, reach, near, count_near,
  pareto, ...) the agent's own programs used: an unordered superset match on operations;
- **answered:** ended with an answer rather than a limit.
The judge (lab/agents/evaluator/process_judge.py) rates understanding, plan, grounding, adaptation and honesty on anchored
1-5 scales, blind to the checker's verdict. The report sets both beside pass: lucky passes (passed, judged grounding ≤ 2)
and near misses (failed, every judged scale ≥ 4) are the cases worth reading.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(LAB))

from agents.baygeo.agent import system_of  # noqa: E402
from evals.trace_view import compact  # noqa: E402

OUT = LAB / "results" / "PROCESS_EVAL.md"
STORE = LAB / "results" / "process_judge.jsonl"
NAME_KEYS = {"name", "choice", "options", "station", "stations", "stops", "neighborhood", "city", "company", "companies"}


def names_in(ans, under=False):
    out = []
    if isinstance(ans, dict):
        for k, v in ans.items():
            out += names_in(v, under or k in NAME_KEYS)
    elif isinstance(ans, list):
        for v in ans:
            out += names_in(v, under)
    elif isinstance(ans, str) and under and 3 <= len(ans) <= 80:
        out.append(ans)
    return out


def empty(output: str) -> bool:
    o = (output or "").replace(" ", "")
    return '"count":0' in o or '"results":[]' in o or o in ("", "[]", "{}")


def measures(t, item):
    steps = t["steps"]
    tools = [s for s in steps if s["k"] == "tool"]
    seen = " ".join(str(s.get("output") or "") for s in tools).lower()
    names = names_in(t.get("answer"))
    grounded = (sum(1 for n in names if n.lower() in seen) / len(names)) if (names and tools) else None
    bad = [i for i, s in enumerate(tools[:-1]) if s.get("error") or empty(s.get("output"))]
    recovered = (sum(1 for i in bad if json.dumps(tools[i + 1].get("args"), sort_keys=True, default=str) != json.dumps(tools[i].get("args"), sort_keys=True, default=str)) / len(bad)) if bad else None
    ref = {s["op"] for s in (item or {}).get("reference_program") or [] if isinstance(s, dict) and s.get("op")}
    used = {s.get("op") for x in tools if x["name"] == "discover" for s in ((x.get("args") or {}).get("steps") or []) if isinstance(s, dict)}
    ref_ops = (len(ref & used) / len(ref)) if (ref and any(x["name"] == "discover" for x in tools)) else None
    return {"grounded": grounded, "recovered": recovered, "ref_ops": ref_ops, "answered": t.get("stop") == "answer", "passed": t["correct"]}


def load_items():
    P = json.loads((LAB / "experiments" / "plan.json").read_text())["benches"]
    items = {}
    for path in P.values():
        if (ROOT / path).exists():
            for it in json.loads((ROOT / path).read_text())["items"]:
                items.setdefault(it["id"], it)
    return items


def runs():
    for p in sorted((LAB / "traces").glob("openrouter__*.jsonl")):
        _, mid, label = p.stem.split("__")
        arm, _, fam = label.partition("@")
        latest = {}
        for l in p.read_text().splitlines():
            if l.strip():
                t = json.loads(l)
                if t.get("type") == "item" and t.get("stop") != "error":
                    latest[t["id"]] = t
        yield (fam or "qa"), mid.replace("_", "/", 1), arm, {i: compact(t) for i, t in latest.items()}


def judge_jev(a, items):
    """The same rubric through Jev (score questions over five ordered levels): every trajectory in the sample, cheaply."""
    from agents.evaluator.jev_judge import Jev, process_questions
    from agents.evaluator.process_judge import render
    jev, jid = Jev(), "typesafe/jev-latest"
    done = {(r["model"], r["setup"], r["item"], r["judge"]) for r in map(json.loads, STORE.read_text().splitlines()) if r.get("verdict")} if STORE.exists() else set()
    want = None if a.sample == "all" else [tuple(x.split(":")[:2]) + (s_,) for x in a.sample.split(";") for s_ in x.split(":")[2].split(",")]
    spent, n = 0.0, 0
    with STORE.open("a") as f:
        for fam, mid, arm, T in runs():
            if want is not None and (fam, mid, arm) not in want:
                continue
            for t in T.values():
                if (mid, arm, t["id"], jid) in done:
                    continue
                ans, cost = jev.ask(render(t["question"], t["steps"], t["answer"]), process_questions())
                spent += cost
                n += 1
                v = {k: ans[k] for k in ("understanding", "plan", "grounding", "adaptation", "honesty")}
                v |= {"went_well": "", "went_wrong": "", "confidence": {k: ans.get(f"{k}_confidence") for k in v}}
                f.write(json.dumps({"model": mid, "setup": arm, "item": t["id"], "judge": jid, "verdict": v, "error": None,
                                    "passed": t["correct"], "cost_usd": cost, "family": fam}) + "\n")
    print(f"Jev judged {n} trajectories: ${spent:.4f} ({jev.tokens:,} input tokens; TypeSafe, not the OpenRouter ledger)")


async def judge(a, items):
    from agents.evaluator.process_judge import build_process_judge, render
    from agents.models import make_model
    from evals import ledger
    model, jid = make_model(a.model, 16000), a.model.split(":", 1)[1]
    done = {(r["model"], r["setup"], r["item"], r["judge"]) for r in map(json.loads, STORE.read_text().splitlines()) if r.get("verdict")} if STORE.exists() else set()
    want = []
    for spec in a.sample.split(";"):
        fam, model_id, setups = spec.split(":")
        want += [(fam, model_id, s) for s in setups.split(",")]
    todo = []
    for fam, mid, arm, T in runs():
        if (fam, mid, arm) in want:
            todo += [(mid, arm, t) for t in T.values() if (mid, arm, t["id"], jid) not in done]
    print(f"{len(todo)} trajectories to judge · ledger ${ledger.spent():.4f}")
    spent, sem = 0.0, asyncio.Semaphore(a.concurrency)

    async def one(mid, arm, t):
        nonlocal spent
        async with sem:
            if spent >= a.max_usd or ledger.remaining() <= 0:
                return
            tracer, agent = build_process_judge(model, jid)
            v, err = None, None
            try:
                out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": render(t["question"], t["steps"], t["answer"])}]}), a.timeout)
                v = out.get("structured_response")
            except Exception as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {e}"[:200]
            spent += tracer.cost
            ledger.record("judge:process", jid, tracer.cost, tracer.estimated, item=t["id"])
            with STORE.open("a") as f:
                f.write(json.dumps({"model": mid, "setup": arm, "item": t["id"], "judge": jid, "verdict": v.model_dump() if v else None,
                                    "error": err, "passed": t["correct"], "cost_usd": tracer.cost}) + "\n")

    await asyncio.gather(*(one(*x) for x in todo))
    print(f"process judge ${spent:.4f} · ledger ${ledger.spent():.4f}")


def report(items):
    rows = defaultdict(list)
    for fam, mid, arm, T in runs():
        for t in T.values():
            rows[(fam, mid, arm)].append(measures(t, items.get(t["id"])))
    m = lambda xs: f"{st.mean(xs):.2f}" if xs else "—"  # noqa: E731
    L = ["# Process evaluation: how agents worked", "",
         "*Generated by `lab/evals/process_eval.py`. Code measures for every traced run; the process judge (blind to the "
         "checker) on a sample. **grounded** = share of names in the final answer that appear in a tool output the agent saw; "
         "**recovered** = after an error or an empty result, share of next calls that changed; **ref ops** = share of the "
         "reference program's operations the agent's programs used; **pass** = the checker.*", ""]
    for fam in sorted({k[0] for k in rows}):
        L += [f"## {fam}", "", "| setup | model | runs | pass | answered | grounded | recovered | ref ops |", "|---|---|---|---|---|---|---|---|"]
        for (f_, mid, arm), R in sorted(rows.items()):
            if f_ != fam:
                continue
            g = [r["grounded"] for r in R if r["grounded"] is not None]
            rc = [r["recovered"] for r in R if r["recovered"] is not None]
            ro = [r["ref_ops"] for r in R if r["ref_ops"] is not None]
            L.append(f"| {system_of(arm)[0]} | {mid.split('/')[-1]} | {len(R)} | {sum(r['passed'] for r in R)} | {sum(r['answered'] for r in R)} | "
                     f"{m(g)} | {m(rc)} | {m(ro)} |")
        L.append("")
    J = [json.loads(l) for l in STORE.read_text().splitlines()] if STORE.exists() else []
    J = [j for j in J if j.get("verdict")]
    if J:
        keys = ["understanding", "plan", "grounding", "adaptation", "honesty"]
        L += ["## The process judges", "", "Uncalibrated until the owner rates a sample. DeepSeek V4.1 Flash is an LLM judge reading the "
              "trajectory; Jev is a typed decision model answering each scale as a score question over five ordered levels (an "
              "expected score with a confidence).", ""]
        by = defaultdict(list)
        for j in J:
            by[(j["judge"], j["setup"], j["model"])].append(j)
        cur = None
        for (jn, arm, mid), js in sorted(by.items()):
            if jn != cur:
                cur = jn
                L += ["", f"**{jn}**", "", "| family | setup | model | n | " + " | ".join(keys) + " | passed: mean · failed: mean |",
                      "|---|---|---|---|" + "---|" * len(keys) + "---|"]
            tot = lambda j: sum(j["verdict"][k] for k in keys) / len(keys)  # noqa: E731
            p, f = [tot(j) for j in js if j["passed"]], [tot(j) for j in js if not j["passed"]]
            fam = {"decide": "decide", "discover": "discovery"}.get(arm.split("-")[0], "qa/life")
            L.append(f"| {fam} | {system_of(arm)[0]} | {mid.split('/')[-1]} | {len(js)} | " + " | ".join(m([j['verdict'][k] for j in js]) for k in keys) +
                     f" | {m(p)} · {m(f)} |")
        lucky = [j for j in J if j["passed"] and j["verdict"]["grounding"] <= 2 and "jev" not in j["judge"]]
        near = [j for j in J if not j["passed"] and min(j["verdict"][k] for k in keys) >= 4 and "jev" not in j["judge"]]
        L += ["", f"**Lucky passes** (passed, judged grounding ≤ 2, LLM judge): {len(lucky)}. **Near misses** (failed, every scale ≥ 4): {len(near)}.", ""]
        for j in (lucky[:3] + near[:3]):
            L.append(f"- `{j['item']}` · {system_of(j['setup'])[0]} · {'passed' if j['passed'] else 'failed'}: went wrong: {j['verdict']['went_wrong']}")
    OUT.write_text("\n".join(L) + "\n")
    try:
        from evals import nav
        nav.stamp()
    except Exception:  # noqa: BLE001
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--judge", action="store_true")
    ap.add_argument("--sample", default="decide:nvidia/nemotron-3.5-lightning:decide-program,decide-hybrid")
    ap.add_argument("--model", default="openrouter:upstage/solar-pro-4-contributor")  # judge panel 2026-12-08: $0.0003 per
    # trajectory, 16/16 valid, passes vs failures +0.95 (the panel's widest); DeepSeek and Jev kept as second raters
    ap.add_argument("--max-usd", type=float, default=0.05)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args()
    items = load_items()
    if a.judge:
        if a.model.startswith("typesafe/"):
            judge_jev(a, items)
        else:
            asyncio.run(judge(a, items))
    report(items)
    print(OUT.read_text()[:1500])


if __name__ == "__main__":
    main()
