"""Decision family (way2bay-Bench, X4): who chooses on the Pareto frontier, and how they miss. No model calls.

    .venv/bin/python lab/evals/analyze_decide.py    # writes lab/results/ANALYSIS_DECIDE.md and analysis_decide.json

Per model and setup: pass (feasible and on the frontier; for list tasks precision >= 0.8 and recall >= 0.6) with a
Wilson interval; how each failure happened (no answer, not a station, breaks a limit, beaten on every objective by a
named candidate, list too loose or too short); frontier precision and recall on list tasks; cost and calls per task;
and paired McNemar tests of the program setup against every other on the same tasks.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from evals.analyze_discovery import _binom2, wilson  # noqa: E402

BENCH = LAB / "data" / "baygeobench_decide_candidates.json"
ARMS = ["decide-memory", "decide-search", "decide-hybrid", "decide-kgrag", "decide-graph", "decide-analyst", "decide-program"]
SHORT = {"decide-memory": "memory", "decide-search": "keyword search", "decide-hybrid": "hybrid search", "decide-kgrag": "knowledge-graph RAG",
         "decide-graph": "graph tools", "decide-analyst": "SQL analyst", "decide-program": "program (with pareto)"}
SKILLS = {"live": "where to live (one choice)", "live_frontier": "where to live (list every reasonable option)", "meet": "where to meet (one choice)"}


def load():
    bench = json.loads(BENCH.read_text())
    items = {i["id"]: i for i in bench["items"]}
    runs = defaultdict(dict)
    for p in sorted((LAB / "results").glob("*__decide-*@decide.jsonl")):
        prov, mid, rest = p.stem.split("__")
        if prov in ("oracle", "mock"):
            continue
        rows = {r["id"]: r for r in map(json.loads, p.read_text().splitlines()) if r.get("stop") != "error" and r["id"] in items}
        runs[f"{prov}:{mid.replace('_', '/', 1)}"][rest.split("@")[0]] = rows
    return bench, items, runs


def failure(row):
    if row.get("correct"):
        return "pass"
    if row.get("answer") in (None, ""):
        return {"length": "no answer: ran out of tokens", "turn_limit": "no answer: ran out of calls"}.get(row.get("stop"), "no answer")
    c = (row.get("checks") or [{}])[0]
    note = c.get("note", "")
    if c.get("check") == "choice":
        return "not a station"
    if c.get("check") == "feasible":
        return "breaks a limit"
    if c.get("check") == "pareto":
        return "dominated" if "beaten" in note else "other"
    if c.get("check") == "options":
        return "no stations listed"
    ok = {x["check"]: x["ok"] for x in row.get("checks") or []}
    if not ok.get("precision", True):
        return "list too loose" if ok.get("recall", True) else "list loose and short"
    return "list too short"


def pr(row):
    vals = {x["check"]: x["note"] for x in row.get("checks") or [] if x["check"] in ("precision", "recall")}
    get = lambda k: int(re.match(r"(\d+)%", vals[k]).group(1)) / 100 if k in vals else None  # noqa: E731
    return get("precision"), get("recall")


def stats(rows, items):
    n = len(items)
    ps = [r for r in rows.values() if r.get("correct")]
    fails = Counter(failure(r) for r in rows.values())
    by_skill = {}
    for sk in SKILLS:
        ids = [i for i, it in items.items() if it["skill"] == sk]
        by_skill[sk] = (sum(1 for i in ids if rows.get(i, {}).get("correct")), len(ids))
    lst = [pr(r) for i, r in rows.items() if items[i]["skill"] == "live_frontier" and r.get("answer")]
    lst = [x for x in lst if x[0] is not None]
    return {"n": n, "ran": len(rows), "pass": len(ps), "ci95": wilson(len(ps), n), "answered": sum(r.get("answer") not in (None, "") for r in rows.values()),
            "fails": dict(fails), "by_skill": by_skill,
            "precision": round(sum(x[0] for x in lst) / len(lst), 2) if lst else None, "recall": round(sum(x[1] for x in lst) / len(lst), 2) if lst else None,
            "cost_per_task": sum(r.get("cost_usd", 0) for r in rows.values()) / max(1, len(rows)),
            "calls_per_task": sum(len(r.get("calls") or []) for r in rows.values()) / max(1, len(rows))}


def paired(runs):
    out = []
    for m, R in sorted(runs.items()):
        P = R.get("decide-program", {})
        for other in ARMS[:-1]:
            O = R.get(other, {})
            ids = [i for i in P if i in O]
            if len(ids) < 15:
                continue
            b = sum(1 for i in ids if P[i].get("correct") and not O[i].get("correct"))
            c = sum(1 for i in ids if O[i].get("correct") and not P[i].get("correct"))
            out.append({"model": m, "other": other, "n": len(ids), "program_only": b, "other_only": c, "p": round(_binom2(min(b, c), b + c), 4)})
    return out


def main():
    bench, items, runs = load()
    res = {m: {a: stats(R[a], items) for a in ARMS if R.get(a)} for m, R in runs.items()}
    pairs = paired(runs)
    kinds = ["pass", "dominated", "breaks a limit", "not a station", "list too loose", "list too short", "list loose and short",
             "no answer: ran out of tokens", "no answer: ran out of calls", "no answer", "no stations listed", "other"]
    L = ["# Decisions under several objectives: analysis (X4)", "",
         f"Tasks: {len(items)} ({', '.join(f'{SKILLS[k]} {sum(1 for i in items.values() if i['skill'] == k)}' for k in SKILLS)}). "
         "A choice passes when it is feasible (within the request's limits) and on the Pareto frontier of the persona's objectives; "
         "a list passes with precision ≥ 0.8 and recall ≥ 0.6 against the frontier. The frontier is computed from the data; "
         "the checker names a candidate that beats a dominated choice on every objective. "
         "Generated by `lab/evals/analyze_decide.py` from the run files; no model calls.", ""]
    ch = [len(i["verify"]["frontier"]) / len(i["verify"]["candidates"]) for i in items.values() if i["verify"]["format"] == "choice"]
    if ch:
        L += [f"**Chance baseline.** A station picked at random among the feasible ones passes a one-choice task "
              f"{sum(ch) / len(ch):.0%} of the time on average ({min(ch):.0%}-{max(ch):.0%}): about {sum(ch):.1f} of the {len(ch)} "
              "one-choice tasks pass by luck; a list task practically never does. Pass counts below are read against that, and "
              "the process judge (PROCESS_EVAL.md) flags passes reached without computing the objectives.", ""]
    for m, A in sorted(res.items()):
        L += [f"## {m.split(':', 1)[1]}", "",
              "| setup | pass | 95% CI | answered | live | live (list) | meet | list precision · recall | $ / task | calls / task |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for a, s in A.items():
            bs = s["by_skill"]
            L.append(f"| {SHORT[a]} | {s['pass']}/{s['n']}" + (f" (ran {s['ran']})" if s["ran"] < s["n"] else "") +
                     f" | {s['ci95'][0]:.2f}–{s['ci95'][1]:.2f} | {s['answered']} | " +
                     " | ".join(f"{bs[k][0]}/{bs[k][1]}" for k in SKILLS) +
                     f" | {s['precision'] if s['precision'] is not None else '—'} · {s['recall'] if s['recall'] is not None else '—'} | "
                     f"{s['cost_per_task']:.5f} | {s['calls_per_task']:.1f} |")
        used = [k for k in kinds if any(s["fails"].get(k) for s in A.values())]
        L += ["", "How each task ended:", "", "| setup | " + " | ".join(used) + " |", "|---|" + "---|" * len(used)]
        for a, s in A.items():
            L.append(f"| {SHORT[a]} | " + " | ".join(str(s["fails"].get(k, 0)) for k in used) + " |")
        L.append("")
    if pairs:
        L += ["## Paired: the program against each setup (same tasks)", "",
              "McNemar exact on pass; with seven setups per model, compare p with 0.05 / 6 ≈ 0.008 (Bonferroni).", "",
              "| model | other setup | tasks | program only | other only | p |", "|---|---|---|---|---|---|"]
        for p in pairs:
            L.append(f"| {p['model'].split('/')[-1]} | {SHORT[p['other']]} | {p['n']} | {p['program_only']} | {p['other_only']} | {p['p']} |")
        L.append("")
    ex = []
    for m, R in sorted(runs.items()):
        for a in ARMS:
            for i, r in (R.get(a) or {}).items():
                if failure(r) == "dominated" and len(ex) < 6:
                    ex.append(f"- {m.split('/')[-1]} · {SHORT[a]} · `{i}`: chose {r['answer'].get('choice') if isinstance(r['answer'], dict) else r['answer']}; "
                              f"{r['checks'][0]['note']}.")
    if ex:
        L += ["## Examples of dominated choices", ""] + ex + [""]
    out = LAB / "results"
    (out / "ANALYSIS_DECIDE.md").write_text("\n".join(L))
    (out / "analysis_decide.json").write_text(json.dumps({"results": res, "paired": pairs}, indent=1))
    try:
        from evals import nav
        nav.stamp()
    except Exception:  # noqa: BLE001
        pass
    print("\n".join(L[:40]))


if __name__ == "__main__":
    main()
