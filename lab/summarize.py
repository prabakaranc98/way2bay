"""Combine baselines and any LLM runs into lab/results/summary.json for the Lab page."""
from __future__ import annotations

import json
from collections import defaultdict

import geo

ROOT = geo.ROOT


def main():
    bench = json.loads((ROOT / "lab" / "data" / "baygeobench.json").read_text())
    skills = bench["skills"]
    base = json.loads((ROOT / "lab" / "results" / "baselines.json").read_text())["summary"]
    rows = [
        {"condition": "Always the first option (floor)", "kind": "floor", "by_skill": {k: base["always_first"][k]["strict"] for k in skills},
         "all": base["always_first"]["_all"]["strict"], "n": base["always_first"]["_all"]["n"], "note": "Choice: first option. Number: the skill's median gold."},
        {"condition": "Map tools called directly (oracle)", "kind": "oracle", "by_skill": {k: base["tools_oracle"][k]["strict"] for k in skills},
         "all": base["tools_oracle"]["_all"]["strict"], "n": base["tools_oracle"]["_all"]["n"], "note": "Gold uses the same functions: an upper bound that checks the tools, not intelligence."},
    ]
    LABEL = {"closed": "closed-book", "bespoke": "8 map tools (MCP)", "sql": "SQL, FreeHand-style (MCP)", "guided": "guided: map tools + SQL",
             "analyst": "analyst: map tools + atlas SQL"}
    for f in sorted((ROOT / "lab" / "results").glob("*__*__*.jsonl")):
        provider, model, harness = f.stem.split("__")
        if provider in ("mock", "oracle") or "@" in harness:  # life-task runs are summarised separately below
            continue
        recs = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        clean = [r for r in recs if not r.get("fallback") and r.get("stop") != "error"]
        if len(clean) < 20:  # smoke runs (a few items) are not results
            continue
        by = defaultdict(list)
        for r in clean:
            by[r["skill"]].append(r["correct"])
        n = len(clean)
        rows.append({"condition": f"{recs[0].get('model', model)} · {LABEL.get(harness, harness)}", "kind": harness, "provider": provider,
                     "by_skill": {k: (sum(v) / len(v) if v else None) for k, v in ((k, by.get(k, [])) for k in skills)},
                     "all": sum(r["correct"] for r in clean) / n, "n": n, "fallbacks_excluded": len(recs) - n,
                     "tool_calls_mean": sum(len(r.get("calls", [])) for r in clean) / n,
                     "cost_usd": round(sum(r.get("cost_usd", 0) or 0 for r in clean), 4),
                     "cost_per_correct": round(sum(r.get("cost_usd", 0) or 0 for r in clean) / max(1, sum(r["correct"] for r in clean)), 5),
                     "format_errors": sum(1 for r in clean if r.get("format_error")),
                     "note": f"{n} items · ${sum(r.get('cost_usd', 0) or 0 for r in clean):.3f}"})
    routing = base["rule_parser_routing"]
    routable = {k: sum(n for intent, n in v.items() if intent != "search") / sum(v.values()) for k, v in routing.items()}
    out = {"bench": {"name": bench["name"], "version": bench["version"], "frozen": bench["frozen"], "n": bench["n"],
                     "skills": {k: sum(1 for i in bench["items"] if i["skill"] == k) for k in skills},
                     "examples": {k: next(i["text"] for i in bench["items"] if i["skill"] == k) for k in skills}},
           "rows": rows, "parser_routable": routable, "parser_routing": routing}
    life_path = ROOT / "lab" / "results" / "analysis_life.json"
    if life_path.exists():  # life tasks (C03-C06): pass rate, families, process and efficiency per model and arm
        keep = ("model_calls", "reasoning_tokens", "progress", "invented_places", "grounded", "spec_exact")
        out["life"] = [{"model": r["model"].split(":")[-1], "arm": r["arm"], "n": r["n"], "rate": r["rate"], "ci95": r["ci95"],
                        "by_family": r["by_family"], "cost_per_pass": r["cost_per_pass"], "false_declines": r["false_declines"],
                        "solvable": r["solvable"], "seconds": r.get("mean_seconds"),
                        "process": {k: v for k, v in (r.get("process") or {}).items() if k in keep}}
                       for r in json.loads(life_path.read_text()) if not r["model"].startswith(("mock", "oracle"))]
    (ROOT / "lab" / "results" / "summary.json").write_text(json.dumps(out, indent=1))
    print(f"summary: {len(rows)} conditions")


if __name__ == "__main__":
    main()
