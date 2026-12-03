"""Scoring for BayGeoBench answers. One function, used by every condition."""
from __future__ import annotations

import re

import geo


def _n(s):
    s = geo.norm(s)
    s = re.sub(r"\b(bart|caltrain|station)\b", " ", s)
    return " ".join(s.split())


def _num(x):
    if isinstance(x, (int, float)):
        return float(x)
    m = re.search(r"-?\d+(?:\.\d+)?", str(x or "").replace(",", ""))
    return float(m.group()) if m else None


def correct(item, answer) -> tuple[bool, bool]:
    """Returns (strict, lenient). Lenient differs only for compass directions (adjacent octant accepted)."""
    g, t = item["gold"], item["answer_type"]
    if answer is None:
        return False, False
    if t == "number":
        a = _num(answer)
        if a is None or g is None:
            return False, False
        tol = item.get("tolerance_abs")
        ok = abs(a - g) <= tol if tol is not None else abs(a - g) <= item.get("tolerance_rel", 0.1) * max(abs(g), 1)
        return ok, ok
    a, gn = _n(answer), _n(g)
    strict = a == gn or (len(gn) > 3 and (a.startswith(gn) or gn in a.split(" / ")))
    if t == "name" and not strict and gn and a:
        strict = gn in a or a in gn
    lenient = strict
    if item.get("accept_adjacent") and not strict and a in geo.COMPASS:
        i, j = geo.COMPASS.index(a), geo.COMPASS.index(g)
        lenient = min((i - j) % 8, (j - i) % 8) == 1
    return strict, lenient
