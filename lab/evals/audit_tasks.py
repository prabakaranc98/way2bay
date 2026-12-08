"""Task quality: how realistic, varied and checkable are way2bay-Bench's tasks? The auditor agent's ratings beside measures
computed from the texts, and the coverage of the task dimensions (lab/evals/dimensions.py) across every family.

    .venv/bin/python lab/evals/audit_tasks.py --benches all --max-usd 0.25         # paid: the auditor on tasks not yet audited
    .venv/bin/python lab/evals/audit_tasks.py --report                             # free: rewrite the report from what is stored

Writes lab/results/task_audit.jsonl (one review per task, keyed by the task text's hash and the auditor, so edited tasks
are audited again) and lab/results/TASK_AUDIT.md. Computed from the texts, with no model:
- **template similarity**: each task's highest word-trigram overlap (Jaccard) with another task of the same family, after
  numbers and capitalised names are masked; near 1 = the same sentence with other names;
- **boilerplate share**: the share of a task's sentences that appear (masked) in at least a fifth of its family's tasks;
- **words** per task.
The quality gate (`gate()`) is what the experiment runner checks before agents run on a bench.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(LAB))

from evals.dimensions import DIMENSIONS, SCALES  # noqa: E402

PLAN = LAB / "experiments" / "plan.json"
STORE = LAB / "results" / "task_audit.jsonl"
OUT = LAB / "results" / "TASK_AUDIT.md"
GATE = {"clarity": 3.5, "need": 3.0}  # a bench's mean before agents run on it (stated 2026-12-08, before any audit)
PRIMARY = "openai/gpt-6-luna"  # the auditor the gate and the report use (judge panel 2026-12-08: valid 24/24, agreement with
# the panel 0.82 vs Haiku's 0.61; lab/results/JUDGE_PANEL.md); Haiku and Jev are kept as second raters. Earlier (2026-12-08:
# HY4 Flash and Solar Mini 4.5 tried on 16 tasks: HY4 ~3x the cost per task with reasoning and one failed batch; Solar
# near-free but its dimension labels agreed with Haiku on 1 of 10. Calibration against the owner decides later.)


def benches(names="all"):
    P = json.loads(PLAN.read_text())["benches"]
    keep = list(P) if names == "all" else names.split(",")
    out = {}
    for k in keep:
        p = ROOT / P[k]
        if p.exists() and k != "qa":  # qa-0.1.1 supersedes the frozen v0.1 texts (same questions, fixed golds)
            out[k] = json.loads(p.read_text())["items"]
    return out


def h(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def task_text(it):
    """What the auditor rates: the text, plus the profile and house rules for v2 tasks (so an edit to either re-audits)."""
    return it["text"] + ("\n" + it["profile"] + "\n" + it.get("priorities", "") + "\n" + it.get("assumptions", "") if it.get("profile") else "")


def stored():
    return [json.loads(l) for l in STORE.read_text().splitlines() if l.strip()] if STORE.exists() else []


# ------------------------------------------------------------------ measures from the text
def _mask(text):
    text = re.sub(r"\{.*\}", " ", text, flags=re.S)  # the answer-format line is shared by design; leave it out
    text = re.sub(r"\d[\d,.:]*", "#", text)
    return re.sub(r"\b[A-Z][\w'’.-]*", "N", text)


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.?!])\s+|\n+", _mask(text)) if len(s.split()) >= 4]


def text_measures(items):
    grams = {}
    words_of = lambda it: it.get("request") or it["text"]  # noqa: E731  three-part tasks: the person's words, not the shared answer format
    for it in items:
        w = _mask(words_of(it)).lower().split()
        grams[it["id"]] = {tuple(w[i:i + 3]) for i in range(len(w) - 2)}
    sent_freq = Counter(s for it in items for s in set(_sentences(words_of(it))))
    out = {}
    for it in items:
        g = grams[it["id"]]
        sim = max((len(g & grams[o]) / len(g | grams[o]) for o in grams if o != it["id"] and (g | grams[o])), default=0.0)
        ss = _sentences(words_of(it))
        boiler = sum(1 for s in ss if sent_freq[s] >= max(2, len(items) / 5)) / len(ss) if ss else 0.0
        out[it["id"]] = {"similarity": round(sim, 3), "boilerplate": round(boiler, 3), "words": len(words_of(it).split())}
    return out


# ------------------------------------------------------------------ the auditor
def audit_jev(a):
    """The same tasks through Jev (a typed decision model): rubric scales as score questions, dimensions as choices."""
    from agents.evaluator.jev_judge import Jev, task_questions
    from agents.evaluator.task_audit import render
    jev, mid = Jev(), "typesafe/jev-latest"
    done = {(r["bench"], r["id"], r["hash"], r["auditor"]) for r in stored() if r.get("review")}
    todo = [(b, it) for b, items in benches(a.benches).items() for it in items if (b, it["id"], h(task_text(it)), mid) not in done]
    print(f"{len(todo)} tasks for Jev")
    spent = 0.0
    with STORE.open("a") as f:
        for b, it in todo:
            ans, cost = jev.ask(render([{**it, "family": b}]), task_questions())
            spent += cost
            rv = {k: ans[k] for k in SCALES} | {"dimensions": {d: ans.get(d) for d in DIMENSIONS},
                                                 "confidence": {k: ans.get(f"{k}_confidence") for k in SCALES},
                                                 "problems": [], "as_a_person_would_ask": ""}
            f.write(json.dumps({"bench": b, "id": it["id"], "hash": h(task_text(it)), "auditor": mid, "review": rv, "error": None,
                                "cost_usd": round(cost, 8), "answered_by": ans.get("_model")}) + "\n")
    print(f"Jev audit ${spent:.5f} ({jev.tokens:,} input tokens; billed by TypeSafe, not the OpenRouter ledger)")


async def audit(a):
    from agents.evaluator.task_audit import build_auditor, render
    from agents.models import make_model
    from evals import ledger
    model, mid = make_model(a.model, 16000), a.model.split(":", 1)[1]
    done = {(r["bench"], r["id"], r["hash"], r["auditor"]) for r in stored() if r.get("review")}
    todo = []
    for b, items in benches(a.benches).items():
        if a.per_skill:  # a stratified sample for large families
            by = defaultdict(list)
            for it in items:
                by[it.get("skill")].append(it)
            items = [x for v in by.values() for x in v[: a.per_skill]]
        todo += [(b, it) for it in items if (b, it["id"], h(task_text(it)), mid) not in done]
    batches = [todo[i:i + a.batch] for i in range(0, len(todo), a.batch)]
    print(f"{len(todo)} tasks to audit in {len(batches)} calls · ledger ${ledger.spent():.4f}")
    spent, sem = 0.0, asyncio.Semaphore(a.concurrency)

    async def one(batch):
        nonlocal spent
        async with sem:
            if spent >= a.max_usd or ledger.remaining() <= 0:
                return
            tracer, agent = build_auditor(model, mid)
            err, res = None, None
            try:
                out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": render([{**it, "family": b} for b, it in batch])}]}), a.timeout)
                res = out.get("structured_response")
            except Exception as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {e}"[:300]
            spent += tracer.cost
            ledger.record("evaluator:task_audit", mid, tracer.cost, tracer.estimated)
            got = {r.id: r.model_dump() for r in (res.reviews if res else [])}
            with STORE.open("a") as f:
                for b, it in batch:
                    rv = got.get(it["id"])
                    f.write(json.dumps({"bench": b, "id": it["id"], "hash": h(task_text(it)), "auditor": mid, "review": rv,
                                        "error": err if rv is None else None, "cost_usd": round(tracer.cost / len(batch), 7)}) + "\n")
            print(f"  {len(got)}/{len(batch)} reviewed ${tracer.cost:.4f} {err or ''}", flush=True)

    await asyncio.gather(*(one(b_) for b_ in batches))
    print(f"audit run ${spent:.4f} · ledger ${ledger.spent():.4f}")


# ------------------------------------------------------------------ the gate and the report
def latest(auditor=PRIMARY):
    """The newest successful review of each task's current text by one auditor, by bench."""
    cur = {(b, it["id"]): h(task_text(it)) for b, items in benches().items() for it in items}
    rev = {}
    for r in stored():
        if r.get("review") and r.get("auditor") == auditor and cur.get((r["bench"], r["id"])) == r["hash"]:
            rev[(r["bench"], r["id"])] = r
    return rev


def gate(bench: str):
    """(ok, why): may agents run on this bench? Every task audited for its current text and the means meet GATE."""
    items = benches(bench).get(bench, [])
    if not items:
        return False, "no tasks yet"
    rev = latest()
    got = [rev[(bench, it["id"])]["review"] for it in items if (bench, it["id"]) in rev]
    if len(got) < len(items):
        return False, f"{len(items) - len(got)} of {len(items)} tasks not audited"
    means = {k: st.mean(r[k] for r in got) for k in GATE}
    bad = [f"{k} {means[k]:.2f} < {v}" for k, v in GATE.items() if means[k] < v]
    return (not bad), ("; ".join(bad) if bad else "passes: " + ", ".join(f"{k} {means[k]:.2f}" for k in GATE))


def report():
    B = benches()
    rev = latest()
    tm = {b: text_measures(items) for b, items in B.items()}
    L = ["# Task quality: realistic, varied, checkable?", "",
         "*Generated by `lab/evals/audit_tasks.py`. The auditor agent (a model family different from every agent and task writer) "
         "labels each task on the dimensions of `lab/evals/dimensions.py` and rates it on four anchored 1-5 scales; the measures "
         "from the text need no model. The auditor is uncalibrated until the owner rates a sample blind. "
         f"Quality gate before agents run on a new bench: mean clarity ≥ {GATE['clarity']} and mean need ≥ {GATE['need']}.*", "",
         "| Family | Tasks | Audited | Need | Voice | Clarity | Value | Template similarity (median) | Boilerplate share (mean) | Words (median) | Gate |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for b, items in B.items():
        rs = [rev[(b, it["id"])]["review"] for it in items if (b, it["id"]) in rev]
        m = lambda k: f"{st.mean(r[k] for r in rs):.2f}" if rs else "—"  # noqa: E731
        T = tm[b].values()
        ok, why = gate(b)
        L.append(f"| {b} | {len(items)} | {len(rs)} | {m('need')} | {m('voice')} | {m('clarity')} | {m('value')} | "
                 f"{st.median(t['similarity'] for t in T):.2f} | {st.mean(t['boilerplate'] for t in T):.0%} | {st.median(t['words'] for t in T):.0f} | "
                 f"{'✓' if ok else '✗ ' + why} |")
    jr = latest("typesafe/jev-latest")
    if jr:
        L += ["", "**Second rater: Jev** (a typed decision model: each scale is a score question with five ordered levels, so it "
              "returns an expected score and a confidence from 0 to 1; low confidence marks tasks worth a human look):", "",
              "| Family | Rated | Need | Voice | Clarity | Value | Mean confidence | Agreement with the primary auditor (Spearman, total) |",
              "|---|---|---|---|---|---|---|---|"]
        for b, items in B.items():
            js = [(jr[(b, it["id"])]["review"], rev.get((b, it["id"]), {}).get("review")) for it in items if (b, it["id"]) in jr]
            if not js:
                continue
            mm = lambda k: f"{st.mean(x[0][k] for x in js):.2f}"  # noqa: E731
            conf = st.mean(st.mean(v for v in x[0]["confidence"].values() if v is not None) for x in js)
            pairs = [(sum(x[0][k] for k in SCALES), sum(x[1][k] for k in SCALES)) for x in js if x[1]]
            from evals.judge_panel import spearman
            rho = spearman([p_[0] for p_ in pairs], [p_[1] for p_ in pairs]) if len(pairs) >= 3 else None
            L.append(f"| {b} | {len(js)} | {mm('need')} | {mm('voice')} | {mm('clarity')} | {mm('value')} | {conf:.2f} | {rho if rho is not None else '—'} |")
    L += ["", "Scales: " + "; ".join(f"**{k}**: {q}" for k, (q, _) in SCALES.items()), ""]
    allr = [(b, r["review"]) for (b, _), r in rev.items()]
    if allr:
        L += ["## Coverage of the task dimensions", "",
              "How many audited tasks of each family take each value (one value per task per dimension). Values no family "
              "covers are the gaps the next tasks should fill.", ""]
        gaps = []
        for d, spec in DIMENSIONS.items():
            fams = list(B)
            L += [f"**{d}** ({spec['about']})", "", "| value | " + " | ".join(fams) + " | all |", "|---|" + "---|" * (len(fams) + 1)]
            for v in spec["values"]:
                c = [sum(1 for b_, r in allr if b_ == b and r["dimensions"][d] == v) for b in fams]
                if sum(c) == 0:
                    gaps.append(f"{d} = {v} ({spec['values'][v]})")
                L.append(f"| {v} | " + " | ".join(str(x) if x else "·" for x in c) + f" | {sum(c)} |")
            L.append("")
        L += ["## Gaps: dimension values no task covers", ""] + [f"- {g}" for g in gaps] + [""]
        L += ["## Problems the auditor names most often", ""]
        for b in B:
            pc = Counter(p.strip().lower().rstrip(".") for b_, r in allr if b_ == b for p in r.get("problems") or [])
            if pc:
                L.append(f"- **{b}**: " + "; ".join(f"{p} ({n})" for p, n in pc.most_common(8)))
        L += ["", "## The least realistic tasks, and how a person would ask instead", ""]
        for b, items in B.items():
            rs = sorted(((rev[(b, it["id"])]["review"], it) for it in items if (b, it["id"]) in rev), key=lambda x: x[0]["need"] + x[0]["voice"])[:2]
            for r, it in rs:
                txt = re.sub(r"\s+", " ", it["text"])
                L += [f"**{b} · {it['id']}** (need {r['need']}, voice {r['voice']}, clarity {r['clarity']}, value {r['value']}): "
                      f"{'; '.join(r.get('problems') or [])}", "",
                      f"> {txt[:420]}{'…' if len(txt) > 420 else ''}", "", f"*As a person would ask:* {r['as_a_person_would_ask']}", ""]
    OUT.write_text("\n".join(L) + "\n")
    (LAB / "results" / "task_audit_summary.json").write_text(json.dumps(
        {b: {"gate": gate(b), "text": {k: st.mean(t[k] for t in tm[b].values()) for k in ("similarity", "boilerplate", "words")}} for b in B}, indent=1))
    try:
        from evals import nav
        nav.stamp()
    except Exception:  # noqa: BLE001
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--benches", default="all")
    ap.add_argument("--model", default="openrouter:openai/gpt-6-luna")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--per-skill", type=int, default=None, help="audit at most this many tasks per skill (a stratified sample)")
    ap.add_argument("--max-usd", type=float, default=0.25)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--report", action="store_true", help="only rewrite the report (free)")
    a = ap.parse_args()
    if not a.report:
        if a.model.startswith("typesafe/"):
            audit_jev(a)
        else:
            asyncio.run(audit(a))
    report()
    print(OUT.read_text()[:2500])


if __name__ == "__main__":
    main()
