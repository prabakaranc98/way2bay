"""Write C08 discovery personas with the evaluator's persona designer, then compile them into tasks deterministically.

    .venv/bin/python lab/evals/author_discovery.py --personas 8 --max-usd 0.10      # agent writes personas, compiler builds tasks
    .venv/bin/python lab/evals/author_discovery.py --personas 0                      # recompile the saved personas only (free)

The persona designer (lab/agents/evaluator/personas.py: LangChain create_agent + the MCP server's discover and
search_places tools + structured output) proposes people with a curiosity and three requests; the compiler
(lab/agents/evaluator/compile_discovery.py) resolves them against the data, computes what the checker needs, and keeps
only what it can verify. Writes:
  lab/data/discovery_personas.json                 every persona (owner draft + agent-written), with source
  lab/data/baygeobench_discovery_candidates.json   kept tasks, in the benchmark format (owner review pending)
  lab/data/BAYGEOBENCH_DISCOVERY.md                personas, tasks, drops with reasons, one task as the agent sees it
  lab/traces/<provider>__<model>__persona_author.jsonl   the designer's traces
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

from agents.evaluator.compile_discovery import PROTOCOL, compile_persona  # noqa: E402
from agents.evaluator.personas import TOOLS, build_persona_author, request, request_brief  # noqa: E402
from agents.mcp_client import mcp_tools  # noqa: E402
from agents.middleware import transcript  # noqa: E402
from evals import ledger  # noqa: E402

PERSONAS = LAB / "data" / "discovery_personas.json"
OUT = LAB / "data" / "baygeobench_discovery_candidates.json"
REVIEW = LAB / "data" / "BAYGEOBENCH_DISCOVERY.md"
SEED = 20261207


async def write_personas(a, store):
    from agents.models import make_model
    model, model_id = make_model(a.model), a.model.split(":", 1)[1]
    tr_path = LAB / "traces" / f"openrouter__{model_id.replace('/', '_')}__persona_author.jsonl"
    async with mcp_tools(TOOLS, a.server) as tools:
        jobs = [(b["id"], b["source"], request_brief(b["brief"], store["personas"])) for b in store.get("briefs", [])
                if not any(p["id"] == b["id"] for p in store["personas"])]
        for pid, source, ask in jobs:  # personas from briefs first (one each)
            tracer, agent = build_persona_author(model, model_id, tools)
            out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": ask}]}), a.timeout)
            a.spent += tracer.cost
            ledger.record("evaluator:persona_author", model_id, tracer.cost, tracer.estimated)
            batch = out.get("structured_response")
            for p in (batch.personas[:1] if batch else []):
                store["personas"].insert(0, {**p.model_dump(), "id": pid, "source": f"agent:{model_id} from {source}"})
            with tr_path.open("a") as f:
                f.write(json.dumps({"type": "persona_author", "brief": pid, "model": a.model, "cost_usd": tracer.cost, "tokens": tracer.tokens,
                                    "events": tracer.events, "messages": transcript(out["messages"])}, default=str) + "\n")
            print(f"brief {pid}: {'ok' if batch and batch.personas else 'no persona'}  ${tracer.cost:.4f}")
        left = a.personas
        while left > 0:
            if ledger.remaining() <= 0 or a.spent >= a.max_usd:
                print("budget reached; stopping"); break
            n = min(4, left)
            tracer, agent = build_persona_author(model, model_id, tools)
            t0, err, batch, msgs = time.time(), None, None, []
            try:
                out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": request(n, store["personas"])}]}), a.timeout)
                batch, msgs = out.get("structured_response"), transcript(out["messages"])
            except Exception as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {e}"[:400]
            a.spent += tracer.cost
            ledger.record("evaluator:persona_author", model_id, tracer.cost, tracer.estimated)
            new = [p.model_dump() for p in (batch.personas if batch else [])]
            for p in new:
                p["id"] = f"p{1 + max([int(x['id'][1:]) for x in store['personas']] or [0])}"
                p["source"] = f"agent:{model_id}"
                store["personas"].append(p)
            with tr_path.open("a") as f:
                f.write(json.dumps({"type": "persona_author", "model": a.model, "error": err, "cost_usd": tracer.cost, "tokens": tracer.tokens,
                                    "events": tracer.events, "messages": msgs, "personas": new}, default=str) + "\n")
            print(f"batch of {n}: got {len(new)} personas  ${tracer.cost:.4f}  {time.time() - t0:.0f}s {('ERR ' + err) if err else ''}")
            left -= n if new else left


def compile_all(store):
    items, dropped, kept = [], [], []
    for p in store["personas"]:
        its, dr = compile_persona(p, kept)
        items += its
        dropped += dr
        if its:
            kept.append({**p, "home_station": p["home_station"], "likes": p["likes"]})
    return items, dropped


def render(store, items, dropped):
    by = {p["id"]: p for p in store["personas"]}
    L = ["# BayGeoBench discovery tasks (C08): candidates", "",
         "Personas by the persona designer agent (and the owner's draft, p0); tasks compiled by "
         "`lab/agents/evaluator/compile_discovery.py`; graded by `lab/evals/verify_discover.py`. Owner review pending.", "",
         "## Personas", ""]
    for p in store["personas"]:
        L += [f"**{p['id']}** ({p.get('source')}) · home {p.get('home_station')} · "
              f"{'; '.join(w['day'] + ' ' + w['place'] + ' (' + w['station'] + ')' for w in p.get('weekly', []))} · likes {', '.join(p.get('likes', []))} · "
              f"walk {p.get('walk_max')} · ride {p.get('ride_max')}", "",
              f"> {p.get('about')}  ", f"> *Curiosity:* {p.get('curiosity')}", ""]
    L += [f"## Tasks ({len(items)} kept, {len(dropped)} dropped)", "",
          "| id | intent | stations allowed | known | lookup set | discoverable pool | reference picks |", "|---|---|---|---|---|---|---|"]
    for it in items:
        v = it["verify"]
        L.append(f"| {it['id']} | {it['skill']} | {len(v['stations'])} | {len(v['known'])} | {len(v['lookup'])} | {v['pool']} | "
                 f"{'; '.join(p['name'] + ' (' + p['station'] + ')' for p in it['reference']['picks'])} |")
    L += ["", "## Dropped", ""] + [f"- {d['persona']} {d['intent']}: {d['why']}" for d in dropped]
    if items:
        L += ["", "## One task as the agent sees it", "", "```", items[0]["text"], "```", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="openrouter:deepseek/deepseek-v4.1-flash-1017")
    ap.add_argument("--personas", type=int, default=8, help="how many new personas the agent writes (0: recompile only)")
    ap.add_argument("--max-usd", type=float, default=0.10)
    ap.add_argument("--server", default="repo")
    ap.add_argument("--timeout", type=float, default=600)
    a = ap.parse_args()
    a.spent = 0.0
    store = json.loads(PERSONAS.read_text())
    if a.personas > 0 or any(not any(p["id"] == b["id"] for p in store["personas"]) for b in store.get("briefs", [])):
        asyncio.run(write_personas(a, store))
        PERSONAS.write_text(json.dumps(store, indent=1))
    items, dropped = compile_all(store)
    bench = {"name": "BayGeoBench-discovery", "version": "discovery-0.1-candidates", "frozen": None, "seed": SEED,
             "curation": "personas by the persona designer agent (+ owner draft p0); tasks compiled from the data and kept only if "
                         "every station and kind resolves, 3+ stations are allowed, 5+ places are discoverable, nothing leaks, and a "
                         "reference program passes the checker; owner review pending",
             "protocol": PROTOCOL,
             "skills": {k: sum(1 for i in items if i["skill"] == k) for k in ("way_home", "outing", "meet")}, "n": len(items), "items": items}
    OUT.write_text(json.dumps(bench, indent=1))
    REVIEW.write_text(render(store, items, dropped))
    print(f"{len(store['personas'])} personas -> {len(items)} tasks kept, {len(dropped)} dropped · run ${a.spent:.4f} · ledger ${ledger.spent():.4f}")
    for d in dropped:
        print("  dropped", d["persona"], d["intent"], d["why"])


if __name__ == "__main__":
    main()
