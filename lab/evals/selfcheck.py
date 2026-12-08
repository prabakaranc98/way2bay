"""Harness self-check: are the benches, the checkers, the stored runs, the personas, the setups and the ledger sound? Free.

    .venv/bin/python lab/evals/selfcheck.py            # writes lab/results/HARNESS_CHECK.md; exit code 1 if a check fails
    .venv/bin/python lab/evals/selfcheck.py --tools    # also start the MCP server once per toolset and list its tools (slower)

Checks, per bench in the experiment registry (lab/experiments/plan.json):
- **items:** unique ids, text, skill, a gold or a checker;
- **checker sensitivity:** every item's own reference (or gold) passes its checker;
- **checker specificity:** another item's reference, of the same skill and with a different gold, fails (a checker that
  accepts other items' answers is too lenient); an empty answer fails;
- **runs:** every result file's rows belong to the bench, no item twice, endings are known, costs are not negative.
And: personas complete and distinct; every setup's toolsets exist on the MCP server; the ledger against the OpenRouter
key. Sources for why: lab/PRACTICES.md ([T] verifiers that neither reject correct answers nor accept wrong ones;
[SM] code evaluators first).
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(LAB))

PLAN = LAB / "experiments" / "plan.json"
OUT = LAB / "results" / "HARNESS_CHECK.md"
ENDS = {"answer", "turn_limit", "length", "format", "error"}


def grade(item, answer):
    """The bench's own grading: the family checker when the item has one, else the scorer."""
    from evals import verify
    from score import correct
    if item.get("verify"):
        return verify.check(item, answer)[0]
    return correct(item, answer)[0]


def reference(item):
    return item["reference"] if "reference" in item and item["reference"] is not None else item.get("gold")


def check_bench(key, items):
    res = {"bench": key, "items": len(items), "problems": []}
    ids = Counter(i["id"] for i in items)
    res["problems"] += [f"duplicate id {i}" for i, c in ids.items() if c > 1]
    res["problems"] += [f"{i['id']}: no text" for i in items if not (i.get("text") or "").strip()]
    res["problems"] += [f"{i['id']}: no gold and no checker" for i in items if i.get("gold") is None and not i.get("verify")]
    sens, spec, empty, crash = [], [], [], []
    by_skill = defaultdict(list)
    for it in items:
        by_skill[it.get("skill")].append(it)
    rnd = random.Random(20261208)
    for it in items:
        ref = reference(it)
        try:
            sens.append((it["id"], bool(grade(it, ref))))
            empty.append((it["id"], not grade(it, None)))
            others = [o for o in by_skill[it.get("skill")] if o["id"] != it["id"] and json.dumps(o.get("gold"), sort_keys=True, default=str) != json.dumps(it.get("gold"), sort_keys=True, default=str)]
            if others:
                o = rnd.choice(others)
                spec.append((it["id"], not grade(it, reference(o)), o["id"]))
        except Exception as e:  # noqa: BLE001
            crash.append(f"{it['id']}: {type(e).__name__}: {str(e)[:120]}")
    res["sensitivity"] = (sum(ok for _, ok in sens), len(sens))
    res["specificity"] = (sum(ok for _, ok, _ in spec), len(spec))
    res["empty_fails"] = (sum(ok for _, ok in empty), len(empty))
    res["problems"] += [f"{i}: its own reference does not pass" for i, ok in sens if not ok]
    res["problems"] += crash
    res["lenient"] = [f"{i} accepts the reference of {o}" for i, ok, o in spec if not ok]
    return res


def check_runs(key, bench):
    from evals.run import label_of
    suffix = label_of("X", bench)[1:]
    ids = {i["id"] for i in bench["items"]}
    out = []
    for p in sorted((LAB / "results").glob("*__*__*.jsonl")):
        lab = p.stem.split("__")[-1]
        if (suffix and not lab.endswith(suffix)) or (not suffix and "@" in lab):
            continue
        rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        ok = [r for r in rows if r.get("stop") != "error"]
        c = Counter(r["id"] for r in ok)
        probs = []
        if [r for r in rows if r.get("id") not in ids]:
            probs.append(f"{sum(1 for r in rows if r.get('id') not in ids)} rows not in this bench (an older bench version)")
        if [i for i, n in c.items() if n > 1]:
            probs.append(f"{sum(1 for n in c.values() if n > 1)} items twice")
        if [r for r in rows if r.get("stop") not in ENDS]:
            probs.append("unknown endings")
        if [r for r in rows if (r.get("cost_usd") or 0) < 0]:
            probs.append("negative cost")
        out.append((p.name, len(ok), probs))
    return out


def check_personas():
    p = LAB / "data" / "discovery_personas.json"
    if not p.exists():
        return ["no persona file"]
    P = json.loads(p.read_text())
    P = P.get("personas", P) if isinstance(P, dict) else P
    probs = []
    need = Counter(k for x in P for k in x)
    common = [k for k, n in need.items() if n >= len(P) * 0.8]
    for x in P:
        miss = [k for k in common if k not in x or x[k] in (None, "", [])]
        if miss:
            probs.append(f"{x.get('id')}: missing {', '.join(miss)}")
    homes = Counter(json.dumps(x.get("home"), sort_keys=True, default=str) for x in P)
    probs += [f"{n} personas share the home {h[:60]}" for h, n in homes.items() if n > 1]
    return probs, len(P), common


def check_setups(start_servers=False):
    from agents.baygeo.agent import ARMS
    src = (LAB / "mcp" / "server.py").read_text()
    import re
    m = re.search(r"TOOLSETS = \{([^}]*)\}", src)
    known = set(re.findall(r'"(\w+)"', m.group(1))) if m else set()
    probs = []
    used = sorted({t for a in ARMS.values() if a["tools"] for t in a["tools"].split(",")})
    probs += [f"toolset {t} is used by a setup but not served" for t in used if t not in known]
    listed = {}
    if start_servers:
        for t in used:
            r = subprocess.run([str(ROOT / ".venv" / "bin" / "python"), "lab/mcp/server.py", "--tools", t, "--list"], cwd=ROOT,
                               capture_output=True, text=True, timeout=300)
            try:
                listed[t] = [x["name"] for x in json.loads(r.stdout)]
            except json.JSONDecodeError:
                probs.append(f"toolset {t}: the server did not list its tools")
            if t in listed and not listed[t]:
                probs.append(f"toolset {t}: no tools")
    return probs, used, listed


def check_ledger():
    from agents.models import openrouter_key_usage
    from evals import ledger
    k = openrouter_key_usage() or {}
    spent = ledger.spent()
    gap = (k.get("usage") or 0) - spent
    return spent, k, gap


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tools", action="store_true")
    a = ap.parse_args()
    P = json.loads(PLAN.read_text())
    L = ["# Harness self-check", "", "*Generated by `lab/evals/selfcheck.py`; no model calls. A failed check is a bug in the "
         "harness or the data, not in an agent.*", "",
         "## Checkers", "", "| bench | items | own reference passes | another item's reference fails | empty answer fails | problems |",
         "|---|---|---|---|---|---|"]
    failed = 0
    benches = {k: json.loads((ROOT / p).read_text()) for k, p in P["benches"].items() if (ROOT / p).exists()}
    lenient = []
    for k, b in benches.items():
        r = check_bench(k, b["items"])
        failed += len(r["problems"])
        lenient += [f"{k}: {x}" for x in r["lenient"]]
        f = lambda t: f"{t[0]}/{t[1]}"  # noqa: E731
        L.append(f"| {k} | {r['items']} | {f(r['sensitivity'])} | {f(r['specificity'])} | {f(r['empty_fails'])} | "
                 f"{'; '.join(r['problems'][:4]) + (' …' if len(r['problems']) > 4 else '') if r['problems'] else '—'} |")
    if lenient:
        L += ["", f"Lenient checks ({len(lenient)}): an item that accepts another item's reference. Not always a bug (two "
              "items can share a right answer), but each is worth a look:", ""] + [f"- {x}" for x in lenient[:15]] + \
             ([f"- … {len(lenient) - 15} more"] if len(lenient) > 15 else [])
    L += ["", "## Stored runs", "", "| bench | file | rows | problems |", "|---|---|---|---|"]
    for k, b in benches.items():
        if k == "qa-0.1.1":
            continue
        for name, n, probs in check_runs(k, b):
            if probs:
                L.append(f"| {k} | {name} | {n} | {'; '.join(probs)} |")
    L.append("")
    pr = check_personas()
    if isinstance(pr, tuple):
        probs, n, fields = pr
        L += ["## Personas", "", f"{n} personas; fields most have: {', '.join(fields)}.", ""] + ([f"- {x}" for x in probs] or ["No problems."]) + [""]
        failed += len([x for x in probs if "missing" in x])
    sp, used, listed = check_setups(a.tools)
    failed += len(sp)
    L += ["## Setups and toolsets", "", f"Toolsets used by setups: {', '.join(used)}." +
          (" Listed by the server: " + "; ".join(f"{t}: {', '.join(v)}" for t, v in listed.items()) if listed else " (run with --tools to start each.)"),
          ""] + ([f"- {x}" for x in sp] or ["Every toolset a setup uses is served."]) + [""]
    spent, k, gap = check_ledger()
    L += ["## Budget", "", f"Ledger ${spent:.4f}; OpenRouter key usage ${k.get('usage', 0):.4f} of {k.get('limit')} "
          f"(difference ${gap:.4f}: calls in flight when a run was stopped, and calls outside the Lab, are not in the ledger).", ""]
    OUT.write_text("\n".join(L) + "\n")
    try:
        from evals import nav
        nav.stamp()
    except Exception:  # noqa: BLE001
        pass
    print("\n".join(L[:20]))
    print(f"\n{failed} failing checks -> {OUT.relative_to(ROOT)}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
