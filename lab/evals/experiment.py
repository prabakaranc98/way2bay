"""The experiment system: a registry of planned runs, a runner that prices and runs only what is missing, and a status matrix.

    .venv/bin/python lab/evals/experiment.py status                 # free: the matrix, written to lab/results/EXPERIMENTS.md
    .venv/bin/python lab/evals/experiment.py plan X2 X4             # free: what would run, and its estimated cost
    .venv/bin/python lab/evals/experiment.py run X2 X4 --go         # paid: runs the missing cells, models in parallel

The registry is lab/experiments/plan.json: per experiment its question, hypothesis, sources, and steps.
- **eval** step: a bench × arms × models (× repeats) grid, one *cell* per (model, arm, repeat), each with a cap in dollars.
  A cell is done when every item has a row that did not error; errored items run again (run.py's resume).
  A **gate** runs the first few items first and stops the cell if too few were answered (a model that never answers with
  a toolset should not spend the whole cell).
- **judge** step: the discovery judges on a set of arms (lab/evals/judge_discovery.py).
- **author** step: the evaluator agent writes a family of items (lab/evals/author.py); the curator keeps the sound ones.

Cost estimates come from what the same arm and model cost per item before (the ledger), else the model's average on the
same bench family, else a default. Before every cell the runner checks the ledger and the OpenRouter key's remaining
limit and skips what would cross them. Every cell run is logged (lab/experiments/runs.jsonl, logs/), and the matrix is
rewritten after each.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from collections import defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(LAB))

from agents.models import openrouter_key_usage  # noqa: E402
from evals import ledger  # noqa: E402
from evals.run import file_of, label_of  # noqa: E402

PLAN = LAB / "experiments" / "plan.json"
STATE = LAB / "experiments" / "state.json"
RUNS = LAB / "experiments" / "runs.jsonl"
LOGS = LAB / "experiments" / "logs"
OUT = LAB / "results" / "EXPERIMENTS.md"
PY = str(ROOT / ".venv" / "bin" / "python")
JUDGED = LAB / "results" / "judge_discovery.jsonl"
DEFAULT_ITEM_USD = 0.005
RESERVE_USD = 0.25  # never plan into the last quarter dollar of either limit
_lock = threading.Lock()


def plan():
    return json.loads(PLAN.read_text())


def state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save_state(s):
    STATE.write_text(json.dumps(s, indent=1))


def _rows(path):
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


# ------------------------------------------------------------------ cells
def cells(P, exp):
    out = []
    for si, st in enumerate(exp["steps"]):
        if st["kind"] == "eval":
            bench_path = ROOT / P["benches"][st["bench"]]
            for m in st["models"]:
                for arm in st["arms"]:
                    for rep in st.get("reps", [1]):
                        out.append({"exp": exp["id"], "step": si, "kind": "eval", "bench": st["bench"], "bench_path": bench_path,
                                    "model_key": m, "model": P["models"][m], "arm": arm, "rep": rep, "tag": st.get("tag"),
                                    "env": st.get("env", {}), "args": st.get("args", {}), "gate": st.get("gate"), "old_tasks": st.get("old_tasks", False), "override_gate": st.get("override_gate"),
                                    "cap": st["cap_usd"]})
        elif st["kind"] == "judge":
            for m in st["agent_models"]:
                out.append({"exp": exp["id"], "step": si, "kind": "judge", "model_key": m, "model": P["models"][m],
                            "judge": P["models"][st["judge"]], "arms": st["arms"], "set": st["set"], "cap": st["cap_usd"]})
        elif st["kind"] == "author":
            out.append({"exp": exp["id"], "step": si, "kind": "author", "set": st["set"], "model": P["models"][st["model"]],
                        "model_key": st["model"], "per_family": st["per_family"], "cap": st["cap_usd"],
                        "bench_path": ROOT / P["benches"].get(st["set"], "")})
    return out


def key(c):
    if c["kind"] == "eval":
        return f"{c['exp']}|{c['model_key']}|{c['arm']}|r{c['rep']}|{c.get('tag') or ''}"
    if c["kind"] == "judge":
        return f"{c['exp']}|judge|{c['model_key']}|{c['set']}"
    return f"{c['exp']}|author|{c['set']}"


def bench_of(c):
    return json.loads(c["bench_path"].read_text()) if c["bench_path"].exists() else None


def result_path(c, bench):
    a = c["args"]
    from agents.models import MAX_TOKENS
    return file_of(c["model"], label_of(c["arm"], bench, c["rep"], a.get("max_tokens", MAX_TOKENS), a.get("turns"), c.get("tag")))


def status(c):
    """What a cell has: items, done, answered, passed, cost so far; or why it cannot run yet."""
    st = state().get(key(c), {})
    if c["kind"] == "author":
        b = bench_of(c)
        n = len(b["items"]) if b else 0
        return {"n": n, "done": n, "complete": n > 0, "cost": st.get("cost", 0.0), "note": f"{n} items kept" + (" (author ran, kept none)" if st.get("ran") and not n else "")}
    if c["kind"] == "judge":
        tasks = json.loads((ROOT / plan()["benches"]["discovery"]).read_text())["items"]
        prov_rows = {}
        for arm in c["arms"]:
            p = file_of(c["model"], f"{arm}@discovery")
            prov_rows[arm] = {r["id"] for r in _rows(p) if r.get("stop") != "error"}
        need = [t["id"] for t in tasks if sum(t["id"] in prov_rows[a] for a in c["arms"]) >= 2]
        jid = c["judge"].split(":", 1)[1]
        got = [r for r in _rows(JUDGED) if r.get("agent_model") == c["model"] and r.get("judge") == jid and r.get("set") == c["set"] and not r.get("error")]
        missing_arms = [a for a in c["arms"] if len(prov_rows[a]) < len(tasks)]
        return {"n": 2 * len(need), "done": len(got), "complete": len(got) >= 2 * len(tasks) and not missing_arms,
                "cost": sum(r.get("cost_usd", 0) for r in got), "note": ("waiting for " + ", ".join(missing_arms)) if missing_arms else ""}
    bench = bench_of(c)
    if bench is None:
        return {"n": 0, "done": 0, "complete": False, "cost": 0.0, "note": "bench not written yet", "blocked": True}
    items = bench["items"]
    if not items:  # an author step that kept nothing: nothing to run yet, and not "complete"
        return {"n": 0, "done": 0, "complete": False, "cost": 0.0, "note": "bench has no tasks yet", "blocked": True}
    rows = _rows(result_path(c, bench))
    ok = [r for r in rows if r.get("stop") != "error"]
    return {"n": len(items), "done": len(ok), "errors": len(rows) - len(ok), "answered": sum(r.get("answer") not in (None, "") for r in ok),
            "passed": sum(bool(r.get("correct")) for r in ok), "cost": sum(r.get("cost_usd", 0) for r in rows),
            "complete": len(ok) >= len(items) or bool(st.get("gated_out")), "gated_out": bool(st.get("gated_out")),
            "note": st.get("why", "")}


# ------------------------------------------------------------------ cost estimates
_LEDGER = None


def _ledger_means():
    global _LEDGER
    if _LEDGER is None:
        rows = [json.loads(l) for l in ledger.LEDGER.read_text().splitlines() if l.strip()] if ledger.LEDGER.exists() else []
        by = defaultdict(list)
        for r in rows:
            by[(r["who"], r["model"])].append(r["cost_usd"])
        _LEDGER = by
    return _LEDGER


def per_item(c):
    by = _ledger_means()
    mid = c["model"].split(":", 1)[1]
    if c["kind"] == "judge":
        v = by.get(("judge:discovery", c["judge"].split(":", 1)[1]))
        base = sum(v) / len(v) if v else DEFAULT_ITEM_USD
        return base * max(1.0, len(c["arms"]) / 5), "judge history × arms/5"
    v = by.get((f"eval:{c['arm']}", mid))
    if v:
        return sum(v) / len(v), "this arm and model"
    fam = c["arm"].split("-")[0] if "-" in c["arm"] else None
    near = [x for (who, m), xs in by.items() if m == mid and who.startswith("eval:") and (fam is None or who[5:].startswith(fam) or who[5:].startswith("discover")) for x in xs]
    if near:
        return 1.3 * sum(near) / len(near), "model average on the bench family × 1.3"
    return DEFAULT_ITEM_USD, "default"


def estimate(c):
    s = status(c)
    if c["kind"] == "author":
        return (0.0 if s["complete"] else c["cap"]), "cap"
    if s.get("complete") or s.get("blocked") and c["kind"] != "eval":
        return 0.0, "done"
    unit, how = per_item(c)
    if c["kind"] == "eval" and s.get("blocked"):  # a bench still to be written: assume a typical size
        return min(c["cap"], unit * 40), how + "; ~40 items assumed"
    left = (s["n"] - s["done"]) if s["n"] else 0
    if c.get("gate") and s["done"] < c["gate"]["limit"]:
        how += f"; gated at {c['gate']['limit']}"
    return min(c["cap"], unit * left), how


# ------------------------------------------------------------------ running
def budget_left():
    k = openrouter_key_usage() or {}
    key_left = k.get("limit_remaining")
    led = ledger.remaining()
    return min(led, key_left) if key_left is not None else led, {"ledger_left": round(led, 4), "key_left": key_left}


def _log(c, line):
    LOGS.mkdir(parents=True, exist_ok=True)
    with (LOGS / f"{c['exp']}__{c['model_key']}.log").open("a") as f:
        f.write(line)


CELL_TIMEOUT_S = 20 * 60  # a watchdog: a run that hangs (2026-12-08: three runs sat idle for 30-90 minutes with no row written,
# their per-item timeouts never firing) is killed; finished items are kept and the next resume runs the rest


def _sub(c, cmd, env_extra=None):
    env = {**os.environ, **(env_extra or {})}
    _log(c, f"\n### {time.strftime('%Y-%m-%dT%H:%M:%S')} {' '.join(cmd[1:])}\n")
    import signal
    # its own process group, so the watchdog can kill the run and its tool server together (the server's open pipe kept a
    # killed run "alive" to subprocess.run, 2026-12-08)
    p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        out, err = p.communicate(timeout=CELL_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, err = p.communicate()
        _log(c, (out or "") + f"\n[watchdog] killed after {CELL_TIMEOUT_S // 60} minutes; finished items are kept, resume runs the rest\n")
        return 124
    _log(c, (out or "") + ((err or "")[-3000:] if p.returncode else ""))
    return p.returncode


def _record(c, before, after, est, outcome):
    with _lock:
        with RUNS.open("a") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "cell": key(c), "estimate_usd": round(est, 4),
                                "cost_usd": round(after.get("cost", 0) - before.get("cost", 0), 5),
                                "done_before": before.get("done"), "done_after": after.get("done"), "outcome": outcome}) + "\n")


def quality_gate(c):
    """(ok, why): the task-quality gate (lab/evals/audit_tasks.py) for the cell's bench, unless the step measures the old,
    pre-audit tasks on purpose (`"old_tasks": true` in the plan, said in the report)."""
    if c.get("old_tasks"):
        return True, "old tasks, measured on purpose"
    if c.get("override_gate"):
        return True, f"gate overridden: {c['override_gate']}"
    from evals.audit_tasks import gate
    return gate(c["bench"])


def run_eval(c, est):
    before = status(c)
    if before["complete"]:
        return "complete"
    if before.get("blocked"):
        return f"blocked ({before.get('note')})"
    ok, why = quality_gate(c)
    if not ok:
        _record(c, before, before, est, f"held: task-quality gate ({why})")
        return f"held (task-quality gate: {why})"
    left, _ = budget_left()
    if est > left - RESERVE_USD:
        _record(c, before, before, est, f"skipped: estimate ${est:.3f} > budget left ${left:.3f} - reserve")
        return "skipped (budget)"
    a = c["args"]
    base = [PY, "lab/evals/run.py", "--model", c["model"], "--arms", c["arm"], "--bench", str(c["bench_path"]),
            "--max-usd", str(c["cap"]), "--concurrency", str(a.get("concurrency", 4)), "--timeout", str(a.get("timeout", 300))]
    if c["rep"] > 1:
        base += ["--rep", str(c["rep"])]
    if c.get("tag"):
        base += ["--tag", c["tag"]]
    for k_ in ("turns", "max_tokens", "harness"):
        if a.get(k_):
            base += [f"--{k_.replace('_', '-')}", str(a[k_])]
    g = c.get("gate")
    if g and before["done"] < g["limit"]:
        _sub(c, base + ["--limit", str(g["limit"])], c["env"])
        mid = status(c)
        bench = bench_of(c)
        first = {i["id"] for i in bench["items"][: g["limit"]]}
        rows = [r for r in _rows(result_path(c, bench)) if r["id"] in first and r.get("stop") != "error"]
        answered = sum(r.get("answer") not in (None, "") for r in rows)
        if answered < g["min_answered"]:
            with _lock:
                s = state()
                s[key(c)] = {"gated_out": True, "why": f"gate: {answered} of {len(rows)} first items answered (< {g['min_answered']})"}
                save_state(s)
            _record(c, before, mid, est, f"gated out: {answered}/{len(rows)} answered")
            return "gated out"
    _sub(c, base, c["env"])
    after = status(c)
    _record(c, before, after, est, "complete" if after["complete"] else f"partial {after['done']}/{after['n']}")
    return "complete" if after["complete"] else "partial"


def run_judge(c, est):
    before = status(c)
    if before["complete"] or before.get("note", "").startswith("waiting"):
        return before.get("note") or "complete"
    left, _ = budget_left()
    if est > left - RESERVE_USD:
        return "skipped (budget)"
    _sub(c, [PY, "lab/evals/judge_discovery.py", "--agent-model", c["model"], "--judge", c["judge"], "--arms", ",".join(c["arms"]),
             "--set", c["set"], "--max-usd", str(c["cap"])])
    after = status(c)
    _record(c, before, after, est, "complete" if after["complete"] else f"partial {after['done']}/{after['n']}")
    return "complete" if after["complete"] else "partial"


def run_author(c, est):
    before = status(c)
    if before["complete"]:
        return "complete"
    left, _ = budget_left()
    if est > left - RESERVE_USD:
        return "skipped (budget)"
    spent0 = ledger.spent()
    _sub(c, [PY, "lab/evals/author.py", "--set", c["set"], "--model", c["model"], "--per-family", str(c["per_family"]), "--max-usd", str(c["cap"])])
    with _lock:
        s = state()
        s[key(c)] = {"ran": True, "cost": round(ledger.spent() - spent0, 5)}
        save_state(s)
    after = status(c)
    _record(c, before, after, est, after["note"])
    return after["note"]


def run(ids, go):
    P = plan()
    exps = [e for e in P["experiments"] if e["id"] in ids]
    todo = [(c, *estimate(c)) for e in exps for c in cells(P, e)]
    left, lim = budget_left()
    print(f"budget: ledger left ${lim['ledger_left']:.3f} · key left {lim['key_left']} · planning reserve ${RESERVE_USD}")
    total = 0.0
    for c, est, how in todo:
        s = status(c)
        total += est
        print(f"  {key(c):58s} {s['done']:>3}/{s['n']:<3} est ${est:.3f}  ({how}){'  ' + s['note'] if s.get('note') else ''}")
    print(f"estimated total ${total:.3f} of ${left:.3f} left")
    if not go:
        return
    for e in exps:  # experiments in order; inside one, the steps in order; inside a step, models in parallel
        for si in sorted({c["step"] for c, _, _ in todo if c["exp"] == e["id"]}):
            group = [(c, est) for c, est, _ in todo if c["exp"] == e["id"] and c["step"] == si]
            by_model = defaultdict(list)
            for c, est in group:
                by_model[c["model_key"]].append((c, est))

            def worker(items):
                for c, est in items:
                    fn = {"eval": run_eval, "judge": run_judge, "author": run_author}[c["kind"]]
                    if c["kind"] == "eval":
                        est = estimate(c)[0]  # re-estimate: an author step may just have written the bench
                    out = fn(c, est)
                    print(f"  [{time.strftime('%H:%M:%S')}] {key(c)} → {out}", flush=True)
                    with _lock:
                        write_report()
            ts = [threading.Thread(target=worker, args=(v,)) for v in by_model.values()]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
    write_report()
    print(f"ledger ${ledger.spent():.4f} · key {openrouter_key_usage()}")


# ------------------------------------------------------------------ the matrix
def _cell_text(s, c):
    if s.get("blocked"):
        return "· (bench pending)"
    if c["kind"] == "author":
        return f"{s['n']} items" if s["n"] else "·"
    if c["kind"] == "judge":
        return f"{s['done']}/{s['n']} verdicts · ${s['cost']:.3f}" + (f" · {s['note']}" if s.get("note") else "")
    if s.get("gated_out"):
        return f"✗ gated out ({s['answered']}/{s['done']} answered)"
    mark = "✓" if s["complete"] else ("◐" if s["done"] else "·")
    if not s["done"]:
        return "·"
    return f"{mark} {s['done']}/{s['n']} · pass {s['passed']} · ans {s['answered']} · ${s['cost']:.3f}"


def write_report():
    P = plan()
    k = openrouter_key_usage() or {}
    L = ["# Experiments: the registry and its status", "",
         f"*Generated by `lab/evals/experiment.py status` on {time.strftime('%Y-%m-%d %H:%M')}. The registry is "
         "[plan.json](../experiments/plan.json); each cell is one model × setup (× repeat) on one bench. ✓ every item has a row, "
         "◐ partly run, · not run, ✗ stopped by its gate (too few answers on the first items). pass = the checker passed; "
         "ans = an answer was given; $ = what the rows cost.*", "",
         f"**Budget.** Ledger ${ledger.spent():.2f} of ${ledger.cap():.2f}; OpenRouter key {k.get('usage', 0):.2f} of {k.get('limit')} "
         f"used ({k.get('limit_remaining', 0):.2f} left).", "",
         "| Exp | Title | Cells done | Spent | Est. to finish |", "|---|---|---|---|---|"]
    detail = []
    for e in P["experiments"]:
        cs = cells(P, e)
        ss = [status(c) for c in cs]
        est = sum(estimate(c)[0] for c in cs)
        L.append(f"| [{e['id']}](#{e['id'].lower()}) | {e['title']} | {sum(s['complete'] for s in ss)}/{len(cs)} | "
                 f"${sum(s.get('cost', 0) for s in ss):.3f} | ${est:.3f} |")
        detail += ["", f"## {e['id']}", "", f"**{e['title']}.** {e['question']}", "",
                   f"- **Hypothesis:** {e['hypothesis']}", f"- **Whose unknown:** {e['unknown']}",
                   f"- **Sources:** {'; '.join(e['sources'])}" + (f"\n- **After:** {', '.join(e['after'])}" if e.get("after") else ""), ""]
        for si, st in enumerate(e["steps"]):
            sc = [(c, s) for c, s in zip(cs, ss) if c["step"] == si]
            if st["kind"] == "eval":
                cols = [m for m in st["models"]]
                reps = st.get("reps", [1])
                head = f"*{st['bench']} bench" + (f", variant `{st['tag']}`" if st.get("tag") else "") + \
                       (f", repeats {reps}" if reps != [1] else "") + f"; cap ${st['cap_usd']:.2f} per cell" + \
                       (f"; gate: {st['gate']['min_answered']} answers in the first {st['gate']['limit']}" if st.get("gate") else "") + "*"
                detail += [head, "", "| Setup | " + " | ".join(f"{m}" + (f" r{r}" if reps != [1] else "") for m in cols for r in reps) + " |",
                           "|---|" + "---|" * (len(cols) * len(reps))]
                for arm in st["arms"]:
                    row = []
                    for m in cols:
                        for r in reps:
                            c, s = next((c, s) for c, s in sc if c["model_key"] == m and c["arm"] == arm and c["rep"] == r)
                            row.append(_cell_text(s, c))
                    detail.append(f"| {arm} | " + " | ".join(row) + " |")
                detail.append("")
            else:
                for c, s in sc:
                    what = (f"*{st['kind']}: {c['set']} set, judge {c['judge'].split('/')[-1]}, agent {c['model_key']}*" if st["kind"] == "judge"
                            else f"*author: the evaluator ({c['model_key']}) writes the {c['set']} family, {c['per_family']} per kind*")
                    detail += [what + f" — {_cell_text(s, c)}", ""]
    runs = _rows(RUNS)[-15:]
    if runs:
        detail += ["## Run log (last 15 cell runs)", "", "| Time | Cell | Estimate | Cost | Done | Outcome |", "|---|---|---|---|---|---|"]
        detail += [f"| {r['t']} | `{r['cell']}` | ${r['estimate_usd']:.3f} | ${r['cost_usd']:.4f} | {r['done_before']}→{r['done_after']} | {r['outcome']} |" for r in runs]
    OUT.write_text("\n".join(L + detail) + "\n")
    try:
        from evals import nav
        nav.stamp()
    except Exception:  # noqa: BLE001
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["status", "plan", "run"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--go", action="store_true", help="really run (paid); without it, run only prints the plan")
    a = ap.parse_args()
    if a.cmd == "status":
        write_report()
        print(OUT.read_text()[:4000])
        return
    ids = a.ids or [e["id"] for e in plan()["experiments"]]
    run(ids, go=(a.cmd == "run" and a.go))


if __name__ == "__main__":
    main()
