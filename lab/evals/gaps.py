"""The improvement backlog: what the runs say way2bay is missing, ranked. Input for the gis-steward agent.

    .venv/bin/python lab/evals/gaps.py        # -> lab/results/GAPS.md and lab/results/gaps.json

Sources, all from what the harness already records:
- names agents gave that the data does not contain (life tasks, `exists` check): candidate coverage gaps;
- tool look-ups that came back "not found": name-resolution gaps (aliases, spellings);
- items whose tools never returned the deciding value (`no_evidence`): tool or data gaps;
- solvable life tasks an agent declined: the data or tools did not let it see a path;
- benchmark items flagged as bad (lab/data/baygeobench_flags.json): eval gaps;
- the known gaps written in DATA_CARD.md / PROBLEM.md.
Every entry keeps its evidence (item ids, models), so a fix can be checked against the same items afterwards.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(LAB))

from evals.verify import matches  # noqa: E402


def main():
    missing, notfound, declined, noev = defaultdict(set), defaultdict(set), defaultdict(set), defaultdict(set)
    for f in sorted((LAB / "traces").glob("openrouter__*.jsonl")):
        for line in f.read_text().splitlines():
            t = json.loads(line)
            if t.get("type") != "item":
                continue
            who = (t["model"].split("/")[-1], t["id"])
            for e in t.get("events", []):
                if e["type"] == "tool":
                    for m in re.findall(r"not found: ([^\"}]+)", e.get("output") or ""):
                        notfound[m.strip()].add(who)
            for c in t.get("checks") or []:
                if c["check"] == "exists" and not c["ok"] and isinstance(t.get("answer"), dict):
                    for s in t["answer"].get("stops") or []:
                        name = s.get("name") if isinstance(s, dict) else s
                        if name and not matches(s):
                            missing[name].add(who)
                if c["check"] == "answered" and not c["ok"]:
                    declined[t["skill"]].add(who)
    analysis = LAB / "results" / "analysis.json"
    if analysis.exists():
        for ex in json.loads(analysis.read_text()).get("examples", {}).values():
            for e in ex:
                if e["why"] == "no_evidence":
                    noev[e["id"]].add(e["q"][:80])
    flags = json.loads((LAB / "data" / "baygeobench_flags.json").read_text())["flags"] if (LAB / "data" / "baygeobench_flags.json").exists() else []
    known = []
    for doc in ("PROBLEM.md", "DATA_CARD.md"):
        txt = (ROOT / doc).read_text() if (ROOT / doc).exists() else ""
        m = re.search(r"Known gaps:?\n((?:- .+\n(?:  .+\n)*)+)", txt)
        if m:
            known += [re.sub(r"\s+", " ", g).strip("- ").strip() for g in re.split(r"\n- ", m.group(1)) if g.strip()]
    out = {"missing_names": {k: sorted(map(list, v)) for k, v in sorted(missing.items(), key=lambda kv: -len(kv[1]))},
           "not_found_lookups": {k: len(v) for k, v in sorted(notfound.items(), key=lambda kv: -len(kv[1]))},
           "declined_solvable": {k: len(v) for k, v in declined.items()}, "no_evidence_items": {k: sorted(v) for k, v in noev.items()},
           "flagged_items": flags, "known_gaps": known}
    (LAB / "results" / "gaps.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    L = ["# Improvement backlog (generated)", "", "From the runs' traces by `lab/evals/gaps.py`. The gis-steward agent picks one item per cycle, "
         "states what should improve, fixes it, and re-measures. Counts are (model, item) pairs.", ""]
    L += ["## Names agents gave that the data does not contain (coverage or resolution)", ""]
    L += [f"- **{k}**: {len(v)} × ({', '.join(sorted({m for m, _ in v}))})" for k, v in list(missing.items())[:30]] or ["- none yet (needs life-task runs)"]
    L += ["", "## Tool look-ups that found nothing", ""]
    L += [f"- `{k}`: {n}" for k, n in list(out["not_found_lookups"].items())[:30]] or ["- none"]
    L += ["", "## Solvable tasks an agent declined", ""] + ([f"- {k}: {n}" for k, n in out["declined_solvable"].items()] or ["- none yet"])
    L += ["", "## Benchmark items flagged as wrong", ""] + [f"- `{f['id']}`: {f['reason']}" for f in flags]
    L += ["", "## Known data gaps (PROBLEM.md, DATA_CARD.md)", ""] + [f"- {g}" for g in known]
    (LAB / "results" / "GAPS.md").write_text("\n".join(L) + "\n")
    print(f"gaps: {len(missing)} missing names, {len(notfound)} not-found look-ups, {len(flags)} flagged items, {len(known)} known gaps -> lab/results/GAPS.md")


if __name__ == "__main__":
    main()
