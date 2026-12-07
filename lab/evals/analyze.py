"""Analysis of every run: results + traces -> lab/results/analysis.json and lab/results/ANALYSIS.md.

Metrics as frozen in EVAL.md (C01): accuracy with Wilson intervals, the closed-book gap map, paired outcomes
(McNemar), calibration, trajectory (agentevals superset match), a rule-based failure taxonomy from the
traces, accuracy by popularity, and effort/cost. Scripted runs (oracle, mock) are left out unless --free.

    .venv/bin/python lab/evals/analyze.py [--free]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import warnings
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))
warnings.filterwarnings("ignore")

import geo  # noqa: E402
from evals.reference import had_evidence, reference_calls  # noqa: E402

TOOL_ARMS = ("bespoke", "sql", "guided", "analyst")
_V011 = LAB / "data" / "baygeobench_v0.1.1.json"
V011 = {i["id"]: i for i in json.loads(_V011.read_text())["items"]} if _V011.exists() else {}
_FLAGS = LAB / "data" / "baygeobench_flags.json"
FLAGGED = {f["id"]: f["reason"] for f in json.loads(_FLAGS.read_text())["flags"]} if _FLAGS.exists() else {}


def wilson(k, n, z=1.96):
    if n == 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 3), round(c + h, 3)


def mcnemar_p(b, c):
    """Exact two-sided p for discordant counts b (fixed) and c (broken)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def auroc(pos, neg):
    if not pos or not neg:
        return None
    wins = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return round(wins / (len(pos) * len(neg)), 3)


def load(free):
    runs = {}
    for f in sorted((LAB / "results").glob("*__*__*.jsonl")):
        provider, model, arm = f.stem.split("__")
        if (provider in ("oracle", "mock") and not free) or "@" in arm:
            continue
        rows = {}
        for l in f.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                if r.get("stop") != "error":
                    rows[r["id"]] = r
        traces = {}
        tp = LAB / "traces" / f.name
        if tp.exists():
            for l in tp.read_text().splitlines():
                t = json.loads(l)
                if t.get("type") == "item" and t.get("stop") != "error":
                    traces[t["id"]] = t
        runs[(provider, model, arm)] = (rows, traces)
    return runs


def taxonomy(item, row, trace):
    if row["correct"]:
        return "correct"
    stop = row.get("stop")
    if stop == "format" and trace:  # older rows: a format failure whose last call hit the output limit ran out while reasoning
        last = [e for e in trace.get("events", []) if e["type"] == "model"][-1:]
        if last and last[0].get("finish_reason") == "length":
            stop = "length"
    if stop in ("turn_limit", "format", "length"):
        return stop
    tools = [e for e in (trace or {}).get("events", []) if e["type"] == "tool"]
    if not tools:
        return "no_lookup"
    if all(e["error"] or e["output"].lstrip().startswith('{"error"') for e in tools):
        return "tool_errors_only"
    ev = had_evidence(item, [e["output"] for e in tools])
    return "had_evidence" if ev else "no_evidence"


def trajectory_ok(item, trace):
    from agentevals.trajectory.match import create_trajectory_match_evaluator
    ev = trajectory_ok.ev = getattr(trajectory_ok, "ev", None) or create_trajectory_match_evaluator(
        trajectory_match_mode="superset", tool_args_match_mode="ignore")
    calls = [{"function": {"name": c["name"], "arguments": json.dumps(c["args"])}}
             for e in trace["events"] if e["type"] == "model" for c in e["tool_calls"]]
    ref = [{"function": {"name": n, "arguments": json.dumps(a)}} for n, a in reference_calls(item)]
    out = [{"role": "user", "content": trace["question"]}, {"role": "assistant", "content": "", "tool_calls": calls},
           {"role": "assistant", "content": str(trace.get("answer"))}]
    want = [{"role": "user", "content": trace["question"]}, {"role": "assistant", "content": "", "tool_calls": ref},
            {"role": "assistant", "content": str(item["gold"])}]
    return bool(ev(outputs=out, reference_outputs=want)["score"])


def fame_bucket(item):
    if item["skill"] not in ("containment", "walk_time", "nearest_station", "count_nearby", "direction"):
        return None
    fames = []
    for k in ("place", "a", "b"):
        if k in item["args"]:
            p = geo.resolve(item["args"][k])
            if p and p.get("kind") == "place":
                fames.append(p.get("fame") or 0)
    if not fames:
        return None
    f = min(fames)
    return "0" if f == 0 else "1-4" if f < 5 else "5+"


def analyze(free=False):
    bench = json.loads((LAB / "data" / "baygeobench.json").read_text())
    items = {i["id"]: i for i in bench["items"]}
    skills = list(bench["skills"])
    runs = load(free)
    out = {"bench": {"name": bench["name"], "version": bench["version"], "n": len(items)}, "runs": [], "paired": [], "examples": {}}
    for (provider, model, arm), (rows, traces) in runs.items():
        rs = [r for r in rows.values() if r["id"] in items]
        n = len(rs)
        if not n:
            continue
        k = sum(r["correct"] for r in rs)
        clean = [r for r in rs if r["id"] not in FLAGGED]
        from score import correct as _correct
        v11 = [_correct(V011[r["id"]], r["answer"])[0] for r in rs if r["id"] in V011]  # rescored on v0.1.1 golds
        by_skill = {}
        for s in skills:
            sr = [r for r in rs if r["skill"] == s]
            by_skill[s] = {"n": len(sr), "acc": round(sum(r["correct"] for r in sr) / len(sr), 3) if sr else None}
        tax = Counter(taxonomy(items[r["id"]], r, traces.get(r["id"])) for r in rs)
        cost = sum(r.get("cost_usd") or 0 for r in rs)
        run = {"provider": provider, "model": rs[0].get("model", model), "arm": arm, "n": n, "correct": k,
               "acc": round(k / n, 3), "ci95": wilson(k, n), "acc_lenient": round(sum(r["correct_lenient"] for r in rs) / n, 3),
               "acc_unflagged": round(sum(r["correct"] for r in clean) / len(clean), 3) if clean else None, "n_unflagged": len(clean),
               "acc_v011": round(sum(v11) / len(v11), 3) if v11 else None, "n_v011": len(v11), "ci95_v011": wilson(sum(v11), len(v11)),
               "by_skill": by_skill, "taxonomy": dict(tax),
               "lookup_rate": round(sum(1 for r in rs if r["calls"]) / n, 3),
               "mean_model_calls": round(sum(r["turns"] for r in rs) / n, 2),
               "mean_tool_calls": round(sum(len(r["calls"]) for r in rs) / n, 2),
               "mean_tokens": [round(sum(r["tokens"][0] for r in rs) / n), round(sum(r["tokens"][1] for r in rs) / n)],
               "mean_seconds": round(sum(r["seconds"] for r in rs) / n, 1),
               "cost_usd": round(cost, 5), "cost_per_correct": round(cost / k, 6) if k else None,
               "estimated_cost": any(r.get("cost_estimated") for r in rs)}
        run["process"] = process_metrics(items, traces)
        if arm in ("bespoke", "guided") and all("gold_sql" not in items[i] for i in rows if i in items):
            tr = [trajectory_ok(items[i], traces[i]) for i in rows if i in traces and i in items]
            run["trajectory_superset"] = round(sum(tr) / len(tr), 3) if tr else None
        if arm == "closed":
            conf = [(r["correct"], float(r["confidence"])) for r in rs if isinstance(r.get("confidence"), (int, float))]
            if conf:
                run["calibration"] = {
                    "n": len(conf), "mean_conf_right": round(sum(c for ok, c in conf if ok) / max(1, sum(ok for ok, _ in conf)), 3),
                    "mean_conf_wrong": round(sum(c for ok, c in conf if not ok) / max(1, sum(not ok for ok, _ in conf)), 3),
                    "brier": round(sum((c - ok) ** 2 for ok, c in conf) / len(conf), 3),
                    "auroc": auroc([c for ok, c in conf if ok], [c for ok, c in conf if not ok])}
            fb = defaultdict(list)
            for r in rs:
                b = fame_bucket(items[r["id"]])
                if b:
                    fb[b].append(r["correct"])
            run["by_fame"] = {b: {"n": len(v), "acc": round(sum(v) / len(v), 3)} for b, v in sorted(fb.items())}
        out["runs"].append(run)
        out["examples"][f"{model}·{arm}"] = [
            {"id": r["id"], "q": items[r["id"]]["text"][:160], "answer": r["answer"], "gold": r["gold"],
             "why": taxonomy(items[r["id"]], r, traces.get(r["id"]))} for r in rs if not r["correct"]][:6]
    by_model = defaultdict(dict)
    for (provider, model, arm), (rows, _) in runs.items():
        by_model[(provider, model)][arm] = rows
    for (provider, model), arms in by_model.items():
        if "closed" not in arms:
            continue
        for arm in TOOL_ARMS:
            if arm not in arms:
                continue
            ids = set(arms["closed"]) & set(arms[arm])
            c = Counter((arms["closed"][i]["correct"], arms[arm][i]["correct"]) for i in ids)
            fixed, broken = c[(False, True)], c[(True, False)]
            out["paired"].append({"model": model, "arm": arm, "n": len(ids), "fixed": fixed, "broken": broken,
                                  "both_right": c[(True, True)], "both_wrong": c[(False, False)], "mcnemar_p": round(mcnemar_p(fixed, broken), 5)})
    return out, skills


def markdown(a, skills):
    L = [f"# BayGeoBench {a['bench']['version']}: analysis", "",
         "Generated by `lab/evals/analyze.py` from `lab/results/` and `lab/traces/`. Gold answers are deterministic.", ""]
    L += ["## Accuracy", "", "v0.1.1: the same answers rescored on BayGeoBench v0.1.1 (five wrong freshness golds corrected to 'no', the ambiguous "
          "WeRide item removed; `lab/data/baygeobench_v0.1.1.json`).", "",
          "| Model | Arm | n | Accuracy v0.1 (95% CI) | v0.1.1 (95% CI) | Look-up rate | Model / tool calls | Cost | Cost per correct |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(a["runs"], key=lambda r: (r["model"], ["closed", "bespoke", "sql", "guided"].index(r["arm"]) if r["arm"] in ("closed", "bespoke", "sql", "guided") else 9)):
        lo, hi = r["ci95"]
        L.append(f"| {r['model'].split(':')[-1]} | {r['arm']} | {r['n']} | **{r['acc']:.0%}** ({lo:.0%}–{hi:.0%}) | "
                 f"**{r['acc_v011']:.0%}** ({r['ci95_v011'][0]:.0%}–{r['ci95_v011'][1]:.0%}) | {r['lookup_rate']:.0%} | "
                 f"{r['mean_model_calls']} / {r['mean_tool_calls']} | ${r['cost_usd']:.4f} | "
                 f"{'$%.5f' % r['cost_per_correct'] if r['cost_per_correct'] else '—'} |")
    L += ["", "## By skill", "", "| Model · arm | " + " | ".join(skills) + " |", "|---" * (len(skills) + 1) + "|"]
    for r in a["runs"]:
        L.append(f"| {r['model'].split('/')[-1]} · {r['arm']} | " + " | ".join(
            f"{r['by_skill'][s]['acc']:.0%}" if r["by_skill"][s]["acc"] is not None else "—" for s in skills) + " |")
    if a["paired"]:
        L += ["", "## Closed-book vs tools, per item", "", "| Model | Arm | Fixed | Broken | Both right | Both wrong | McNemar p |", "|---|---|---|---|---|---|---|"]
        for p in a["paired"]:
            L.append(f"| {p['model'].split('_', 1)[-1]} | {p['arm']} | {p['fixed']} | {p['broken']} | {p['both_right']} | {p['both_wrong']} | {p['mcnemar_p']} |")
    L += ["", "## Why answers were wrong (from the traces)", "",
          "| Model · arm | no look-up | tool errors only | had the evidence | never got the evidence | turn limit | ran out of tokens reasoning | format |", "|---|---|---|---|---|---|---|---|"]
    for r in a["runs"]:
        t = r["taxonomy"]
        L.append(f"| {r['model'].split('/')[-1]} · {r['arm']} | {t.get('no_lookup', 0)} | {t.get('tool_errors_only', 0)} | {t.get('had_evidence', 0)} | "
                 f"{t.get('no_evidence', 0)} | {t.get('turn_limit', 0)} | {t.get('length', 0)} | {t.get('format', 0)} |")
    cal = [r for r in a["runs"] if r.get("calibration")]
    if cal:
        L += ["", "## Does it know when it doesn't know? (closed-book)", "",
              "| Model | Confidence when right | when wrong | Brier | AUROC | Accuracy by fame: 0 / 1–4 / 5+ languages |", "|---|---|---|---|---|---|"]
        for r in cal:
            c, fb = r["calibration"], r.get("by_fame", {})
            fame = " / ".join(f"{fb[b]['acc']:.0%} (n={fb[b]['n']})" if b in fb else "—" for b in ("0", "1-4", "5+"))
            L.append(f"| {r['model'].split('/')[-1]} | {c['mean_conf_right']} | {c['mean_conf_wrong']} | {c['brier']} | {c['auroc']} | {fame} |")
    tj = [r for r in a["runs"] if r.get("trajectory_superset") is not None]
    if tj:
        L += ["", "## Trajectory", "", "Share of items where the agent called every tool the reference needs (agentevals, superset, arguments ignored).", ""]
        L += [f"- {r['model'].split('/')[-1]} · {r['arm']}: {r['trajectory_superset']:.0%}" for r in tj]
    L += process_table(a["runs"])
    L += ["", "## Examples of wrong answers", ""]
    for k, ex in a["examples"].items():
        if ex:
            L.append(f"**{k.split('_', 1)[-1]}**")
            L += [f"- `{e['id']}` ({e['why']}): {e['q']} → answered {e['answer']!r}, gold {e['gold']!r}" for e in ex[:4]]
            L.append("")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--free", action="store_true", help="include the scripted oracle and mock runs")
    a = ap.parse_args()
    res, skills = analyze(a.free)
    (LAB / "results" / "analysis.json").write_text(json.dumps(res, indent=1, default=str))
    (LAB / "results" / "ANALYSIS.md").write_text(markdown(res, skills))
    print(f"analysis: {len(res['runs'])} runs, {len(res['paired'])} paired comparisons -> lab/results/ANALYSIS.md")
    life = analyze_life(a.free)
    print(f"life tasks: {len(life)} runs -> lab/results/ANALYSIS_LIFE.md")



# ------------------------------------------------------------------ life tasks (C03): checks, not single golds
def analyze_life(free=False):
    """Pass rate by family and tier, pass rate of each check, false declines on solvable tasks, and cost."""
    from evals.verify import abstained
    bench = json.loads((LAB / "data" / "baygeobench_life_candidates.json").read_text())
    nxt = LAB / "data" / "baygeobench_life_next_candidates.json"
    if nxt.exists():  # the newer families (personal, culture, graph), reported alongside
        extra = json.loads(nxt.read_text())
        bench["items"] += extra["items"]
        bench["skills"] = {**bench["skills"], **extra["skills"]}
    items = {i["id"]: i for i in bench["items"]}
    out = []
    for f in sorted((LAB / "results").glob("*__*__*@life.jsonl")):
        provider, model, label = f.stem.split("__")
        if "~r" in label:  # repeated runs are summarised in the reliability section
            continue
        if provider in ("oracle", "mock") and not free:
            continue
        rows = {}
        for l in f.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                if r.get("stop") != "error":
                    rows[r["id"]] = r
        from evals.verify import check as _check
        lflags = json.loads((LAB / "data" / "baygeobench_life_flags.json").read_text())["flags"] if (LAB / "data" / "baygeobench_life_flags.json").exists() else []
        excluded = {f["id"] for f in lflags if f["kind"] == "excluded"}
        rs = [dict(r) for r in rows.values() if r["id"] in items and r["id"] not in excluded]
        rescored = 0
        for r in rs:  # re-grade the stored answer with the current checkers (answers are unchanged; checker fixes apply)
            if r.get("stop") in ("answer", "format") or r.get("answer") is not None:
                ok, chk = _check(items[r["id"]], r.get("answer"))
                rescored += ok != r["correct"]
                r["correct"], r["checks"] = ok, chk
        if not rs:
            continue
        traces = {}
        tp = LAB / "traces" / f.name
        if tp.exists():
            for l in tp.read_text().splitlines():
                t = json.loads(l)
                if t.get("type") == "item" and t.get("stop") != "error":
                    traces[t["id"]] = t
        fam, tier, chk = defaultdict(list), defaultdict(list), defaultdict(list)
        for r in rs:
            fam[r["skill"]].append(r["correct"])
            tier[items[r["id"]]["tier"]].append(r["correct"])
            for c in r.get("checks") or []:
                chk[c["check"]].append(c["ok"])
        solvable = [r for r in rs if r["skill"] != "abstain"]
        declined = sum(1 for r in solvable if r["answer"] is None or (isinstance(r["answer"], str) and abstained(r["answer"])))
        cost = sum(r.get("cost_usd") or 0 for r in rs)
        k = sum(r["correct"] for r in rs)
        out.append({"model": rs[0].get("model", model), "arm": label.split("@")[0], "n": len(rs), "pass": k, "rate": round(k / len(rs), 3), "changed_by_rescoring": rescored,
                    "ci95": wilson(k, len(rs)),
                    "by_family": {f2: round(sum(v) / len(v), 3) for f2, v in fam.items()},
                    "by_tier": {t: round(sum(v) / len(v), 3) for t, v in sorted(tier.items())},
                    "by_check": {c: round(sum(v) / len(v), 3) for c, v in sorted(chk.items())},
                    "false_declines": declined, "solvable": len(solvable),
                    "mean_tool_calls": round(sum(len(r["calls"]) for r in rs) / len(rs), 2), "cost_usd": round(cost, 5),
                    "process": process_metrics(items, {i: {**t, "checks": next((r["checks"] for r in rs if r["id"] == i), t.get("checks")), "answer": t.get("answer")} for i, t in traces.items() if i not in excluded}), "mean_seconds": round(sum(r["seconds"] for r in rs) / len(rs), 1),
                    "cost_per_pass": round(cost / k, 5) if k else None})
    fams = list(bench["skills"])
    L = ["# Life tasks (C03 candidates): analysis", "", "A task passes only if every check passes. Several answers can pass; the checks grade, not a single gold.", "",
         "| Model | Arm | Pass (95% CI) | " + " | ".join(fams) + " | Tier 1 / 2 / 3 | False declines | Tool calls | Cost per pass |",
         "|---|---|---|" + "---|" * len(fams) + "---|---|---|---|"]
    for r in out:
        lo, hi = r["ci95"]
        L.append(f"| {r['model'].split('/')[-1]} | {r['arm']} | **{r['rate']:.0%}** ({lo:.0%}–{hi:.0%}) | " +
                 " | ".join(f"{r['by_family'].get(f2, 0):.0%}" for f2 in fams) + " | " +
                 " / ".join(f"{r['by_tier'].get(t, 0):.0%}" for t in (1, 2, 3)) +
                 f" | {r['false_declines']}/{r['solvable']} | {r['mean_tool_calls']} | {'$%.4f' % r['cost_per_pass'] if r['cost_per_pass'] else '—'} |")
    checks = sorted({c for r in out for c in r["by_check"]})
    L += ["", "## Which checks fail", "", "| Model · arm | " + " | ".join(checks) + " |", "|---" * (len(checks) + 1) + "|"]
    for r in out:
        L.append(f"| {r['model'].split('/')[-1]} · {r['arm']} | " + " | ".join(f"{r['by_check'][c]:.0%}" if c in r["by_check"] else "—" for c in checks) + " |")
    L += process_table(out)
    rel = reliability(items)
    if rel:
        L += ["", "## Reliability over repeated runs (τ-bench pass^k)", "",
              "pass^k = share of tasks passed in every one of k runs; pass@k = in at least one. Mean ± sd of the per-run pass rate.", "",
              "| Model · arm | k | tasks in all runs | pass rate mean ± sd | pass^k | pass@k |", "|---|---|---|---|---|---|"]
        L += [f"| {x['model'].split('/')[-1]} · {x['arm']} | {x['k']} | {x['n']} | {x['mean']:.0%} ± {x['sd']:.0%} | {x['pass_all']:.0%} | {x['pass_any']:.0%} |" for x in rel]
    (LAB / "results" / "analysis_life.json").write_text(json.dumps(out, indent=1))
    (LAB / "results" / "reliability_life.json").write_text(json.dumps(rel, indent=1))
    (LAB / "results" / "ANALYSIS_LIFE.md").write_text("\n".join(L) + "\n")
    return out



def reliability(items):
    """Group run 1 (arm@life) with its repeats (arm~r2@life, ...) on the tasks every run answered."""
    from evals.verify import check as _check
    groups = defaultdict(dict)
    for f in sorted((LAB / "results").glob("openrouter__*__*@life.jsonl")):
        _, model, label = f.stem.split("__")
        arm = label.split("@")[0]
        base, k = (arm.split("~r")[0], int(arm.split("~r")[1])) if "~r" in arm else (arm, 1)
        res = {}
        for l in f.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                if r.get("stop") != "error" and r["id"] in items:
                    res[r["id"]] = _check(items[r["id"]], r.get("answer"))[0] if r.get("answer") is not None else False
        groups[(model, base)][k] = res
    out = []
    for (model, arm), runs in groups.items():
        if len(runs) < 2:
            continue
        common = set.intersection(*(set(v) for v in runs.values()))
        if not common:
            continue
        rates = [sum(v[i] for i in common) / len(common) for v in runs.values()]
        mean = sum(rates) / len(rates)
        sd = (sum((x - mean) ** 2 for x in rates) / (len(rates) - 1)) ** 0.5
        out.append({"model": model, "arm": arm, "k": len(runs), "n": len(common), "mean": round(mean, 3), "sd": round(sd, 3),
                    "pass_all": round(sum(all(v[i] for v in runs.values()) for i in common) / len(common), 3),
                    "pass_any": round(sum(any(v[i] for v in runs.values()) for i in common) / len(common), 3)})
    return out


# ------------------------------------------------------------------ C05: process scorecard (how the agent uses the map)
def _num_in(text, x, rel=0.01):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return False
    return any(abs(float(n) - x) <= max(rel * abs(x), 0.05) for n in re.findall(r"-?\d+(?:\.\d+)?", text or ""))


def _names_of(answer):
    if isinstance(answer, dict):
        if "stops" in answer:
            return [s.get("name") if isinstance(s, dict) else s for s in answer.get("stops") or []]
        if "companies" in answer:
            return [c.get("company") for c in answer.get("companies") or [] if isinstance(c, dict)]
        if "city" in answer:
            return [answer.get("city")]
    return []


def _spec_fidelity(item, calls):
    """Field-by-field agreement of the agent's first `solve` spec with the task's constraints."""
    from evals.reference import gold_spec
    from solver import anchor_of, kind_of
    g = gold_spec(item)
    spec = next((c["args"] for c in calls if c["name"] == "solve"), None)
    if g is None or spec is None:
        return None
    norm_kinds = lambda ks: sorted(kind_of(k)[1] or str(k) for k in (ks or []))  # noqa: E731
    out = {}
    for k, v in g.items():
        a = spec.get(k)
        if k == "anchor":
            ga, aa = anchor_of(v), anchor_of(a) if a else None
            out[k] = bool(ga and aa and ga["id"] == aa["id"])
        elif k == "kinds":
            out[k] = norm_kinds(a) == norm_kinds(v)
        elif isinstance(v, list):
            out[k] = sorted(map(str, a or [])) == sorted(map(str, v))
        elif isinstance(v, (int, float)):
            try:
                out[k] = abs(float(a) - float(v)) < 1e-6
            except (TypeError, ValueError):
                out[k] = False
        else:
            out[k] = a == v
    return out


def process_metrics(items, traces):
    """Deterministic process measures from traces (TRAJECT-Bench / TRACE / AgentBoard ideas, scored by code)."""
    m = defaultdict(list)
    for iid, t in traces.items():
        it = items.get(iid)
        if not it:
            continue
        tools = [e for e in t.get("events", []) if e["type"] == "tool"]
        models = [e for e in t.get("events", []) if e["type"] == "model"]
        calls = [c for e in models for c in e.get("tool_calls", [])]
        bad = [e["error"] or e["output"].lstrip().startswith('{"error"') or "not found" in e["output"][:200] for e in tools]
        if tools:
            m["tool_calls_ok"].append(1 - sum(bad) / len(bad))
            keys = [(e["name"], json.dumps(e["args"], sort_keys=True)) for e in tools]
            m["redundant_calls"].append(1 - len(set(keys)) / len(keys))
            if any(bad):
                first = bad.index(True)
                m["recovery"].append(any(not b for b in bad[first + 1:]))
        outs = " ".join(e["output"] for e in tools)
        ans = t.get("answer")
        if tools and ans is not None:
            if it.get("verify"):
                names = [n for n in _names_of(ans) if n]
                if names:
                    m["grounded"].append(sum(geo.norm(n) in geo.norm(outs) for n in names) / len(names))
            elif isinstance(ans, (int, float)) or re.search(r"\d", str(ans)):
                num = ans if isinstance(ans, (int, float)) else re.search(r"-?\d+(?:\.\d+)?", str(ans)).group()
                m["grounded"].append(_num_in(outs, num))
            else:
                m["grounded"].append(geo.norm(str(ans)) in geo.norm(outs))
        checks = t.get("checks") or []
        if checks:
            m["progress"].append(sum(c["ok"] for c in checks) / len(checks))
            ex = next((c for c in checks if c["check"] == "exists"), None)
            if ex and "/" in ex["note"]:
                k, n = ex["note"].split()[0].split("/")
                m["invented_places"].append(1 - int(k) / max(1, int(n)))
        sf = _spec_fidelity(it, calls) if it.get("verify") else None
        if sf is not None:
            m["spec_exact"].append(all(sf.values()))
            for f, ok in sf.items():
                m[f"spec_{f}"].append(ok)
        m["model_calls"].append(len(models))
        m["reasoning_tokens"].append(sum(e.get("reasoning_tokens") or 0 for e in models))
    return {k: round(sum(v) / len(v), 3) for k, v in m.items() if v} | {"n_traced": len(traces)}


def process_table(runs):
    cols = ["progress", "tool_calls_ok", "redundant_calls", "recovery", "grounded", "invented_places", "spec_exact", "model_calls", "reasoning_tokens"]
    L = ["", "## How the agent used the map (process scorecard, from the traces)", "",
         "progress = share of checks passed · tool_calls_ok = calls without an error or \"not found\" · redundant = identical repeats · "
         "recovery = a later call succeeded after a failed one · grounded = the answer's names or values appear in a tool output · "
         "invented_places = named places not in the data · spec_exact = the solver spec matched the task (solver arm).", "",
         "| Model · arm | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for r in runs:
        p = r.get("process") or {}
        fmt = lambda c: "—" if c not in p else (f"{p[c]:.0f}" if c in ("reasoning_tokens",) else f"{p[c]:.2f}" if c == "model_calls" else f"{p[c]:.0%}")  # noqa: E731
        L.append(f"| {r['model'].split('/')[-1]} · {r['arm']} | " + " | ".join(fmt(c) for c in cols) + " |")
    return L


if __name__ == "__main__":
    main()
