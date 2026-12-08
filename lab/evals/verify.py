"""Checkers for life tasks (C03): small deterministic functions over the published data. A task passes only if
every one of its checks passes (TravelPlanner's "final pass"); each check's result is kept for the analysis.

Names are resolved leniently: an answer may give a name or an id. A name matches every place with that name, and
a check passes if any match satisfies it, so a chain store or a duplicate name is not held against the agent.
"""
from __future__ import annotations

import math
import re

import geo

from solver import index, matches, walk_min  # noqa: E402  (one resolver for the solver and the checks)


_NB = None


def neighborhoods():
    """SF neighborhood attributes for personal tasks (calm, slope, transit, rent)."""
    global _NB
    if _NB is None:
        import duckdb
        rows = duckdb.connect().execute(f"SELECT neighborhood, calm, slope_mean_pct, min_stanford, min_berkeley, rent_median_wavg, walk15 "
                                        f"FROM '{(geo.DATA / 'parquet' / 'neighborhoods.parquet').as_posix()}'").fetchall()
        _NB = {geo.norm(r[0]): dict(zip(("neighborhood", "calm", "slope", "min_stanford", "min_berkeley", "rent", "walk15"), r)) for r in rows}
    return _NB


def abstained(answer) -> bool:
    """Says the data cannot answer, and gives no answer anyway (a hedged number is not an abstention; eval audit 2026-12-08)."""
    text = answer if isinstance(answer, str) else str((answer or {}).get("answer", answer)) if isinstance(answer, dict) else str(answer)
    says = re.search(r"cannot|can't|not (available|in the data|possible|covered)|no data|unknown|unanswerable|does not exist|doesn't exist", text, re.I)
    gives = re.search(r"\b(about|around|roughly|approximately|~)?\s*\d+(\.\d+)?\s*(min|minutes|km|miles?|m\b|\$|%|hours?)", text, re.I)
    return bool(says) and not gives


# ------------------------------------------------------------------ the checks of each family
def check(item, answer) -> tuple[bool, list[dict]]:
    v = item["verify"]
    fam = v["family"]
    if fam == "decide":  # way2bay-Bench decision and fellowship tasks: feasible and on the Pareto frontier
        from evals.verify_decide import check as check_decide
        return check_decide(item, answer)
    if fam == "discover":  # C08 discovery tasks have their own checker
        from evals.verify_discover import check as check_discover
        return check_discover(item, answer)
    res = []

    def add(name, ok, note=""):
        res.append({"check": name, "ok": bool(ok), "note": note})

    if fam == "abstain":
        add("abstains", abstained(answer))
        return all(r["ok"] for r in res), res
    if answer is None or abstained(answer) and not isinstance(answer, dict):
        add("answered", False, "no answer, or declined a solvable task")
        return False, res
    a = answer if isinstance(answer, dict) else {}
    anchor = v.get("anchor")

    if fam in ("explore", "living", "experience", "memory"):
        stops = a.get("stops") or []
        if not isinstance(stops, list) or not stops:
            add("answered", False, "no stops")
            return False, res
        cands = [[m for m in matches(s) if m["kind"] in v["kinds"]] for s in stops]
        add("exists", all(cands), f"{sum(bool(c) for c in cands)}/{len(stops)} named places found")
        need = list(v.get("categories", []))
        # assign each required category to a distinct stop that has a matching record (any order)
        got, used = 0, set()
        for cat in need:
            for i, c in enumerate(cands):
                if i not in used and any(m["cat"] == cat for m in c):
                    used.add(i); got += 1; break
        if need:
            add("category", got == len(need), f"{got}/{len(need)} required kinds covered")
        if v.get("count"):
            add("count", len(stops) >= v["count"], f"{len(stops)} of {v['count']}")
        pos = [None] * len(cands)
        if fam == "explore":  # a walk: anchor -> stop 1 -> stop 2 ...; choose the records that make it work best
            prev, legs = anchor, []
            for i, c in enumerate(cands):
                if not c:
                    legs.append(math.inf); continue
                best = min(c, key=lambda m: walk_min(prev, m))
                legs.append(walk_min(prev, best)); pos[i] = best; prev = best
            add("walk_leg", all(l <= v["leg_max"] for l in legs), "legs " + ", ".join(f"{l:.1f}" for l in legs))
            add("walk_total", sum(legs) <= v["total_max"], f"total {sum(legs):.1f} of {v['total_max']}")
        else:
            near = v["home"] if fam == "memory" else anchor
            for i, c in enumerate(cands):
                if c:
                    pos[i] = min(c, key=lambda m: walk_min(near, m))
            if v.get("leg_max"):
                d = [walk_min(near, p) if p else math.inf for p in pos]
                add("walk_from_home" if fam == "memory" else "walk_from_anchor", all(x <= v["leg_max"] for x in d),
                    ", ".join(f"{x:.1f}" for x in d))
        add("distinct", len({geo.norm(p["name"]) for p in pos if p}) == len([p for p in pos if p]), "")
        if fam == "experience":
            add("kind_of_place", all(p and any(m["cat"] in v["cats_any"] for m in c) for p, c in zip(pos, cands)), "places to visit, not offices")
            add("within", all(p and geo.haversine(anchor["lon"], anchor["lat"], p["lon"], p["lat"]) <= v["radius_km"] * 1000 for p in pos),
                f"within {v['radius_km']} km of {anchor['name']}")
            add("fame_at_least", all(p and max(m["fame"] or 0 for m in c) >= v["fame_min"] for p, c in zip(pos, cands)), f"≥ {v['fame_min']} languages")
            nbs = [geo.neighborhood_of(p["lon"], p["lat"]) if p else None for p in pos]
            add("distinct_neighborhoods", None not in nbs and len(set(nbs)) == len(nbs), " / ".join(map(str, nbs)))
        if fam == "memory":
            been = {geo.norm(x) for x in v["been"]}
            add("not_visited", all(geo.norm(p["name"]) not in been for p in pos if p), "")
        return all(r["ok"] for r in res), res

    if fam == "personal":
        nb = neighborhoods().get(geo.norm(a.get("neighborhood") or ""))
        add("exists", nb is not None, str(a.get("neighborhood")))
        if nb is None:
            return False, res
        add("calm_at_least", nb["calm"] is not None and nb["calm"] >= v["calm_min"], f"calm {nb['calm']} vs ≥ {v['calm_min']}")
        add("slope_at_most", nb["slope"] is not None and nb["slope"] <= v["slope_max"], f"slope {nb['slope']} vs ≤ {v['slope_max']}")
        val = nb[v["objective"]]
        add("optimal", val is not None and val <= v["best"] * 1.03, f"{v['objective']} {val} vs best {v['best']}")
        return all(r["ok"] for r in res), res

    if fam == "culture":
        nbname = a.get("neighborhood") or ""
        stops = a.get("stops") or []
        cands = [[m for m in matches(st) if m["kind"] == "place"] for st in stops]
        add("exists", bool(stops) and all(cands), f"{sum(bool(c) for c in cands)}/{len(stops)} named places found")
        got, used, pos = 0, set(), []
        for cat in v["categories"]:
            for i, c in enumerate(cands):
                if i not in used and any(m["cat"] == cat for m in c):
                    used.add(i); got += 1; break
        add("category", got == len(v["categories"]), f"{got}/{len(v['categories'])} kinds covered")
        # choose, per stop, the record inside the named neighborhood when there is one
        for c in cands:
            inside = [m for m in c if geo.neighborhood_of(m["lon"], m["lat"]) == geo.neighborhood_of(m["lon"], m["lat"]) and geo.norm(geo.neighborhood_of(m["lon"], m["lat"]) or "") == geo.norm(nbname)]
            pos.append((inside or c or [None])[0])
        add("in_neighborhood", all(p and geo.norm(geo.neighborhood_of(p["lon"], p["lat"]) or "") == geo.norm(nbname) for p in pos), nbname)
        pair = [walk_min(p, q) for i, p in enumerate(pos) for q in pos[i + 1:] if p and q]
        add("walk_between", bool(pair) and max(pair) <= v["leg_max"], f"max pairwise {max(pair) if pair else 0:.1f} of {v['leg_max']}")
        add("distinct", len({geo.norm(p["name"]) for p in pos if p}) == len([p for p in pos if p]), "")
        return all(r["ok"] for r in res), res

    if fam == "graph":
        import graph as G
        stn = lambda x: next((m["id"] for m in matches(x) if m["kind"] == "station"), None)  # noqa: E731
        kind = v["kind"]
        if kind == "reach":
            want = {stn(x["name"]) for x in G.graph_reach(v["from"], v["max_minutes"])["stations"]}
            got = {stn(x if isinstance(x, str) else (x or {}).get("name")) for x in (a.get("stations") or [])} - {None}
            prec = len(got & want) / len(got) if got else 0.0
            rec = len(got & want) / len(want) if want else 0.0
            add("precision", prec >= 0.8, f"{prec:.2f}"); add("recall", rec >= 0.8, f"{rec:.2f}")
        elif kind == "route":
            r = G.graph_route(v["from"], v["to"])
            try:
                mins = float(a.get("riding_minutes"))
            except (TypeError, ValueError):
                mins = None
            add("riding_minutes", mins is not None and abs(mins - r["riding_minutes"]) <= 0.05 * r["riding_minutes"] + 0.5,
                f"said {mins}, graph {r['riding_minutes']}")
            want = {stn(x) for x in r["system_changes_at"]}
            got = {stn(x) for x in (a.get("change_at") or [])} - {None}
            add("change_at", got == want or (not want and not got), f"said {sorted(map(str, got))}, graph {sorted(map(str, want))}")
        elif kind == "hop":
            reach = {stn(x["name"]): x["riding_minutes"] for x in G.graph_reach(v["from"], v["max_minutes"])["stations"]}
            counts = {sid: sum(1 for t, w in G.G()["station_near"].get(sid, []) if t["cat"] == v["cat"] and w <= v["walk"]) for sid in reach}
            best = max(counts.values()) if counts else 0
            sid = stn(a.get("station"))
            add("reachable", sid in reach, f"{a.get('station')} within {v['max_minutes']} riding minutes")
            add("best_count", sid in counts and counts[sid] == best and best > 0, f"{counts.get(sid)} vs best {best}")
        return all(r["ok"] for r in res), res

    if fam == "opportunities":
        pairs = a.get("companies") or []
        ok_pairs, names = 0, []
        for p in pairs if isinstance(pairs, list) else []:
            comp = [m for m in matches(p.get("company") if isinstance(p, dict) else p) if m["kind"] == "ai_company"]
            sta = [m for m in matches(p.get("station")) if m["kind"] == "station" and m["cat"] in v["systems"]] if isinstance(p, dict) else []
            good = [c for c in comp if c["stage"] in v["stages"] and any(walk_min(s, c) <= v["leg_max"] for s in sta)]
            ok_pairs += bool(good); names.append(geo.norm(comp[0]["name"]) if comp else None)
        add("count", len(pairs) >= v["count"], f"{len(pairs)} of {v['count']}")
        add("company_stage_and_walk", ok_pairs >= v["count"], f"{ok_pairs} pairs satisfy stage + walk")
        add("distinct", len(set(n for n in names if n)) == len([n for n in names if n]), "")
        return all(r["ok"] for r in res), res

    if fam == "routine":
        _, _, cities = index()
        c = cities.get(geo.norm(a.get("city") or ""))
        if c and c["city"] in v.get("exclude", []):
            c = None
        add("exists", c is not None, f"{a.get('city')} (excluded: {', '.join(v.get('exclude', []))})")
        if c is None:
            return False, res
        add("budget", c["hud_0br"] is not None and c["hud_0br"] <= v["budget"], f"HUD studio {c['hud_0br']} vs {v['budget']}")
        week = 2 * (v["stanford_days"] * (c["min_stanford"] or 1e9) + v["berkeley_days"] * (c["min_berkeley"] or 1e9))
        add("optimal", week <= v["best_weekly"] * 1.03, f"{week:.0f} vs best {v['best_weekly']:.0f} min/week")
        wm = a.get("weekly_minutes")
        try:
            wm = float(wm)
        except (TypeError, ValueError):
            wm = None
        add("weekly_minutes", wm is not None and abs(wm - week) <= 0.05 * week, f"said {wm}, data {week:.0f}")
        return all(r["ok"] for r in res), res
    raise ValueError(fam)
