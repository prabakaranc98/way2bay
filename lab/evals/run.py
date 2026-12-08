"""The eval harness: run the baygeo agent on a benchmark, one arm and model at a time, with traces and a budget.

    # free plumbing checks (C01-b, C01-c)
    .venv/bin/python lab/evals/run.py --model oracle --arms bespoke,guided
    .venv/bin/python lab/evals/run.py --model mock --arms closed,bespoke,sql,guided
    # paid (OpenRouter; key from the environment or .env), smoke first
    .venv/bin/python lab/evals/run.py --model openrouter:qwen/qwen4-35b-a3b --arms closed,bespoke,sql,guided --per-skill 1 --max-usd 0.10

Writes, per (model, arm):
  lab/results/<provider>__<model>__<arm>.jsonl   one scored row per item (read by summarize.py and analyze.py)
  lab/traces/<provider>__<model>__<arm>.jsonl    a manifest per session, then one full trace per item
Every paid item is also written to lab/results/ledger.jsonl; a run stops before an item once the ledger reaches
the budget (default $2.00 for everything) or the run's --max-usd. Runs resume: finished items are skipped.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.metadata as md
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from agents.baygeo.agent import ARMS, build_agent  # noqa: E402
from agents.mcp_client import mcp_tools  # noqa: E402
from agents.middleware import transcript  # noqa: E402
from agents.models import MAX_TOKENS, make_model, openrouter_key_usage  # noqa: E402
from evals import ledger  # noqa: E402
from evals.scripted import ScriptedChat  # noqa: E402
from score import correct  # noqa: E402
from evals import verify  # noqa: E402

ROOT = LAB.parent
FREE = ("oracle", "mock")


def prompt(item):
    q = item["text"]
    if item.get("options") and item["answer_type"] == "choice":
        q += "\nOptions: " + "; ".join(item["options"])
    return q


def context(item):
    """Three-part tasks: what the assistant already knows (saved profile, stated priorities, house rules); None otherwise."""
    if not item.get("profile"):
        return None
    return ("## What you already know about this person (their saved profile)\n" + item["profile"] +
            (f"\n\n## What they told you earlier\n{item['priorities']}" if item.get("priorities") else "") +
            (f"\n\n## House rules (how distances, times and choices are measured)\n{item['assumptions']}" if item.get("assumptions") else ""))


def parse_answer(text):
    """The last balanced {...} in the text that parses as JSON and has an "answer" key (answers may be nested objects)."""
    text = text or ""
    starts, spans = [], []
    for i, ch in enumerate(text):
        if ch == "{":
            starts.append(i)
        elif ch == "}" and starts:
            spans.append((starts.pop(), i + 1))
    for a, b in sorted(spans, key=lambda s: (-s[1], s[0])):
        try:
            obj = json.loads(text[a:b])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "answer" in obj:
            return obj
    for a, b in sorted(spans, key=lambda s: (-s[1], s[0])):  # C08: a malformed outer object around a well-formed {"picks": [...]}
        try:
            obj = json.loads(text[a:b])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("picks"), list):
            return {"answer": obj, "confidence": None, "recovered": True}
    return None


def select(items, a):
    if a.ids:
        keep = set(a.ids.split(","))
        items = [i for i in items if i["id"] in keep]
    if a.skills:
        items = [i for i in items if i["skill"] in a.skills.split(",")]
    if a.per_skill:
        seen = {}
        items = [i for i in items if seen.setdefault(i["skill"], []).append(i) or len(seen[i["skill"]]) <= a.per_skill]
    return items[: a.limit] if a.limit else items


def manifest(a, arm, tools, bench):
    from agents.baygeo import prompts as _P
    _cfg = ARMS[arm]
    sp = _cfg["prompt"] + (_P.WORKING_RULES.format(turns=a.turns or _cfg["turns"]) if a.harness >= 2 else "")
    def ver(p):
        try:
            return md.version(p)
        except md.PackageNotFoundError:
            return None
    git = lambda *c: subprocess.run(["git", *c], cwd=ROOT, capture_output=True, text=True).stdout.strip()  # noqa: E731
    served = ROOT / "site" / "mcp" / "way2bay_mcp.py"
    cfg = ARMS[arm]
    return {"type": "manifest", "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "git": git("rev-parse", "--short", "HEAD"),
            "git_dirty": bool(git("status", "--porcelain")), "model": a.model, "arm": arm, "server": a.server,
            "bench": {"name": bench["name"], "version": bench["version"], "frozen": bench.get("frozen")},
            "data_build_date": json.loads((ROOT / "site" / "data" / "meta.json").read_text()).get("build_date"),
            "served_mcp_sha256": hashlib.sha256(served.read_bytes()).hexdigest() if served.exists() else None,
            "limits": {"model_calls": a.turns or cfg["turns"], "max_tokens_per_call": a.max_tokens, "meter": cfg["meter"], "timeout_s": a.timeout,
                       **({"harness": a.harness} if a.harness > 1 else {})},
            "system_prompt": sp, "system_prompt_sha256": hashlib.sha256(sp.encode()).hexdigest(),
            "tools": [{"name": t.name, "description": t.description, "schema": getattr(t, "args_schema", None)
                       if isinstance(getattr(t, "args_schema", None), dict) else None} for t in tools],
            "packages": {p: ver(p) for p in ("langchain", "langchain-core", "langgraph", "langchain-openrouter", "mcp",
                                             "fastmcp", "agentevals", "duckdb", "shapely")},
            "python": sys.version.split()[0]}


async def run_item(a, arm, model, model_id, tools, item):
    m = ScriptedChat(policy=a.model, item=item) if a.model in FREE else model
    tracer, agent = build_agent(arm, m, model_id, tools, a.turns, context(item), a.harness)
    turns = a.turns or ARMS[arm]["turns"]
    t0, err = time.time(), None
    messages = []
    task = asyncio.ensure_future(agent.ainvoke({"messages": [{"role": "user", "content": prompt(item)}]},
                                               config={"recursion_limit": 4 * turns + 6}))
    try:
        # wait without awaiting the cancellation: a model call hung inside the HTTP client's worker thread never finishes
        # cancelling, and awaiting it pinned a concurrency slot forever (2026-12-08); a timed-out item is an error, rerun later
        done, _ = await asyncio.wait({task}, timeout=a.timeout)
        if not done:
            task.cancel()
            raise TimeoutError(f"no answer within {a.timeout:.0f}s (abandoned)")
        out = task.result()
        messages = transcript(out["messages"])
    except Exception as e:  # noqa: BLE001  recorded, not retried (the model client retries itself)
        err = f"{type(e).__name__}: {e}"[:400]
    models = [e for e in tracer.events if e["type"] == "model"]
    if not err and models and models[-1].get("finish_reason") == "error" and not (models[-1].get("text") or "").strip():
        err = "provider error: the last model call ended with finish_reason=error and no text"  # the harness's, not the model's
    tools_ev = [e for e in tracer.events if e["type"] == "tool"]
    last = models[-1] if models else {}
    parsed = parse_answer(last.get("text")) if not err else None
    hit_limit = bool(models) and len(models) >= turns and bool(last.get("tool_calls"))
    ran_out = parsed is None and last.get("finish_reason") == "length"  # reasoning used the whole output budget
    stop = "error" if err else "turn_limit" if hit_limit else "length" if ran_out else "format" if parsed is None else "answer"
    answer = (parsed or {}).get("answer")
    checks = None
    if item.get("verify"):  # life tasks: every checker must pass
        s, checks = verify.check(item, answer)
        l = s
    else:
        s, l = correct(item, answer)
    row = {"id": item["id"], "skill": item["skill"], "gold": item["gold"], "answer": answer,
           "confidence": (parsed or {}).get("confidence"), "stop": stop, "format_error": stop == "format",
           "error": err, "turns": len(models), "calls": [{"tool": e["name"], "args": e["args"], "error": e["error"]} for e in tools_ev],
           "cost_usd": round(tracer.cost, 8), "cost_estimated": tracer.estimated, "tokens": tracer.tokens,
           "served_by": last.get("served_by"), "seconds": round(time.time() - t0, 1), "correct": s, "correct_lenient": l,
           "harness_version": a.harness, "forced_final": bool(getattr(getattr(tracer, "final", None), "forced", False)),
           **({"checks": checks, "tier": item.get("tier")} if checks is not None else {})}
    trace = {"type": "item", "id": item["id"], "skill": item["skill"], "arm": arm, "model": a.model, "question": prompt(item),
             "context": context(item),
             "gold": item["gold"], "answer": answer, "confidence": row["confidence"], "stop": stop, "error": err,
             "correct": s, "correct_lenient": l, "checks": checks, "cost_usd": row["cost_usd"], "tokens": tracer.tokens,
             "reasoning_tokens": sum(e.get("reasoning_tokens") or 0 for e in models), "seconds": row["seconds"],
             "events": tracer.events, "messages": messages}
    return row, trace


def label_of(arm, bench, rep=1, max_tokens=MAX_TOKENS, turns=None, tag=None):
    """The file label of a run: the arm, its variant marks, and the bench (also used by lab/evals/experiment.py)."""
    var = f"~r{rep}" if rep > 1 else ""  # repeated runs (pass^k) get their own files: arm~r2, arm~r3, ...
    if max_tokens != MAX_TOKENS:  # non-default limits get their own files too: arm~t32k, arm~c28
        var += f"~t{max_tokens // 1000}k"
    if turns:
        var += f"~c{turns}"
    if tag:  # a named variant (e.g. ~idx2 for the enriched retrieval index), kept in its own files
        var += f"~{tag}"
    return f"{arm}{var}" if bench["version"] == "0.1" else f"{arm}{var}@{bench['name'].split('-')[-1].lower() if '-' in bench['name'] else bench['version']}"


def file_of(model, label, kind="results"):
    model_id = model.split(":", 1)[1] if ":" in model else model
    provider, safe = (model.split(":", 1)[0], model_id.replace("/", "_").replace(":", "_")) if ":" in model else (model, model)
    return LAB / kind / f"{provider}__{safe}__{label}.jsonl"


async def run_arm(a, arm, model, bench, items):
    model_id = a.model.split(":", 1)[1] if ":" in a.model else a.model
    provider = a.model.split(":", 1)[0] if ":" in a.model else a.model
    label = label_of(arm, bench, a.rep, a.max_tokens, a.turns, a.tag)
    res_path, tr_path = file_of(a.model, label), file_of(a.model, label, "traces")
    res_path.parent.mkdir(exist_ok=True)
    tr_path.parent.mkdir(exist_ok=True)
    rows = [json.loads(l) for l in res_path.read_text().splitlines() if l.strip()] if res_path.exists() else []
    if any(r.get("stop") == "error" for r in rows):  # errored items run again; their traces stay as the record
        rows = [r for r in rows if r.get("stop") != "error"]
        res_path.write_text("".join(json.dumps(r, default=str) + "\n" for r in rows))
    done = {r["id"] for r in rows}
    todo = [i for i in items if i["id"] not in done]
    run_spent = 0.0
    print(f"\n== {a.model} · {arm} · {len(todo)} items to run ({len(done)} done) · ledger ${ledger.spent():.4f} of ${ledger.cap():.2f}")
    if not todo:
        return
    async with mcp_tools(ARMS[arm]["tools"], a.server) as tools:
        man = manifest(a, arm, tools, bench)
        from evals.manifests import item_signatures, signature
        before = set(item_signatures(tr_path).values()) - {None}
        if before and signature(man) not in before and not a.allow_mixed:
            print(f"  refused: {label} already holds items from another setup (prompt, tools or limits changed); "
                  f"a run must not mix setups. Run it as a variant (--tag) or pass --allow-mixed.")
            return
        with tr_path.open("a") as tf:
            tf.write(json.dumps(man, default=str) + "\n")
        sem = asyncio.Semaphore(a.concurrency)
        lock = asyncio.Lock()
        stop = {"why": None}

        async def one(item):
            nonlocal run_spent
            async with sem:
                if a.model not in FREE:
                    if ledger.remaining() <= 0:
                        stop["why"] = stop["why"] or f"budget: ledger ${ledger.spent():.4f} reached the cap ${ledger.cap():.2f}"
                        return
                    if run_spent >= a.max_usd:
                        stop["why"] = stop["why"] or f"--max-usd {a.max_usd:.2f} reached (${run_spent:.4f})"
                        return
                row, trace = await run_item(a, arm, model, model_id, tools, item)
                row.update({"provider": provider, "model": a.model, "harness": label, "bench": bench["version"]})
                async with lock:
                    run_spent += row["cost_usd"]
                    if a.model not in FREE:
                        ledger.record(f"eval:{arm}", model_id, row["cost_usd"], row["cost_estimated"], item=item["id"])
                    with res_path.open("a") as rf:
                        rf.write(json.dumps(row, default=str) + "\n")
                    with tr_path.open("a") as tf:
                        tf.write(json.dumps(trace, default=str) + "\n")
                    print(f"  {item['id']:22s} {'✓' if row['correct'] else '✗'} {str(row['answer'])[:30]:30s} gold={str(item['gold'])[:22]:22s}"
                          f" {row['stop']:10s} calls={len(row['calls'])} turns={row['turns']} ${row['cost_usd']:.5f} {row['seconds']}s")
        await asyncio.gather(*(one(i) for i in todo))
    if stop["why"]:
        print(f"  stopped: {stop['why']}")
    print(f"  run spend ${run_spent:.5f} · ledger ${ledger.spent():.4f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="openrouter:<vendor/model>, oracle or mock")
    ap.add_argument("--arms", default="closed,bespoke,sql,guided")
    ap.add_argument("--bench", default=str(LAB / "data" / "baygeobench.json"))
    ap.add_argument("--server", default="repo", help="repo | served | url (stdio), or http / http://host:port/mcp (the local way2bay server)")
    ap.add_argument("--ids"), ap.add_argument("--skills")
    ap.add_argument("--per-skill", type=int), ap.add_argument("--limit", type=int)
    ap.add_argument("--max-usd", type=float, default=0.25, help="per arm and model; the ledger's $2 cap applies on top")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--rep", type=int, default=1, help="repetition number for reliability (pass^k); run 1 is the default files")
    ap.add_argument("--timeout", type=float, default=240)
    ap.add_argument("--max-tokens", type=int, default=MAX_TOKENS, help="output budget per model call (reasoning + answer); non-default runs get a ~tNk file")
    ap.add_argument("--harness", type=int, default=1, help="1: as before; 2: working rules + a final answer step at the call limit (use with --tag h2)")
    ap.add_argument("--allow-mixed", action="store_true", help="resume a run even if the setup changed (the run then mixes setups)")
    ap.add_argument("--tag", default=None, help="a variant name appended to the result files (e.g. idx2), for runs under a changed environment")
    ap.add_argument("--turns", type=int, default=None, help="model-call limit per item (default: the arm's); non-default runs get a ~cN file")
    a = ap.parse_args()
    bench = json.loads(Path(a.bench).read_text())
    items = select(bench["items"], a)
    model = make_model(a.model, a.max_tokens) if a.model not in FREE else make_model(a.model)
    if a.model not in FREE:
        print("OpenRouter key usage before:", openrouter_key_usage())
    async def all_arms():  # one event loop for every arm: the model's HTTP client is bound to it
        for arm in a.arms.split(","):
            await run_arm(a, arm, model, bench, items)
    asyncio.run(all_arms())
    if a.model not in FREE:
        print("OpenRouter key usage after:", openrouter_key_usage())
    sys.stdout.flush()
    os._exit(0)  # do not wait at exit for worker threads stuck in abandoned model calls


if __name__ == "__main__":
    main()
