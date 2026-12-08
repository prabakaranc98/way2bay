"""The program gallery (C08): every graph program the agents wrote, as they wrote it, with what it returned (no model calls).

    .venv/bin/python lab/evals/programs_discovery.py      # -> lab/results/PROGRAMS_DISCOVERY.md + programs_discovery.json

For each model, task and program arm: the request in one line, each `discover` call in compact notation
(route(A → B) | near(kinds; ≤w) | exclude(near S, ≤w) | long_tail | diversify(station, 1) | limit(5)) with the
number of places it returned or its error, the reasoning before the first program (the loop arm's hypotheses), and the
final picks with the checker's status. Then, per model and arm: how programs change from the first to the last call
(steps added or dropped), how often the final picks came from what the programs returned, and the error types.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

ARMS = ["discover-program", "discover-loop"]
BENCH = LAB / "data" / "baygeobench_discovery_candidates.json"


def short(st):
    return str(st or "?").replace(" Caltrain", "").replace(" BART", "")


def fmt(step):
    if not isinstance(step, dict):
        return str(step)
    op = step.get("op")
    if op == "from":
        return f"from({short(step.get('station'))})"
    if op == "route":
        return f"route({short(step.get('from'))} → {short(step.get('to'))})"
    if op == "reach":
        f = step.get("from")
        f = f if isinstance(f, list) else [f]
        return f"reach({' + '.join(short(x) for x in f)}; ≤{step.get('max_minutes')} min)"
    if op == "near":
        return f"near({', '.join(step.get('kinds') or [step.get('kind', '?')])}; ≤{step.get('max_walk', 10)})"
    if op == "exclude":
        if step.get("near_station"):
            return f"exclude(near {short(step['near_station'])}, ≤{step.get('max_walk', 10)})"
        return f"exclude({len(step.get('names') or [])} names)"
    if op == "long_tail":
        return "long_tail" + (f"(≤{step['max_fame']})" if step.get("max_fame") else "")
    if op == "diversify":
        return f"diversify({step.get('by', 'station')}, {step.get('per', 1)})"
    if op == "rank":
        return f"rank({step.get('by')})"
    if op == "limit":
        return f"limit({step.get('n')})"
    return str(op)


def programs_of(trace):
    out = []
    for e in trace["events"]:
        if e.get("type") == "tool" and e.get("name") == "discover":
            steps = (e.get("args") or {}).get("steps") or []
            try:
                res = json.loads(e.get("output") or "{}")
            except json.JSONDecodeError:
                res = {"error": (e.get("output") or "")[:120]}
            names = [r.get("name") for r in res.get("results", [])] if isinstance(res, dict) else []
            out.append({"steps": steps, "text": " | ".join(fmt(s) for s in steps), "ops": [s.get("op") for s in steps if isinstance(s, dict)],
                        "count": res.get("count") if isinstance(res, dict) else None, "error": res.get("error") if isinstance(res, dict) else None,
                        "names": names})
    return out


def first_reasoning(trace):
    for e in trace["events"]:
        if e.get("type") == "model":
            r = (e.get("reasoning") or "").strip() or (e.get("text") or "").strip()
            if r:
                return r
    return ""


def main():
    items = {i["id"]: i for i in json.loads(BENCH.read_text())["items"]}
    L = ["# C08 discovery: the programs the agents wrote", "",
         "Every `discover` call, as written, from the traces (`lab/evals/programs_discovery.py`; no model calls). "
         "Notation: route(A → B) · reach(A + B; ≤ ride min) · near(kinds; ≤ walk min) · exclude(near S) · long_tail · "
         "diversify(by, per) · limit(n). ✗ = the engine returned an error. Picks: the checker's status.", ""]
    summary, gallery = {}, []
    for tf in sorted((LAB / "traces").glob("openrouter__*__discover-*@discovery.jsonl")):
        _, mid, rest = tf.stem.split("__")
        arm = rest.split("@")[0]
        if arm not in ARMS:
            continue
        res = {r["id"]: r for r in map(json.loads, (LAB / "results" / tf.name).read_text().splitlines())} if (LAB / "results" / tf.name).exists() else {}
        traces = [t for t in map(json.loads, tf.read_text().splitlines()) if t.get("type") == "item" and t["id"] in items]
        stats = Counter()
        errors, deltas = Counter(), Counter()
        L += [f"## {mid.replace('_', '/', 1)} · {arm}", ""]
        for t in sorted(traces, key=lambda t: t["id"]):
            it, row = items[t["id"]], res.get(t["id"], {})
            progs = programs_of(t)
            picks = (row.get("answer") or {}).get("picks", []) if isinstance(row.get("answer"), dict) else []
            det = next((c.get("detail") for c in row.get("checks") or [] if c.get("check") == "picks"), []) or []
            returned = {n for p in progs for n in p["names"]}
            from_prog = sum(1 for p in picks if isinstance(p, dict) and p.get("name") in returned)
            stats["tasks"] += 1
            stats["programs"] += len(progs)
            stats["picks"] += len(picks)
            stats["picks_from_programs"] += from_prog
            stats["passed"] += bool(row.get("correct"))
            for p in progs:
                if p["error"]:
                    errors[p["error"].split(":")[0][:60]] += 1
            ok = [p for p in progs if not p["error"]]
            if len(ok) >= 2:
                a, b = set(ok[0]["ops"]), set(ok[-1]["ops"])
                for op in b - a:
                    deltas[f"+{op}"] += 1
                for op in a - b:
                    deltas[f"-{op}"] += 1
            gallery.append({"model": mid, "arm": arm, "task": t["id"], "programs": [{k: p[k] for k in ("text", "count", "error")} for p in progs],
                            "picks": [{"name": p.get("name") if isinstance(p, dict) else p, "status": d.get("status")} for p, d in zip(picks, det)],
                            "passed": bool(row.get("correct")), "stop": row.get("stop")})
            L.append(f"**{t['id']}** · {it['skill']} · {'✓ passed' if row.get('correct') else '✗ ' + str(row.get('stop'))} · "
                     f"{len(progs)} program{'s' * (len(progs) != 1)} · {from_prog}/{len(picks)} picks returned by a program")
            if arm == "discover-loop":
                hyp = first_reasoning(t)
                if hyp:
                    L.append(f"> {hyp[:420].replace(chr(10), ' ')}{'…' if len(hyp) > 420 else ''}")
            L.append("```")
            for k, p in enumerate(progs, 1):
                L.append(f"{k}. {p['text']}  →  " + (f"✗ {p['error'][:90]}" if p["error"] else f"{p['count']} places"))
            L.append("```")
            if det:
                L.append("Picks: " + "; ".join(f"{(p.get('name') if isinstance(p, dict) else p)} *({d.get('status')})*" for p, d in zip(picks, det)))
            L.append("")
        summary[f"{mid}|{arm}"] = {**stats, "errors": dict(errors), "first_to_last": dict(deltas)}
        L[L.index(f"## {mid.replace('_', '/', 1)} · {arm}") + 1:L.index(f"## {mid.replace('_', '/', 1)} · {arm}") + 1] = [
            "", f"{stats['tasks']} tasks · {stats['programs']} programs · passed {stats['passed']} · "
                f"{stats['picks_from_programs']}/{stats['picks']} picks were returned by one of the task's programs · "
                f"errors: {dict(errors) or 'none'} · first → last program: {dict(deltas) or 'no change'}"]
    (LAB / "results" / "programs_discovery.json").write_text(json.dumps({"summary": summary, "gallery": gallery}, indent=1))
    (LAB / "results" / "PROGRAMS_DISCOVERY.md").write_text("\n".join(L) + "\n")
    for k, v in summary.items():
        print(k, v)


if __name__ == "__main__":
    main()
    from evals import nav
    nav.stamp()  # back-links on every report
