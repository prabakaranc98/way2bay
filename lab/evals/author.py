"""Write BayGeoBench v0.2 candidates with the evaluator agent, then curate them deterministically.

    .venv/bin/python lab/evals/author.py --model openrouter:deepseek/deepseek-v4.1-flash-1017 --per-family 8 --max-usd 0.30

For each family the evaluator explores the data through the MCP server and proposes tasks (structured output);
the curator runs every gold query and keeps only sound tasks. Writes:
  lab/data/baygeobench_v0.2_candidates.json   kept tasks, in the benchmark format (for the owner's review)
  lab/data/baygeobench_v0.2_review.md         every proposal: kept or the reason it was dropped
  lab/traces/<provider>__<model>__evaluator.jsonl   the evaluator's traces (reasoning, tool calls, cost)
Paid calls go to the ledger; the run stops at --max-usd or the $2 cap.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from agents.evaluator.agent import TOOLS, build_author, request  # noqa: E402
from agents.evaluator.curate import check  # noqa: E402
from agents.evaluator.prompts import ANALYTICS, FAMILIES  # noqa: E402
from agents.mcp_client import mcp_tools  # noqa: E402
from agents.middleware import transcript  # noqa: E402
from agents.models import make_model  # noqa: E402
from evals import ledger  # noqa: E402

OUT = LAB / "data" / "baygeobench_v0.2_candidates.json"
REVIEW = LAB / "data" / "baygeobench_v0.2_review.md"
SETS = {  # which families, where the kept items go, their bench name and id prefix
    "v0.2": (FAMILIES, OUT, REVIEW, "BayGeoBench", "0.2-candidates", "v02"),
    "analytics": (ANALYTICS, LAB / "data" / "baygeobench_analytics_candidates.json", LAB / "data" / "BAYGEOBENCH_ANALYTICS_REVIEW.md",
                  "BayGeoBench-analytics", "analytics-0.1-candidates", "an"),
}


async def main_async(a):
    model = make_model(a.model)
    model_id = a.model.split(":", 1)[1]
    safe = model_id.replace("/", "_")
    tr_path = LAB / "traces" / f"openrouter__{safe}__evaluator.jsonl"
    fams, out_path, review_path, bname, bver, prefix = SETS[a.set]
    bench = json.loads(out_path.read_text()) if out_path.exists() else {"name": bname, "version": bver, "frozen": None,
                                                                        "skills": list(fams), "items": []}
    kept = bench["items"]
    log = []
    spent = 0.0
    families = list(fams) if a.families == "all" else a.families.split(",")
    async with mcp_tools(TOOLS, a.server) as tools:
        for fam in families:
            if spent >= a.max_usd or ledger.remaining() <= 0:
                print(f"budget reached (run ${spent:.4f}, ledger ${ledger.spent():.4f}); stopping before {fam}")
                break
            tracer, agent = build_author(model, model_id, tools)
            t0, err, batch, messages = time.time(), None, None, []
            try:
                out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": request(fam, a.per_family, [k["text"] for k in kept], fams)}]}), a.timeout)
                batch = out.get("structured_response")
                messages = transcript(out["messages"])
            except Exception as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {e}"[:400]
            spent += tracer.cost
            ledger.record(f"evaluator:author:{fam}", model_id, tracer.cost, tracer.estimated)
            proposals = [t.model_dump() for t in (batch.tasks if batch else [])]
            results = []
            for p in proposals:
                p["family"] = fam
                item, why = check(p, kept)
                if item:
                    item["id"] = f"{prefix}-{fam}-{sum(1 for k in kept if k['skill'] == fam) + 1:02d}"
                    item["author"] = model_id
                    kept.append(item)
                results.append({"question": p["question"], "answer_type": p["answer_type"], "gold_sql": p["gold_sql"],
                                "verdict": why, "id": item["id"] if item else None})
            log.append({"family": fam, "proposed": len(proposals), "kept": sum(r["verdict"] == "kept" for r in results),
                        "cost_usd": round(tracer.cost, 6), "seconds": round(time.time() - t0, 1), "error": err, "results": results})
            with tr_path.open("a") as f:
                f.write(json.dumps({"type": "author", "family": fam, "model": a.model, "error": err, "cost_usd": tracer.cost,
                                    "tokens": tracer.tokens, "events": tracer.events, "messages": messages, "verdicts": results}, default=str) + "\n")
            print(f"{fam:22s} proposed {len(proposals):2d} kept {log[-1]['kept']:2d}  ${tracer.cost:.4f}  {log[-1]['seconds']}s {('ERR ' + err) if err else ''}")
    bench["n"] = len(kept)
    out_path.write_text(json.dumps(bench, indent=1))
    lines = [f"# {bname} {bver}: review", "",
             f"Written by the evaluator agent ({a.model}) and curated by `lab/agents/evaluator/curate.py`.",
             "Every gold is the output of the task's query. Status: **candidates**, not frozen; the owner reviews before freeze.", ""]
    for L in log:
        lines += [f"## {L['family']} · kept {L['kept']} of {L['proposed']} · ${L['cost_usd']:.4f}", ""]
        for r in L["results"]:
            g = next((k["gold"] for k in kept if k["id"] == r["id"]), None)
            lines.append(f"- {'**' + r['id'] + '**' if r['id'] else '✗'} {r['question']}  \n  → {('gold `' + str(g) + '`') if r['id'] else r['verdict']}  \n  `{r['gold_sql'][:300]}`")
        lines.append("")
    with review_path.open("a") as f:
        f.write("\n".join(lines) + "\n")
    print(f"kept {len(kept)} candidates total -> {out_path.relative_to(LAB.parent)} · run ${spent:.4f} · ledger ${ledger.spent():.4f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="openrouter:deepseek/deepseek-v4.1-flash-1017")
    ap.add_argument("--set", default="v0.2", choices=list(SETS), help="v0.2 (the evaluator's families) or analytics (way2bay-Bench's Analytics family)")
    ap.add_argument("--families", default="all")
    ap.add_argument("--per-family", type=int, default=8)
    ap.add_argument("--max-usd", type=float, default=0.30)
    ap.add_argument("--server", default="repo", choices=["repo", "served", "url"])
    ap.add_argument("--timeout", type=float, default=600)
    asyncio.run(main_async(ap.parse_args()))


if __name__ == "__main__":
    main()
