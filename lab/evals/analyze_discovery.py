"""Analyse the C08 discovery study: the checker's measures, Ge-style unexpectedness, the judge, and the traces.

    .venv/bin/python lab/evals/analyze_discovery.py        # -> lab/results/ANALYSIS_DISCOVERY.md + analysis_discovery.json

Measures per (model, arm), all from stored rows and traces (no model calls):
- pass: >= min_valid picks fit and >= min_discovered are discovered (the stated rule), with a Wilson 95% interval
- per task: picks that fit, discovered (neither known nor a search result for the literal request), and the status mix
  of every pick (invented, ambiguous, wrong kind, off the request, known, lookup, discovered, duplicate)
- unexpected (Ge et al. 2010): fitting picks outside PM, the union of what the memory and search arms of the same model
  returned for the task; the "primitive model" a person already has (their own recall plus a search box)
- long tail (fitting picks without a Wikipedia article), path_ok (the station given reaches the pick), spread
  (distinct stations and kinds among fitting picks)
- cost, tokens (output, reasoning), seconds, tool calls
- judge (uncalibrated): curiosity, fit, surprise, explanation (1-5, mean of both orders), how often the arm is the
  judge's best in both orders, and the judge's order agreement
Traces: for the program arms, every `discover` program: steps, operators, errors and repairs, and whether the program
encodes the person's constraints; for the search arm, where it searched; for the graph arm, which tools it called.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

import discover as D  # noqa: E402

BENCH = LAB / "data" / "baygeobench_discovery_candidates.json"
ARMS = ["discover-memory", "discover-search", "discover-bm25", "discover-dense", "discover-vector", "discover-kgrag", "discover-spatialrag", "discover-agenticrag", "discover-graph", "discover-program", "discover-loop", "discover-program2", "discover-loop2"]
SHORT = {"discover-spatialrag": "Spatial-RAG-style", "discover-agenticrag": "agentic RAG", "discover-vector": "hybrid search", "discover-bm25": "BM25 search", "discover-dense": "dense search", "discover-kgrag": "knowledge-graph RAG", "discover-program2": "program + match + request check", "discover-loop2": "loop + match + request check", "discover-memory": "memory", "discover-search": "search", "discover-graph": "graph tools",
         "discover-program": "program", "discover-loop": "program loop"}
STATUSES = ["discovered", "lookup", "known", "chain", "off_request", "wrong_kind", "ambiguous", "invented", "duplicate"]
OPS = list(D.OPS)
PRIMARY_JUDGE = "anthropic/claude-haiku-5.5"  # a different family from every agent; DeepSeek V4.1 Flash is the second judge on Nemotron


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def load():
    bench = json.loads(BENCH.read_text())
    items = {i["id"]: i for i in bench["items"]}
    runs = defaultdict(dict)  # model -> arm -> {id: row}
    for p in sorted((LAB / "results").glob("*__discover-*@discovery.jsonl")):
        prov, mid, rest = p.stem.split("__")
        arm = rest.split("@")[0]
        if prov in ("oracle", "mock"):
            continue
        rows = {r["id"]: r for r in map(json.loads, p.read_text().splitlines()) if r.get("stop") != "error" and r["id"] in items}
        runs[f"{prov}:{mid.replace('_', '/', 1)}"][arm] = rows
    judge = [json.loads(l) for l in (LAB / "results" / "judge_discovery.jsonl").read_text().splitlines()] \
        if (LAB / "results" / "judge_discovery.jsonl").exists() else []
    return bench, items, runs, judge


def picks_of(row):
    return next((c.get("detail") for c in row.get("checks") or [] if c.get("check") == "picks"), []) or []


def fits(row):
    return [d for d in picks_of(row) if d.get("status") in ("discovered", "lookup", "known")]


def arm_stats(model, arm, rows, items, runs, judge):
    n = len(rows)
    passed = sum(1 for r in rows.values() if r.get("correct"))
    st = Counter(d.get("status") for r in rows.values() for d in picks_of(r))
    allp = sum(st.values()) or 1
    fit = [d for r in rows.values() for d in fits(r)]
    pm = {}
    for tid in rows:
        ids = set()
        for base in ("discover-memory", "discover-search"):
            b = runs[model].get(base, {}).get(tid)
            if b:
                ids |= {d.get("id") for d in fits(b)}
        pm[tid] = ids
    unexpected = sum(1 for tid, r in rows.items() for d in fits(r) if d.get("id") not in pm[tid]) if arm not in ("discover-memory", "discover-search") else None
    jm = PRIMARY_JUDGE if any(j["judge"] == PRIMARY_JUDGE and j["agent_model"] == model for j in judge) else \
        next((j["judge"] for j in judge if j["agent_model"] == model), None)
    js = [j for j in judge if j["agent_model"] == model and j["judge"] == jm and arm in (j.get("scores") or {})]
    dims = {k: round(sum(j["scores"][arm][k] for j in js) / len(js), 2) if js else None for k in ("curiosity", "fit", "surprise", "explanation")}
    by_task = defaultdict(dict)
    for j in judge:
        if j["agent_model"] == model and j["judge"] == jm and j.get("best"):
            by_task[j["task"]][j["pass"]] = j.get("best")
    both = [t for t, b in by_task.items() if b.get(1) and b.get(1) == b.get(2)]
    best_both = sum(1 for t in both if by_task[t][1] == arm)
    out_tok = sum((r.get("tokens") or [0, 0])[1] if isinstance(r.get("tokens"), list) else 0 for r in rows.values())
    reas = {t["id"]: t.get("reasoning_tokens") or 0 for t in traces(model, arm)}
    stops = Counter(r.get("stop") for r in rows.values())
    return {"model": model, "arm": arm, "n": n, "pass": passed, "pass_rate": round(passed / n, 3) if n else None, "ci95": wilson(passed, n),
            "fit_per_task": round(len(fit) / n, 2) if n else None,
            "discovered_per_task": round(st["discovered"] / n, 2) if n else None,
            "unexpected_per_task": round(unexpected / n, 2) if unexpected is not None and n else None,
            "status_share": {s: round(st[s] / allp, 3) for s in STATUSES},
            "long_tail_share": round(sum(1 for d in fit if d.get("long_tail")) / len(fit), 3) if fit else None,
            "path_ok_share": round(sum(1 for d in fit if d.get("path_ok")) / len(fit), 3) if fit else None,
            "stations_per_task": round(sum(len({d.get('via') for d in fits(r)}) for r in rows.values()) / n, 2) if n else None,
            "cost_per_task": round(sum(r.get("cost_usd", 0) for r in rows.values()) / n, 6) if n else None,
            "cost_per_discovered": round(sum(r.get("cost_usd", 0) for r in rows.values()) / st["discovered"], 6) if st["discovered"] else None,
            "output_tokens_per_task": round(out_tok / n) if n else None,
            "reasoning_tokens_per_task": round(sum(reas.get(t, 0) for t in rows) / n) if n else None,
            "answered": stops.get("answer", 0), "out_of_tokens": stops.get("length", 0), "out_of_calls": stops.get("turn_limit", 0),
            "no_parse": stops.get("format", 0),
            "seconds_per_task": round(sum(r.get("seconds", 0) for r in rows.values()) / n, 1) if n else None,
            "calls_per_task": round(sum(len(r.get("calls") or []) for r in rows.values()) / n, 1) if n else None,
            "stops": dict(Counter(r.get("stop") for r in rows.values())),
            "judge": dims, "judge_model": jm, "judge_n": len(js), "judge_best_both_orders": best_both, "judge_tasks_agreeing": len(both)}


def by_situation(model, arm, rows, items):
    out = {}
    for sk in ("way_home", "outing", "meet"):
        rs = [r for tid, r in rows.items() if items[tid]["skill"] == sk]
        if rs:
            out[sk] = {"n": len(rs), "pass": sum(1 for r in rs if r.get("correct")),
                       "discovered_per_task": round(sum(sum(1 for d in picks_of(r) if d.get("status") == "discovered") for r in rs) / len(rs), 2)}
    return out


def traces(model, arm):
    prov, mid = model.split(":", 1)
    p = LAB / "traces" / f"{prov}__{mid.replace('/', '_')}__{arm}@discovery.jsonl"
    if not p.exists():
        return []
    latest = {}
    for t in map(json.loads, p.read_text().splitlines()):
        if t.get("type") == "item" and t.get("stop") != "error":
            latest[t["id"]] = t  # one trace per item: the latest that did not hit a harness error (eval audit, 2026-12-08)
    return list(latest.values())


def program_analysis(model, arm, items):
    progs, per_task, errors, repaired, sigs, hyp = [], [], 0, 0, Counter(), 0
    enc = Counter()
    for t in traces(model, arm):
        it = items.get(t["id"])
        if not it:
            continue
        calls = [e for e in t["events"] if e.get("type") == "tool" and e.get("name") == "discover"]
        per_task.append(len(calls))
        said = " ".join(f"{e.get('reasoning') or ''} {e.get('text') or ''}" for e in t["events"] if e.get("type") == "model")
        hyp += bool(re.search(r"hypothes", said, re.I))
        errs = []
        for e in calls:
            steps = (e.get("args") or {}).get("steps") or []
            try:
                out = json.loads(e.get("output") or "{}")
            except json.JSONDecodeError:
                out = {}
            bad = bool(out.get("error")) or bool(e.get("error"))
            errs.append(bad)
            ops = [s.get("op") for s in steps if isinstance(s, dict)]
            progs.append({"task": t["id"], "ops": ops, "error": bad, "count": out.get("count")})
            sigs[">".join(o for o in ops if o not in ("limit", "rank"))] += 1
            v = it["verify"]
            if not bad:
                kinds = [k for s in steps if isinstance(s, dict) and s.get("op") == "near" for k in (s.get("kinds") or [])]
                cats = {D.cat_of(k) for k in kinds}
                enc["kinds_within_likes"] += bool(cats) and cats <= set(v["kinds"])
                enc["walk_within_limit"] += any(s.get("op") == "near" and float(s.get("max_walk", 99)) <= v["walk_max"] for s in steps if isinstance(s, dict))
                enc["excludes_home"] += any(s.get("op") == "exclude" and s.get("near_station") for s in steps if isinstance(s, dict))
                enc["long_tail"] += "long_tail" in ops
                reach_from = next((st.get("from") for st in steps if isinstance(st, dict) and st.get("op") == "reach"), None)
                enc["right_head"] += (("route" in ops) if it["skill"] == "way_home" else
                                      (isinstance(reach_from, list) and len(reach_from) >= 2) if it["skill"] == "meet" else ("reach" in ops))
                enc["ok_programs"] += 1
        errors += sum(errs)
        repaired += any(errs) and not errs[-1] if errs else 0
    ok = enc.pop("ok_programs", 0)
    return {"programs": len(progs), "tasks": len(per_task), "programs_per_task": round(sum(per_task) / len(per_task), 2) if per_task else None,
            "error_share": round(errors / len(progs), 3) if progs else None, "tasks_repaired": repaired,
            "steps_per_program": round(sum(len(p["ops"]) for p in progs) / len(progs), 2) if progs else None,
            "op_share": {o: round(sum(1 for p in progs if o in p["ops"]) / len(progs), 3) for o in OPS} if progs else {},
            "encodes": {k: round(v / ok, 3) for k, v in enc.items()} if ok else {}, "top_shapes": sigs.most_common(6),
            "tasks_naming_hypotheses": hyp}


def tool_use(model, arm):
    c, near = Counter(), Counter()
    for t in traces(model, arm):
        for e in t["events"]:
            if e.get("type") == "tool":
                c[e["name"]] += 1
                if e["name"] == "search_places":
                    near["with_near" if (e.get("args") or {}).get("near") else "no_near"] += 1
    return {"calls": dict(c), "search_near": dict(near)}


def _places_in(name, out):
    """(place name, station it was shown with) for every place a tool output showed the agent."""
    try:
        o = json.loads(out or "{}")
    except json.JSONDecodeError:
        return []
    if not isinstance(o, dict):
        return []
    if name == "discover":
        return [(r.get("name"), r.get("station")) for r in o.get("results", []) if isinstance(r, dict) and r.get("name") and r.get("kind")]
    if name == "search_places":
        return [(r.get("name"), o.get("near")) for r in o.get("results", []) if isinstance(r, dict) and r.get("name")]
    if name in ("semantic_search", "bm25_search", "dense_search"):
        return [(r.get("name"), r.get("nearest_station") or o.get("near")) for r in o.get("results", []) if isinstance(r, dict) and r.get("name")]
    if name in ("kg_retrieve", "spatial_rag"):
        return [(r.get("name"), r.get("station")) for r in o.get("results", []) if isinstance(r, dict) and r.get("name")]
    if name == "place_facts":
        return [(r.get("name"), r.get("nearest_station")) for r in o.get("matches", []) if isinstance(r, dict) and r.get("name")]
    if name == "graph_neighbors":
        return [(r.get("name"), o.get("node")) for r in o.get("neighbors", []) if isinstance(r, dict) and r.get("kind") not in ("station", "neighborhood", "city")]
    return []


def progress(model, arm, items, K=16):
    """Discovery as a process: after each tool call, how many distinct places the agent has been shown that the checker
    would count as discovered for this person (mean over tasks; a task that stopped keeps its count)."""
    from evals.verify_discover import _pick_status
    curves = []
    for t in traces(model, arm):
        it = items.get(t["id"])
        if not it:
            continue
        v = it["verify"]
        allowed = [x for x in (D.station(n) for n in v["stations"]) if x]
        seen, curve, cache = set(), [0], {}
        for e in t["events"]:
            if e.get("type") != "tool":
                continue
            for nm, st in _places_in(e.get("name"), e.get("output")):
                key = (nm, st)
                if key not in cache:
                    cache[key] = _pick_status({"name": nm, "station": st}, v, allowed, set())
                d = cache[key]
                if d.get("status") == "discovered":
                    seen.add(d["id"])
            curve.append(len(seen))
        curves.append(curve)
    if not curves:
        return None
    mean = [round(sum(c[min(k, len(c) - 1)] for c in curves) / len(curves), 2) for k in range(K + 1)]
    calls = [len(c) - 1 for c in curves]
    return {"mean_seen": mean, "calls_median": sorted(calls)[len(calls) // 2], "tasks": len(curves)}


def _binom2(k, n):
    """Exact two-sided binomial (sign / McNemar) p-value with p = 0.5."""
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n)


def paired(runs):
    """Program vs each other arm on the same tasks: McNemar on pass, sign test on discovered picks."""
    out = []
    for m in sorted(runs):
        P = runs[m].get("discover-program", {})
        for other in ("discover-memory", "discover-search", "discover-bm25", "discover-dense", "discover-vector", "discover-kgrag", "discover-spatialrag", "discover-agenticrag", "discover-graph", "discover-loop"):
            O = runs[m].get(other, {})
            ids = [i for i in P if i in O]
            if len(ids) < 20:
                continue
            disc = lambda r: sum(1 for d in picks_of(r) if d.get("status") == "discovered")  # noqa: E731
            b = sum(1 for i in ids if P[i].get("correct") and not O[i].get("correct"))
            c = sum(1 for i in ids if O[i].get("correct") and not P[i].get("correct"))
            w = sum(1 for i in ids if disc(P[i]) > disc(O[i]))
            lo = sum(1 for i in ids if disc(P[i]) < disc(O[i]))
            out.append({"model": m, "other": other, "n": len(ids), "program_only": b, "other_only": c, "mcnemar_p": round(_binom2(min(b, c), b + c), 4),
                        "more": w, "fewer": lo, "tie": len(ids) - w - lo, "sign_p": round(_binom2(min(w, lo), w + lo), 4)})
    return out


CALL_KINDS = ["new", "nothing_new", "outside", "planning", "error"]


def call_breakdown(model, arm, items):
    """What each tool call achieved: found a new discoverable place, found nothing new, looked outside the request's
    region, planned (route / reach / node lookups), or errored. The 'why' behind many calls and few discoveries."""
    from evals.verify_discover import _pick_status
    c = Counter()
    for t in traces(model, arm):
        it = items.get(t["id"])
        if not it:
            continue
        v = it["verify"]
        allowed = [x for x in (D.station(n) for n in v["stations"]) if x]
        aid = {x["id"] for x in allowed}
        seen = set()
        for e in t["events"]:
            if e.get("type") != "tool":
                continue
            name, args, out = e.get("name"), e.get("args") or {}, e.get("output") or ""
            if name in ("graph_route", "graph_reach", "graph_node") or (name == "discover" and False):
                c["planning"] += 1
                continue
            try:
                o = json.loads(out)
            except json.JSONDecodeError:
                o = {}
            if not isinstance(o, dict) or o.get("error"):
                c["error"] += 1
                continue
            if name == "search_places":
                anc = D.station(args.get("near")) if args.get("near") else None
                if anc is None and args.get("near"):
                    from solver import matches
                    ms = matches(args.get("near"))
                    ns = D.G.G()["near_station"].get(id(ms[0])) if ms else None
                    anc = ns[0] if ns else None
                inside = anc is not None and anc["id"] in aid
            elif name in ("semantic_search", "bm25_search", "dense_search", "kg_retrieve"):
                anc = D.station(args.get("near") or args.get("from_station")) if (args.get("near") or args.get("from_station")) else None
                near_ids = {(D.station(r.get("nearest_station") or r.get("station")) or {}).get("id") for r in o.get("results", []) if isinstance(r, dict)}
                inside = (anc["id"] in aid) if anc else bool(near_ids & aid)
            elif name == "graph_neighbors":
                anc = D.station(o.get("node") or args.get("node"))
                inside = anc is not None and anc["id"] in aid
            elif name == "discover":
                inside = True
            else:
                c["planning"] += 1
                continue
            if not inside:
                c["outside"] += 1
                continue
            new = 0
            for nm, st in _places_in(name, out):
                d = _pick_status({"name": nm, "station": st}, v, allowed, set())
                if d.get("status") == "discovered" and d["id"] not in seen:
                    seen.add(d["id"])
                    new += 1
            c["new" if new else "nothing_new"] += 1
    n = sum(c.values())
    return {"calls": n, **{k: c.get(k, 0) for k in CALL_KINDS}, "share": {k: round(c.get(k, 0) / n, 3) for k in CALL_KINDS} if n else {}}


def judge_quality(judge, runs, items):
    """How good is the judging? Order consistency, position bias, agreement between judges, and agreement with the checker."""
    out = {}
    for jn in sorted({j["judge"] for j in judge}):
        rows = [j for j in judge if j["judge"] == jn and j.get("best")]
        ag = defaultdict(dict)
        for j in rows:
            ag[(j["task"], j["agent_model"])][j["pass"]] = j["best"]
        pairs = [v for v in ag.values() if 1 in v and 2 in v]
        first = sum(1 for j in rows if j["order"].get("A") == j["best"])
        nlists = sum(len(j["order"]) for j in rows) / len(rows) if rows else 0
        def pearson(xs, ys):
            if len(xs) < 4:
                return None
            mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
            vx, vy = sum((a - mx) ** 2 for a in xs), sum((b - my) ** 2 for b in ys)
            return round(sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / math.sqrt(vx * vy), 2) if vx and vy else None
        xs, ys, xt, yt, zt = [], [], [], [], []
        for j in judge:
            if j["judge"] != jn:
                continue
            m = j["agent_model"]
            for arm, sc in (j.get("scores") or {}).items():
                r = runs.get(m, {}).get(arm, {}).get(j["task"])
                if r is not None:
                    xs.append(sum(1 for d in picks_of(r) if d.get("status") == "discovered"))
                    ys.append(sc["surprise"])
                    if arm != "discover-memory":
                        xt.append(xs[-1]); yt.append(ys[-1])
                        zt.append(sum(1 for d in picks_of(r) if d.get("status") in ("known", "lookup", "discovered", "chain")))
        corr, corr_tools = pearson(xs, ys), pearson(xt, yt)
        # The judge sees which picks are invented, off the request or of the wrong kind (fit), but not which are known or
        # lookups. Agreement that survives holding fit fixed is agreement on the blind part.
        rxz, ryz = pearson(xt, zt), pearson(yt, zt)
        partial = (round((corr_tools - rxz * ryz) / math.sqrt((1 - rxz ** 2) * (1 - ryz ** 2)), 2)
                   if None not in (corr_tools, rxz, ryz) and abs(rxz) < 1 and abs(ryz) < 1 else None)
        last = sum(1 for j in rows if j["order"].get(chr(64 + len(j["order"]))) == j["best"])
        out[jn] = {"verdicts": len(rows), "order_consistent": f"{sum(v[1] == v[2] for v in pairs)}/{len(pairs)}",
                   "first_list_chosen": round(first / len(rows), 3) if rows else None, "chance": round(1 / nlists, 3) if nlists else None,
                   "last_list_chosen": round(last / len(rows), 3) if rows else None,
                   "surprise_vs_discovered_r": corr, "surprise_vs_discovered_r_tool_arms": corr_tools,
                   "surprise_vs_discovered_partial_given_fit": partial, "pairs_scored": len(xs)}
    return out


def provenance(model, arm, items):
    """How places get picked: for each final pick, which program call showed it (first, later, none) and at what rank;
    and how well the model chooses: the share of discovered places among those shown vs among those picked."""
    from evals.verify_discover import _pick_status
    src, rank, shown_n, picked_n = Counter(), [], [], []
    shown_disc = shown_all = pick_disc = pick_all = 0
    for t in traces(model, arm):
        it = items.get(t["id"])
        if not it:
            continue
        v = it["verify"]
        allowed = [x for x in (D.station(n) for n in v["stations"]) if x]
        calls = []
        for e in t["events"]:
            if e.get("type") == "tool" and e.get("name") == "discover":
                calls.append(_places_in("discover", e.get("output")))
        if not calls:
            continue
        seen = {}
        for ci, places in enumerate(calls):
            for ri, (nm, st) in enumerate(places):
                if nm not in seen:
                    seen[nm] = (ci, ri, st)
        cache = {}
        for nm, (_, _, st) in seen.items():
            d = _pick_status({"name": nm, "station": st}, v, allowed, set())
            cache[nm] = d.get("status")
            shown_all += 1
            shown_disc += d.get("status") == "discovered"
        row_ = next((r for r in map(json.loads, (LAB / "results" / f"{model.split(':')[0]}__{model.split(':', 1)[1].replace('/', '_')}__{arm}@discovery.jsonl").read_text().splitlines()) if r["id"] == t["id"]), None)
        picks = (row_.get("answer") or {}).get("picks", []) if row_ and isinstance(row_.get("answer"), dict) else []
        det = picks_of(row_) if row_ else []
        shown_n.append(len(seen))
        picked_n.append(len(picks))
        for p_, d in zip(picks, det):
            nm = p_.get("name") if isinstance(p_, dict) else str(p_)
            pick_all += 1
            pick_disc += d.get("status") == "discovered"
            if nm in seen:
                ci, ri, _ = seen[nm]
                src["first program" if ci == 0 else "a later program"] += 1
                rank.append(ri + 1)
            else:
                src["not shown by any program"] += 1
    n = sum(src.values())
    return {"picks": n, "source": {k: round(v / n, 3) for k, v in src.items()} if n else {},
            "median_rank": sorted(rank)[len(rank) // 2] if rank else None, "top5_share": round(sum(r <= 5 for r in rank) / len(rank), 3) if rank else None,
            "shown_per_task": round(sum(shown_n) / len(shown_n), 1) if shown_n else None,
            "picked_per_task": round(sum(picked_n) / len(picked_n), 1) if picked_n else None,
            "discovered_share_shown": round(shown_disc / shown_all, 3) if shown_all else None,
            "discovered_share_picked": round(pick_disc / pick_all, 3) if pick_all else None}


def search_diagnostics(model, arm, items):
    """Why a setup does or does not discover: how much of the request's region it ever looked at (coverage), how many calls
    came back empty, and what its picks turned out to be."""
    cov, zero, calls_n, picks = [], 0, 0, Counter()
    for t in traces(model, arm):
        it = items.get(t["id"])
        if not it:
            continue
        allowed = {x["id"] for x in (D.station(n) for n in it["verify"]["stations"]) if x}
        seen = set()
        for e in t["events"]:
            if e.get("type") != "tool":
                continue
            a = e.get("args") or {}
            try:
                o = json.loads(e.get("output") or "{}")
            except json.JSONDecodeError:
                o = {}
            o = o if isinstance(o, dict) else {}
            name = e.get("name")
            if name == "search_places":
                calls_n += 1
                zero += (o.get("count") == 0)
                s_ = D.station(a.get("near")) if a.get("near") else None
                if s_:
                    seen.add(s_["id"])
            elif name in ("semantic_search", "bm25_search", "dense_search", "kg_retrieve"):
                calls_n += 1
                zero += not o.get("results")
                s_ = D.station(a.get("near") or a.get("from_station")) if (a.get("near") or a.get("from_station")) else None
                if s_:
                    seen.add(s_["id"])
                seen |= {x["id"] for x in (D.station(r.get("nearest_station") or r.get("station")) for r in o.get("results", []) if isinstance(r, dict)) if x}
            elif name == "spatial_rag":  # the region the agent stated: every station in it was searched
                calls_n += 1
                zero += not o.get("results")
                seen |= {x["id"] for x in (D.station(n) for n in (o.get("region") or [])) if x}
                seen |= {x["id"] for x in (D.station(r.get("station")) for r in o.get("results", []) if isinstance(r, dict)) if x}
            elif name == "place_facts":  # a check, not a search; counts as a call
                calls_n += 1
                zero += not o.get("found")
            elif name == "discover":
                calls_n += 1
                ex = D.execute(a.get("steps") or [])
                zero += ("error" in ex) or not (ex.get("places") or ex.get("stations"))
                if "error" not in ex:
                    seen |= set(ex["stations"])  # the engine looked around every station in the program's frame
            elif name and name.startswith("graph_"):
                calls_n += 1
                zero += (o.get("count") == 0)
                for k in ("node", "name", "from_station", "to_station"):
                    s_ = D.station(a.get(k)) if a.get(k) else None
                    if s_:
                        seen.add(s_["id"])
        cov.append(len(seen & allowed) / len(allowed) if allowed else 0)
    for r in (runs_cache.get((model, arm)) or {}).values():
        for d in picks_of(r):
            picks[d.get("status")] += 1
    n = sum(picks.values())
    return {"coverage": round(sum(cov) / len(cov), 3) if cov else None, "empty_calls": round(zero / calls_n, 3) if calls_n else None,
            "calls": calls_n, "picks": {k: round(v / n, 3) for k, v in picks.items()} if n else {}}


runs_cache = {}


def md(bench, rows, sit, progs, tools, judge, pairs=(), calls=None, jq=None):
    models = sorted({r["model"] for r in rows})
    L = ["# C08 discovery study: analysis", "",
         f"Tasks: {bench['n']} ({', '.join(f'{k} {v}' for k, v in bench['skills'].items())}) from {len({i['persona'] for i in bench['items']})} personas; "
         f"rule stated before runs: pass = at least {bench['protocol']['min_valid']} picks fit and at least {bench['protocol']['min_discovered']} are discovered.",
         "Generated by `lab/evals/analyze_discovery.py` from the run files and traces; no model calls.", ""]
    for m in models:
        L += [f"## {m.split(':', 1)[1]}", "", "| arm | pass | 95% CI | answered (ran out of tokens · calls · no parse) | fit / task | discovered / task | unexpected vs memory+search / task | long tail | path ok | invented | $ / task | $ / discovered | reasoning tok / task |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in [r for r in rows if r["model"] == m and "~" not in r["arm"]]:
            L.append(f"| {SHORT[r['arm']]} | {r['pass']}/{r['n']} | {r['ci95'][0]:.2f}–{r['ci95'][1]:.2f} | "
                     f"{r['answered']} ({r['out_of_tokens']} · {r['out_of_calls']} · {r['no_parse']}) | {r['fit_per_task']} | {r['discovered_per_task']} | "
                     f"{r['unexpected_per_task'] if r['unexpected_per_task'] is not None else '—'} | {r['long_tail_share']} | {r['path_ok_share']} | "
                     f"{r['status_share']['invented']:.0%} | {r['cost_per_task']:.5f} | {r['cost_per_discovered'] if r['cost_per_discovered'] else '—'} | {r['reasoning_tokens_per_task']} |")
        L += ["", "Status of every pick (share of all picks; an arm that rarely answers has few picks):", "", "| arm | " + " | ".join(STATUSES) + " |", "|---|" + "---|" * len(STATUSES)]
        for r in [r for r in rows if r["model"] == m and "~" not in r["arm"]]:
            L.append(f"| {SHORT[r['arm']]} | " + " | ".join(f"{r['status_share'][s]:.0%}" for s in STATUSES) + " |")
        L += ["", "By situation (pass, discovered per task):", "", "| arm | way home | outing | meet |", "|---|---|---|---|"]
        for r in [r for r in rows if r["model"] == m and "~" not in r["arm"]]:
            s = sit[(m, r["arm"])]
            L.append(f"| {SHORT[r['arm']]} | " + " | ".join(f"{s[k]['pass']}/{s[k]['n']}, {s[k]['discovered_per_task']}" if k in s else "—" for k in ("way_home", "outing", "meet")) + " |")
        jr = [r for r in rows if r["model"] == m and r["judge_n"] and "~" not in r["arm"]]
        if jr:
            L += ["", f"Judge {jr[0]['judge_model']} (uncalibrated; {jr[0]['judge_tasks_agreeing']} tasks where both orders named the same best list):", "",
                  "| arm | curiosity | fit | surprise | explanation | best in both orders |", "|---|---|---|---|---|---|"]
            for r in jr:
                L.append(f"| {SHORT[r['arm']]} | {r['judge']['curiosity']} | {r['judge']['fit']} | {r['judge']['surprise']} | {r['judge']['explanation']} | {r['judge_best_both_orders']} |")
        L += ["", "Programs and tool use (from the traces):", ""]
        for arm in ("discover-program", "discover-loop"):
            p = progs.get((m, arm))
            if p and p["programs"]:
                L.append(f"- **{SHORT[arm]}**: {p['programs']} programs over {p['tasks']} tasks ({p['programs_per_task']} per task), "
                         f"{p['steps_per_program']} steps each, {p['error_share']:.0%} returned an error, {p['tasks_repaired']} tasks repaired an error, "
                         f"{p['tasks_naming_hypotheses']} tasks name hypotheses. "
                         f"Encodes: " + ", ".join(f"{k} {v:.0%}" for k, v in p["encodes"].items()) + ". "
                         f"Shapes: " + "; ".join(f"`{s or '(none)'}` ×{c}" for s, c in p["top_shapes"][:4]))
        for arm in ("discover-search", "discover-graph"):
            t = tools.get((m, arm))
            if t and t["calls"]:
                L.append(f"- **{SHORT[arm]}**: calls " + ", ".join(f"{k} {v}" for k, v in t["calls"].items()) +
                         (f"; searches with a place to search near: {t['search_near'].get('with_near', 0)}, without: {t['search_near'].get('no_near', 0)}" if t["search_near"] else ""))
        L.append("")
    if pairs:
        L += ["## Paired comparisons: the program arm against each other arm, on the same tasks", "",
              f"McNemar exact test on pass; sign test on discovered picks per task. {2 * len(pairs)} p-values (two per row): with a "
              f"Bonferroni correction a difference needs p < {0.05 / (2 * len(pairs)):.5f}; p-values above that are suggestive, not "
              "findings. Every row compares the first run of each setup.", "",
              "| model | program vs | tasks | pass: program only · other only | McNemar p | discovered: more · fewer · tie | sign p |", "|---|---|---|---|---|---|---|"]
        for q in pairs:
            L.append(f"| {q['model'].split('/')[-1]} | {SHORT[q['other']]} | {q['n']} | {q['program_only']} · {q['other_only']} | {q['mcnemar_p']} | "
                     f"{q['more']} · {q['fewer']} · {q['tie']} | {q['sign_p']} |")
        L.append("")
    if calls:
        L += ["## Why many calls find little: what each tool call achieved", "",
              "Each call classified from the traces: found a new discoverable place inside the request's region · inside the region but "
              "nothing new · outside the region (a station the request does not allow) · planning (route, reach, node lookups) · error.", "",
              "| model | arm | calls / task | new | nothing new | outside the request | planning | error |", "|---|---|---|---|---|---|---|---|"]
        for (m, a), c in calls.items():
            if c["calls"]:
                n = sum(1 for r in rows if r["model"] == m and r["arm"] == a for _ in [0]) and next(r["n"] for r in rows if r["model"] == m and r["arm"] == a)
                L.append(f"| {m.split('/')[-1]} | {SHORT.get(a, a)} | {c['calls'] / n:.1f} | " + " | ".join(f"{c['share'][k]:.0%}" for k in CALL_KINDS) + " |")
        L.append("")
    if jq:
        L += ["## How good is the judging?", "",
              "| judge | verdicts | same best list in both orders | first · last list chosen (chance) | surprise vs checker's discovered count, r (without memory) |", "|---|---|---|---|---|"]
        for jn, q in jq.items():
            L.append(f"| {jn} | {q['verdicts']} | {q['order_consistent']} | {q['first_list_chosen']:.0%} · {q['last_list_chosen']:.0%} ({q['chance']:.0%}) | "
                     f"{q['surprise_vs_discovered_r']} ({q['surprise_vs_discovered_r_tool_arms']}; holding fit fixed: {q.get('surprise_vs_discovered_partial_given_fit')}) · n={q['pairs_scored']} |")
        L.append("")
    LIMIT = lambda a: any(v[:1] in "tc" and v[1:2].isdigit() for v in a.split("~")[1:])  # noqa: E731  ~t32k, ~c28
    lim = [r for r in rows if "~" in r["arm"] and LIMIT(r["arm"])]
    if lim:
        L += ["## Limits: do the conclusions depend on the token and call budgets?", "",
              "The arms that hit a limit, run again with it raised (same model, tasks and prompts; files `arm~tNk` = output tokens "
              "per call, `arm~cN` = model calls). Main runs: 8k tokens per call; calls 1 (memory), 12 (search), 14 (graph tools), "
              "10 (program), 14 (loop).", "",
              "| model | arm | limit | pass | answered (out of tokens · calls) | discovered / task | $ / task | reasoning tok / task |", "|---|---|---|---|---|---|---|---|"]
        for r in lim:
            base_arm, var = r["arm"].split("~", 1)
            b = next((x for x in rows if x["model"] == r["model"] and x["arm"] == base_arm), None)
            for tag, x in (("main", b), (var, r)):
                if x:
                    L.append(f"| {r['model'].split('/')[-1]} | {SHORT.get(base_arm, base_arm)} | {tag} | {x['pass']}/{x['n']} | "
                             f"{x['answered']} ({x['out_of_tokens']} · {x['out_of_calls']}) | {x['discovered_per_task']} | {x['cost_per_task']:.5f} | {x['reasoning_tokens_per_task']} |")
        L.append("")
    v2 = [r for r in rows if r["arm"].endswith("~idx2")]
    if v2:
        L += ["## Index v2: does richer text help retrieval discover?", "",
              "The same retrieval setups, model and requests, with every place's text also saying which creek it sits beside (and "
              "whether it runs underground there), which trail it is on, its street and where it is; chain stores removed.", "",
              "| model | setup | index | pass | answered | fit / task | discovered / task | $ / task |", "|---|---|---|---|---|---|---|---|"]
        for r in v2:
            base_arm = r["arm"].split("~")[0]
            b = next((x for x in rows if x["model"] == r["model"] and x["arm"] == base_arm), None)
            for tag, x in (("v1", b), ("v2", r)):
                if x:
                    L.append(f"| {r['model'].split('/')[-1]} | {SHORT.get(base_arm, base_arm)} | {tag} | {x['pass']}/{x['n']} | {x['answered']} | "
                             f"{x['fit_per_task']} | {x['discovered_per_task']} | {x['cost_per_task']:.5f} |")
        L.append("")
    reps = [r for r in rows if "~r" in r["arm"]]
    if reps:
        L += ["## Repeats: how reliable is one run?", "",
              "The same setup, model and requests run again (files `arm~r2`, `arm~r3`). pass^k = share of requests that pass in all "
              "k runs (τ-bench); discovered / task per run. Only runs with the same prompt, tools and limits are folded together "
              "(lab/evals/manifests.py).", "",
              "| model | setup | runs | pass per run | pass^k | discovered / task per run |", "|---|---|---|---|---|---|"]
        for m in sorted({r["model"] for r in reps}):
            for base_arm in sorted({r["arm"].split("~")[0] for r in reps if r["model"] == m}):
                xs = [x for x in rows if x["model"] == m and (x["arm"] == base_arm or x["arm"].startswith(base_arm + "~r"))]
                xs.sort(key=lambda x: x["arm"])
                from evals.manifests import consistent_reps
                from evals.run import file_of
                rep_of = lambda arm: int(arm.split("~r")[1]) if "~r" in arm else 1  # noqa: E731
                keep, note = consistent_reps({rep_of(x["arm"]): file_of(m, x["arm"] + "@discovery", "traces") for x in xs})
                xs = [x for x in xs if rep_of(x["arm"]) in keep]
                if note:
                    L.append(f"| {m.split('/')[-1]} | {SHORT.get(base_arm, base_arm)} | — | {note} | | |")
                R = [runs_cache.get((m, x["arm"]), {}) for x in xs]
                ids = set.intersection(*(set(r_) for r_ in R)) if R else set()
                allp = sum(1 for i in ids if all(r_[i].get("correct") for r_ in R))
                L.append(f"| {m.split('/')[-1]} | {SHORT.get(base_arm, base_arm)} | {len(xs)} | " + " · ".join(f"{x['pass']}/{x['n']}" for x in xs) +
                         f" | {allp}/{len(ids)} | " + " · ".join(str(x["discovered_per_task"]) for x in xs) + " |")
        L.append("")
    if judge:
        L += ["## The judges", ""]
        for jname in sorted({j["judge"] for j in judge}):
            ag = defaultdict(dict)
            for j in judge:
                if j["judge"] == jname and j.get("best"):
                    ag[(j["task"], j["agent_model"])][j["pass"]] = j["best"]
            pairs = [v for v in ag.values() if 1 in v and 2 in v]
            L.append(f"- **{jname}**: same best list in both orders {sum(v[1] == v[2] for v in pairs)}/{len(pairs)} "
                     f"(the rest change with the order: position bias, or lists too close to call).")
        names = sorted({j["judge"] for j in judge})
        if len(names) == 2:  # agreement between the two judges on the same lists
            best = defaultdict(dict)
            sc = defaultdict(dict)
            for j in judge:
                if j.get("best"):
                    best[(j["task"], j["agent_model"], j["pass"])][j["judge"]] = j["best"]
                for arm, v in (j.get("scores") or {}).items():
                    sc[(j["task"], j["agent_model"], j["pass"], arm)][j["judge"]] = v["surprise"]
            both = [v for v in best.values() if len(v) == 2]
            ss = [v for v in sc.values() if len(v) == 2]
            if both:
                agree = sum(v[names[0]] == v[names[1]] for v in both)
                diffs = [abs(v[names[0]] - v[names[1]]) for v in ss]
                L.append(f"- **Between the judges** (same lists, same order): same best list {agree}/{len(both)}; surprise scores within 1 point "
                         f"{sum(d <= 1 for d in diffs)}/{len(diffs)}.")
        L.append("")
    return "\n".join(L)


def main():
    bench, items, runs, judge_all = load()
    judge = [j for j in judge_all if j.get("set", "main") == "main"]
    judge_r2 = [j for j in judge_all if j.get("set") == "round2"]
    judge_ladder = [j for j in judge_all if j.get("set") == "ladder" and not j.get("error")]
    rows, sit, progs, tools, prog_curves = [], {}, {}, {}, {}
    for m in sorted(runs):
        variants = sorted(a for a in runs[m] if "~" in a and a.split("~")[0] in ARMS)
        for arm in ARMS + variants:
            if runs[m].get(arm):  # a setup with no finished rows yet is left out
                rows.append(arm_stats(m, arm, runs[m][arm], items, runs, judge))
                sit[(m, arm)] = by_situation(m, arm, runs[m][arm], items)
                progs[(m, arm)] = program_analysis(m, arm, items) if arm in ("discover-program", "discover-loop", "discover-program2", "discover-loop2") else None
                tools[(m, arm)] = tool_use(m, arm)
                if "~" not in arm and arm != "discover-memory":
                    prog_curves[(m, arm)] = progress(m, arm, items)
    out = LAB / "results"
    (out / "analysis_discovery.json").write_text(json.dumps({"arms": rows, "situations": {f"{m}|{a}": v for (m, a), v in sit.items()},
                                                             "programs": {f"{m}|{a}": v for (m, a), v in progs.items() if v},
                                                             "tools": {f"{m}|{a}": v for (m, a), v in tools.items()},
                                                             "progress": {f"{m}|{a}": v for (m, a), v in prog_curves.items() if v},
                                                             "paired": paired(runs)}, indent=1))
    pairs = paired(runs)
    for m_ in runs:
        for a_ in runs[m_]:
            runs_cache[(m_, a_)] = runs[m_][a_]
    diag = {(m, a): search_diagnostics(m, a, items) for m in sorted(runs) for a in ("discover-search", "discover-bm25", "discover-dense", "discover-vector", "discover-kgrag", "discover-spatialrag", "discover-agenticrag", "discover-graph", "discover-program", "discover-loop") if a in runs[m]}
    calls = {(m, a): call_breakdown(m, a, items) for m in sorted(runs) for a in ("discover-search", "discover-bm25", "discover-dense", "discover-vector", "discover-kgrag", "discover-spatialrag", "discover-agenticrag", "discover-graph", "discover-program",
                                                                                 "discover-loop", "discover-program2", "discover-loop2") if a in runs[m]}
    jq = judge_quality(judge, runs, items) if judge else {}
    prov = {(m, a): provenance(m, a, items) for m in sorted(runs) for a in ("discover-program", "discover-loop", "discover-program2", "discover-loop2") if a in runs[m]}
    text = md(bench, rows, sit, progs, tools, judge, pairs, calls, jq)
    if judge_r2:
        agg = defaultdict(lambda: defaultdict(list))
        for j in judge_r2:
            for arm, v in (j.get("scores") or {}).items():
                for k in ("curiosity", "fit", "surprise", "explanation"):
                    agg[(j["judge"], j["agent_model"], arm)][k].append(v[k])
        T = ["## Round 2: does `match` and the request check change what the judge sees?", "",
             "The four program arms judged together (blind, both orders), separately from the main five-arm set.", "",
             "| judge | model | arm | curiosity | fit | surprise | explanation | n |", "|---|---|---|---|---|---|---|---|"]
        for (jn, m, arm), d in sorted(agg.items()):
            T.append(f"| {jn.split('/')[-1]} | {m.split('/')[-1]} | {SHORT.get(arm, arm)} | " +
                     " | ".join(f"{sum(d[k]) / len(d[k]):.2f}" for k in ("curiosity", "fit", "surprise", "explanation")) + f" | {len(d['curiosity'])} |")
        text += "\n" + "\n".join(T) + "\n"
    if judge_ladder:
        agg = defaultdict(lambda: defaultdict(list))
        best = defaultdict(lambda: defaultdict(int))
        won = {}
        for j in judge_ladder:
            for arm, v in (j.get("scores") or {}).items():
                for k in ("curiosity", "fit", "surprise", "explanation"):
                    agg[(j["judge"], j["agent_model"], arm)][k].append(v[k])
            if j.get("best"):
                won.setdefault((j["judge"], j["agent_model"], j["task"]), {})[j["pass"]] = j["best"]
        for (jn_, m_, _), v in won.items():
            if v.get(1) and v.get(1) == v.get(2):  # a win that holds in both orders
                best[(jn_, m_)][v[1]] += 1
        T = ["## The ladder judged: every retrieval rung against programs", "",
             "Eight setups' picks for the same request judged together (blind labels, both orders), as a separate set. The checker's "
             "discovered / task is beside the judges' scores for comparison.", "",
             "| judge | model | setup | curiosity | fit | surprise | explanation | best in both orders | discovered / task (checker) | n |", "|---|---|---|---|---|---|---|---|---|---|"]
        for (jn, m, arm), d in sorted(agg.items(), key=lambda kv: (kv[0][0], kv[0][1], -sum(kv[1]["surprise"]) / len(kv[1]["surprise"]))):
            chk = next((r["discovered_per_task"] for r in rows if r["model"] == m and r["arm"] == arm), "—")
            T.append(f"| {jn.split('/')[-1]} | {m.split('/')[-1]} | {SHORT.get(arm, arm)} | " +
                     " | ".join(f"{sum(d[k]) / len(d[k]):.2f}" for k in ("curiosity", "fit", "surprise", "explanation")) +
                     f" | {best[(jn, m)].get(arm, 0)} | {chk} | {len(d['curiosity'])} |")
        text += "\n" + "\n".join(T) + "\n"
    (out / "ANALYSIS_DISCOVERY.md").write_text(text)
    data = json.loads((out / "analysis_discovery.json").read_text())
    data["calls"] = {f"{m}|{a}": v for (m, a), v in calls.items()}
    data["judge_quality"] = jq
    data["provenance"] = {f"{m}|{a}": v for (m, a), v in prov.items()}
    data["diagnostics"] = {f"{m}|{a}": v for (m, a), v in diag.items()}
    P_ = ["## How places get picked: from the engine's lists to the final picks", "",
          "For each final pick: which program showed it (the engine shows at most 15 places per call), at what rank, and how well the "
          "model chooses (share of discovered places among those shown vs among those picked).", "",
          "| model | arm | shown / task | picked / task | from the first program | from a later program | not shown by any program | median rank · top 5 | discovered: shown → picked |",
          "|---|---|---|---|---|---|---|---|---|"]
    for (m, a), v in prov.items():
        if v["picks"]:
            sh = v["source"]
            P_.append(f"| {m.split('/')[-1]} | {SHORT.get(a, a)} | {v['shown_per_task']} | {v['picked_per_task']} | {sh.get('first program', 0):.0%} | "
                      f"{sh.get('a later program', 0):.0%} | {sh.get('not shown by any program', 0):.0%} | {v['median_rank']} · {v['top5_share']:.0%} | "
                      f"{v['discovered_share_shown']:.0%} → {v['discovered_share_picked']:.0%} |")
    (out / "ANALYSIS_DISCOVERY.md").write_text((out / "ANALYSIS_DISCOVERY.md").read_text() + "\n" + "\n".join(P_) + "\n")
    (out / "analysis_discovery.json").write_text(json.dumps(data, indent=1))
    print((out / "ANALYSIS_DISCOVERY.md").read_text()[:4000])


if __name__ == "__main__":
    main()
    from evals import nav
    nav.stamp()  # back-links on every report
