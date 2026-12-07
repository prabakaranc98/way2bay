"""Deterministic curation of the evaluator's proposed tasks. No LLM decides anything here.

For each proposal: run `gold_sql` twice on the atlas (the same tables the agents query) and keep the task only if
- the query runs, returns at least one row, and the first value is not empty;
- both runs agree (deterministic);
- a ranking (ORDER BY ... LIMIT 1) has no tie at the top: run again with LIMIT 2 and compare column 2;
- a name answer does not appear in the question;
- a choice answer is one of its options, and there are 2-4 distinct options;
- it is not a duplicate (same query, or a question over 85% similar to a kept one).
Numbers are stored as numbers with a relative tolerance (default 5%).
"""
from __future__ import annotations

import csv
import difflib
import io
import re

import geo
from sqltool import AtlasTool

_ATLAS = None


def atlas():
    global _ATLAS
    if _ATLAS is None:
        _ATLAS = AtlasTool()
    return _ATLAS


def run_rows(sql: str):
    out = atlas()(sql)
    if out.startswith("error"):
        return None, out
    rows = list(csv.reader(io.StringIO(out.split("... (")[0])))
    return rows, None


def as_number(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return int(x) if x == int(x) and abs(x) < 1e12 else round(x, 4)


def check(task: dict, kept: list[dict]) -> tuple[dict | None, str]:
    sql = task["gold_sql"].strip().rstrip(";")
    rows, err = run_rows(sql)
    if err:
        return None, f"query error: {err[:160]}"
    if len(rows) < 2 or not rows[1] or rows[1][0] in ("", "NULL", "None", "nan"):
        return None, "empty result"
    rows2, _ = run_rows(sql)
    if rows2 != rows:
        return None, "not deterministic"
    gold_raw = rows[1][0]
    if re.search(r"order\s+by", sql, re.I) and re.search(r"limit\s+1\s*$", sql, re.I):
        top2, _ = run_rows(re.sub(r"limit\s+1\s*$", "LIMIT 2", sql, flags=re.I))
        if top2 and len(top2) > 2:
            if len(top2[1]) < 2:
                return None, "ranking without its value in column 2"
            if top2[1][1:] == top2[2][1:]:
                return None, f"tie at the top ({top2[1][0]} / {top2[2][0]})"
    t = task["answer_type"]
    item = {"skill": task["family"], "text": task["question"].strip(), "answer_type": t}
    if t == "number":
        g = as_number(gold_raw)
        if g is None:
            return None, f"number task, non-numeric gold {gold_raw!r}"
        item.update(gold=g, tolerance_rel=task.get("tolerance_rel") or 0.05)
    else:
        if geo.norm(gold_raw) and geo.norm(gold_raw) in geo.norm(task["question"]) and t == "name":
            return None, "answer appears in the question"
        item["gold"] = gold_raw
        if t == "choice":
            opts = [o for o in (task.get("options") or []) if o]
            if not 2 <= len(set(map(geo.norm, opts))) <= 4:
                return None, "choice needs 2-4 distinct options"
            match = [o for o in opts if geo.norm(o) == geo.norm(gold_raw)]
            if not match:
                return None, f"gold {gold_raw!r} is not one of the options"
            item.update(gold=match[0], options=opts)
    q = geo.norm(task["question"])
    for k in kept:
        if geo.norm(k["gold_sql"]) == geo.norm(sql):
            return None, "duplicate query"
        if difflib.SequenceMatcher(None, q, geo.norm(k["text"])).ratio() > 0.85:
            return None, f"near-duplicate of {k['id']}"
    item.update(gold_sql=sql, steps=task.get("steps", []), tables=task.get("tables", []), why=task.get("why", ""))
    return item, "kept"
