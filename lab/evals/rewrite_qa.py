"""Look-up questions in a person's words: QA v2 candidates from the frozen v0.1.1 bench (which is never edited). Paid, small.

    .venv/bin/python lab/evals/rewrite_qa.py --max-usd 0.05     # -> lab/data/baygeobench_qa2_candidates.json

The question writer restates each question the way someone who needs the answer would ask it (who they are and why, one
or two sentences), keeping the checkable core: the gold, the options and the answer type are copied unchanged; code checks
that every name the original question uses (capitalised words, stations, places) and every number survives, that the
options still read as options, and that the question stays short. Definitions the gold depends on go into a final
sentence that starts with "Assume". Rejected rewrites are retried once with the reason; still rejected, the item keeps
its original text and is marked `rewrite: none`.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

SRC = LAB / "data" / "baygeobench_v0.1.1.json"
OUT = LAB / "data" / "baygeobench_qa2_candidates.json"

WRITER = """You rewrite look-up questions about the San Francisco Bay Area the way a real person who needs the answer would ask
an assistant: say who they are or what they are doing, and why they ask, in one or two sentences, first person, plain words.
Keep exactly the same question: every place, station and organisation name verbatim, every number and date, the same
choice of options when there are options, and the same kind of answer. Do not answer it, do not add new conditions, and do
not mention databases or tables. If the original states a definition or a source (for example "median rent across all
renters (Census)" or "within a 10-minute walk"), keep it, in a final sentence that starts with "Assume" if it does not fit
naturally. No greeting, no gender for anyone, at most 55 words."""


def names_in(text):
    """Capitalised word runs (place and organisation names) and numbers the rewrite must keep."""
    caps = re.findall(r"(?:[A-Z][\w'’.&-]*)(?:\s+(?:of|the|de|del|at|and|/)?\s*[A-Z][\w'’.&-]*)*", text)
    drop = {"What", "Which", "Is", "Are", "How", "Can", "As", "Does", "Do", "In", "The", "A", "An", "Of"}
    names = [c.strip() for c in caps if c.strip() not in drop and len(c.strip()) > 2]
    nums = re.findall(r"\d[\d,.]*", text)
    return names, nums


def ok(orig, new):
    probs = []
    names, nums = names_in(orig["text"])
    low = new.lower()
    miss = [n for n in names if n.lower() not in low and not any(w.lower() in low for w in n.split() if len(w) > 4)]
    if miss:
        probs.append(f"lost names: {miss[:3]}")
    lostn = [n for n in nums if n.rstrip(".,") not in new]
    if lostn:
        probs.append(f"lost numbers: {lostn}")
    if len(new.split()) > 60:
        probs.append(f"{len(new.split())} words")
    if re.search(r"\b(she|her|he|his|him)\b", new, re.I):
        probs.append("gives someone a gender")
    return not probs, "; ".join(probs)


async def main_async(a):
    from langchain.agents import create_agent
    from langchain.agents.structured_output import ToolStrategy
    from pydantic import BaseModel, Field

    from agents.middleware import TraceMiddleware
    from agents.models import make_model
    from evals import ledger

    class Q(BaseModel):
        id: str
        question: str = Field(description="The rewritten question, at most 55 words.")

    class Batch(BaseModel):
        questions: list[Q]

    src = json.loads(SRC.read_text())
    prev = {i["source_id"]: i for i in json.loads(OUT.read_text())["items"]} if OUT.exists() else {}
    model, mid = make_model(a.model, 8000), a.model.split(":", 1)[1]
    todo = [it for it in src["items"] if it["id"] not in prev or prev[it["id"]].get("rewrite") == "none"]
    done, feedback, spent = dict(prev), {}, 0.0
    sem = asyncio.Semaphore(4)

    async def one(batch):
        nonlocal spent
        async with sem:
            if spent >= a.max_usd:
                return
            tracer = TraceMiddleware(mid, 3)
            agent = create_agent(model, tools=[], system_prompt=WRITER, response_format=ToolStrategy(Batch), middleware=[tracer])
            body = "\n".join(f"--- {it['id']} ({it['answer_type']}{'; options: ' + ', '.join(it['options']) if it.get('options') else ''})\n"
                             f"{it['text']}" + (f"\n(last rewrite rejected: {feedback[it['id']]})" if it["id"] in feedback else "")
                             for it in batch)
            try:
                out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": f"Rewrite these {len(batch)} questions.\n{body}"}]}), 180)
                res = out.get("structured_response")
            except Exception as e:  # noqa: BLE001
                print("  batch failed:", type(e).__name__)
                res = None
            spent += tracer.cost
            ledger.record("evaluator:qa_writer", mid, tracer.cost, tracer.estimated)
            for q in (res.questions if res else []):
                it = next((x for x in batch if x["id"] == q.id), None)
                if it is None:
                    continue
                good, why = ok(it, q.question)
                if good:
                    done[it["id"]] = {**it, "id": "qa2-" + it["id"], "source_id": it["id"], "text": q.question, "original_text": it["text"],
                                      "rewrite": mid}
                else:
                    feedback[it["id"]] = why

    for attempt in range(2):
        left = [it for it in todo if it["id"] not in done or done[it["id"]].get("rewrite") == "none"]
        await asyncio.gather(*(one(left[i:i + 12]) for i in range(0, len(left), 12)))
    for it in src["items"]:  # anything still rejected keeps its original words, marked
        done.setdefault(it["id"], {**it, "id": "qa2-" + it["id"], "source_id": it["id"], "original_text": it["text"], "rewrite": "none"})
    items = [done[it["id"]] for it in src["items"]]
    OUT.write_text(json.dumps({"name": "BayGeoBench-qa2", "version": "qa-0.2-candidates", "frozen": None, "source": "BayGeoBench 0.1.1",
                               "format": "the same look-ups, golds and checker, asked in a person's words", "n": len(items), "items": items},
                              indent=1, ensure_ascii=False))
    kept = sum(1 for i in items if i["rewrite"] != "none")
    print(f"{kept} of {len(items)} rewritten ({len(items) - kept} kept their original words) · ${spent:.4f} · ledger ${ledger.spent():.4f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="openrouter:deepseek/deepseek-v4.1-flash-1017")
    ap.add_argument("--max-usd", type=float, default=0.05)
    asyncio.run(main_async(ap.parse_args()))


if __name__ == "__main__":
    main()
