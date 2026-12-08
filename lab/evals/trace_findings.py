"""Run the trace analyst agent over the C08 discovery traces and write its verified findings.

    .venv/bin/python lab/evals/trace_findings.py --max-usd 0.05

The agent (lab/agents/evaluator/trace_analyst.py) reads the traces through local tools and returns findings with task
ids as evidence; findings whose evidence is not in the runs are dropped. Writes lab/results/TRACE_FINDINGS_DISCOVERY.md
and its own trace (lab/traces/<provider>__<model>__trace_analyst.jsonl). Paid calls go to the ledger.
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

from agents.evaluator.trace_analyst import build_trace_analyst, verify_findings  # noqa: E402
from agents.middleware import transcript  # noqa: E402
from agents.models import make_model  # noqa: E402
from evals import ledger  # noqa: E402

OUT = LAB / "results" / "TRACE_FINDINGS_DISCOVERY.md"


async def main_async(a):
    model, mid = make_model(a.model), a.model.split(":", 1)[1]
    tracer, agent = build_trace_analyst(model, mid)
    t0 = time.time()
    out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": "Analyse the discovery traces and report your findings."}]}), a.timeout)
    ledger.record("evaluator:trace_analyst", mid, tracer.cost, tracer.estimated)
    f = out.get("structured_response")
    kept, dropped = verify_findings(f) if f else ([], [])
    with (LAB / "traces" / f"openrouter__{mid.replace('/', '_')}__trace_analyst.jsonl").open("a") as fh:
        fh.write(json.dumps({"type": "trace_analyst", "model": a.model, "cost_usd": tracer.cost, "tokens": tracer.tokens, "events": tracer.events,
                             "messages": transcript(out["messages"]), "kept": kept, "dropped": dropped}, default=str) + "\n")
    calls = sum(1 for e in tracer.events if e["type"] == "tool")
    L = ["# C08 discovery: what the traces show (trace analyst agent)", "",
         f"Written by the trace analyst agent ({mid}, LangChain create_agent with local read-only tools over the traces) after {calls} tool calls; "
         f"${tracer.cost:.4f}, {time.time() - t0:.0f} s. Every finding cites task ids; {len(dropped)} finding(s) without evidence in the runs were dropped. "
         "The numbers are in ANALYSIS_DISCOVERY.md; these are the agent's reading of the process, to be checked against it.", ""]
    for i, x in enumerate(kept, 1):
        L += [f"## {i}. {x['pattern']}", "", f"- **Arms:** {', '.join(x['arms'])} · **models:** {', '.join(x['models'])}",
              f"- **How often:** {x['how_often']}", f"- **Evidence:** {', '.join(f'`{e}`' for e in x['evidence'])}",
              f"- **Why it matters:** {x['why_it_matters']}", ""]
    if f and f.open_questions:
        L += ["## Open questions", ""] + [f"- {q}" for q in f.open_questions] + [""]
    OUT.write_text("\n".join(L))
    print(f"{len(kept)} findings kept, {len(dropped)} dropped · ${tracer.cost:.4f} · {calls} tool calls · ledger ${ledger.spent():.4f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="openrouter:deepseek/deepseek-v4.1-flash-1017")
    ap.add_argument("--max-usd", type=float, default=0.05)
    ap.add_argument("--timeout", type=float, default=900)
    asyncio.run(main_async(ap.parse_args()))


if __name__ == "__main__":
    main()
