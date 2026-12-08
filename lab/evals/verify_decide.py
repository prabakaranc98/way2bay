"""Checker for decision and fellowship tasks (way2bay-Bench): is the choice feasible and on the Pareto frontier?

A choice passes when it is a feasible candidate (within the request's limits) that no other candidate beats on every
objective. When it fails, the check names a candidate that beats it everywhere, so the error is concrete. For lists:
precision (share of the options that are on the frontier) and recall (share of the frontier listed); a list passes with
precision >= 0.8 and recall >= 0.6 (stated before any run, 2026-12-08). Stations resolve as people write them.
"""
from __future__ import annotations

import discover as D


def _name(x):
    s = D.station(x) if x else None
    return s["name"] if s else None


def _dominator(name, cands, obj):
    sign = {a: (1 if d == "min" else -1) for a, d in obj.items()}
    me = next(c for c in cands if c["station"] == name)
    for c in cands:
        if c is not me and all(sign[a] * c[a] <= sign[a] * me[a] for a in obj) and any(sign[a] * c[a] < sign[a] * me[a] for a in obj):
            return c["station"]
    return None


def check(item, answer):
    v = item["verify"]
    front, cands, obj = set(v["frontier"]), v["candidates"], v["objectives"]
    feasible = {c["station"] for c in cands}
    a = answer if isinstance(answer, dict) else {}
    if v["format"] == "choice":
        name = _name(a.get("choice"))
        if not name:
            return False, [{"check": "choice", "ok": False, "note": f"not a station: {a.get('choice')!r}"}]
        if name not in feasible:
            return False, [{"check": "feasible", "ok": False, "note": f"{name} breaks a limit of the request"}]
        if name in front:
            return True, [{"check": "pareto", "ok": True, "note": f"{name} is on the frontier ({len(front)} options)"}]
        return False, [{"check": "pareto", "ok": False, "note": f"{name} is beaten on every objective by {_dominator(name, cands, obj)}"}]
    opts = {n for n in (_name(x) for x in (a.get("options") or [])) if n}
    if not opts:
        return False, [{"check": "options", "ok": False, "note": "no stations listed"}]
    prec, rec = len(opts & front) / len(opts), len(opts & front) / len(front)
    return prec >= 0.8 and rec >= 0.6, [{"check": "precision", "ok": prec >= 0.8, "note": f"{prec:.0%} of the options are on the frontier"},
                                       {"check": "recall", "ok": rec >= 0.6, "note": f"{rec:.0%} of the frontier listed"}]
