"""Run a model under a harness on BayGeoBench, with a hard spending cap. Paid providers cost money.

    .venv/bin/python lab/harness/run.py --provider mock --harness freehand --limit 3          # free plumbing check
    .venv/bin/python lab/harness/run.py --provider openrouter --model <slug> --harness freehand --limit 10 --max-usd 0.50
    .venv/bin/python lab/harness/run.py --provider anthropic --model claude-opus-5-5 --harness bespoke --max-usd 2

Results: lab/results/<provider>__<model>__<harness>.jsonl (one line per item, resumable).
The run stops before the next item once cumulative cost reaches --max-usd (default 1.00).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time

from lab_paths import LAB

sys.path.insert(0, str(LAB))
from harnesses import HARNESSES  # noqa: E402
from providers import make  # noqa: E402
from score import correct  # noqa: E402


def prompt(item):
    q = item["text"]
    if item.get("options") and item["answer_type"] == "choice":
        q += "\nOptions: " + "; ".join(item["options"])
    return q


def parse_answer(text):
    for m in reversed(list(re.finditer(r"\{[^{}]*\"answer\"[^{}]*\}", text or "", re.S))):
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            continue
    return None


def run_item(provider, H, item):
    msgs = [{"role": "user", "content": prompt(item)}]
    cost, tin, tout, calls, t0, fallback = 0.0, 0, 0, [], time.time(), False
    for turn in range(1, H.max_turns + 1):
        st = provider.step(H.system, msgs, H.tools)
        cost += st.cost_usd
        tin += st.usage.get("input", 0)
        tout += st.usage.get("output", 0)
        fallback = fallback or bool(st.usage.get("fallback"))
        if st.stop == "refusal":
            return {"answer": None, "refusal": True, "turns": turn, "calls": calls, "cost_usd": cost, "tokens": [tin, tout], "served_by": st.model, "fallback": fallback}
        if not st.tool_calls:
            ans = parse_answer(st.text)
            return {"answer": (ans or {}).get("answer"), "confidence": (ans or {}).get("confidence"), "format_error": ans is None,
                    "turns": turn, "calls": calls, "cost_usd": round(cost, 6), "tokens": [tin, tout], "served_by": st.model,
                    "fallback": fallback, "seconds": round(time.time() - t0, 1)}
        msgs.append({"role": "assistant", "content": st.text, "tool_calls": st.tool_calls})
        for i, c in enumerate(st.tool_calls):
            out, err = H.run_tool(c["name"], c["args"])
            calls.append({"tool": c["name"], "args": c["args"], "error": err})
            if H.meter and i == len(st.tool_calls) - 1:
                out += f"\n[meter] turn {turn}/{H.max_turns} · tokens in {tin:,} / out {tout:,} · cost ${cost:.4f} · {time.time() - t0:.1f}s"
            msgs.append({"role": "tool", "tool_call_id": c["id"], "content": out})
    return {"answer": None, "error": "turn limit", "turns": H.max_turns, "calls": calls, "cost_usd": cost, "tokens": [tin, tout], "fallback": fallback}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["anthropic", "openrouter", "mock"], required=True)
    ap.add_argument("--model", default="mock")
    ap.add_argument("--harness", choices=list(HARNESSES), required=True)
    ap.add_argument("--effort", default="medium", help="Anthropic only")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--skills", default=None, help="comma-separated skills to run")
    ap.add_argument("--max-usd", type=float, default=1.00)
    a = ap.parse_args()
    bench = json.loads((LAB / "data" / "baygeobench.json").read_text())
    items = [i for i in bench["items"] if not a.skills or i["skill"] in a.skills.split(",")][: a.limit]
    provider = make(a.provider, a.model, a.effort)
    H = HARNESSES[a.harness]()
    safe = a.model.replace("/", "_").replace(":", "_")
    out = LAB / "results" / f"{a.provider}__{safe}__{a.harness}.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = {json.loads(l)["id"] for l in out.read_text().splitlines() if l.strip()} if out.exists() else set()
    spent = sum(json.loads(l).get("cost_usd", 0) for l in out.read_text().splitlines() if l.strip()) if out.exists() else 0.0
    print(f"{len(items) - len(done & {i['id'] for i in items})} items to run; already spent ${spent:.4f} of ${a.max_usd:.2f}")
    with out.open("a") as f:
        for it in items:
            if it["id"] in done:
                continue
            if spent >= a.max_usd:
                print(f"budget reached (${spent:.4f} >= ${a.max_usd:.2f}); stopping. Raise --max-usd to continue.")
                break
            try:
                r = run_item(provider, H, it)
            except Exception as e:  # noqa: BLE001  (provider errors are recorded, not retried here; SDKs retry themselves)
                r = {"answer": None, "error": f"{type(e).__name__}: {e}"[:300], "cost_usd": 0.0}
            spent += r.get("cost_usd", 0) or 0
            s, l = correct(it, r.get("answer"))
            row = {"id": it["id"], "skill": it["skill"], "gold": it["gold"], **r, "correct": s, "correct_lenient": l,
                   "provider": a.provider, "model": a.model, "harness": a.harness, "bench": bench["version"]}
            f.write(json.dumps(row, default=str) + "\n"); f.flush()
            print(f"{it['id']:22s} {'✓' if s else '✗'} {str(r.get('answer'))[:36]:36s} gold={str(it['gold'])[:24]:24s} tools={len(r.get('calls', []))} ${r.get('cost_usd', 0):.4f}")
    print(f"total spent on this file: ${spent:.4f}")


if __name__ == "__main__":
    main()
