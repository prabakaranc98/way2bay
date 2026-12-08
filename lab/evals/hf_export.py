"""Package way2bay-Bench and the agent traces as Hugging Face datasets (local files and dataset cards; no upload). Free.

    .venv/bin/python lab/evals/hf_export.py            # -> dist/hf/way2bay-bench/ and dist/hf/way2bay-agent-traces/
    .venv/bin/python lab/evals/hf_export.py --include-owner   # also the tasks built on the owner's own persona (p0)

Uploading is the owner's decision (it publishes): `--upload <hf user>` (owner approved 2026-12-08 for prabakaranchandran).

- **way2bay-bench:** every family's tasks with what a model needs (request, profile, house rules, answer format) and what a
  grader needs (gold, the checker's spec, the reference). Split **dev/test** by persona (QA by item), seeded, 60/40, so
  no person's tasks fall on both sides; nothing has been tuned on either yet.
- **way2bay-agent-traces:** one row per (model, setup, item): the conversation in the OpenAI chat format with tool calls,
  the reasoning text where the model returned it, and the outcome (passed, how it ended, every check), cost, tokens and
  time. Usable for distillation (filter `passed`), process reward models (per-step context with the final label), and
  failure analysis. Splits follow the bench's.
Owner's persona left out by default; model outputs carry their providers' terms (listed in the card).
"""
from __future__ import annotations

import argparse
import ast
import gzip
import hashlib
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(LAB))

from agents.baygeo.agent import system_of  # noqa: E402

PLAN = LAB / "experiments" / "plan.json"
OUT = ROOT / "dist" / "hf"
OWNER = "p0"


BY_SKILL = {"qa-0.1.1", "life", "analytics"}  # template families: split by skill, so no test item is a template twin of a dev item


def excluded():
    """Items flagged as wrong and excluded (lab/data/*_flags.json, kind 'excluded')."""
    out = set()
    for f in ("baygeobench_flags.json", "baygeobench_life_flags.json"):
        p = LAB / "data" / f
        if p.exists():
            out |= {x["id"] for x in json.loads(p.read_text()).get("flags", []) if x.get("kind") == "excluded"}
    return out


def split_of(item, fam=None):
    key = item.get("persona") or (f"skill|{item.get('skill')}" if fam in BY_SKILL else item["id"])
    return "test" if int(hashlib.sha256(f"way2bay-split|{key}".encode()).hexdigest(), 16) % 10 < 4 else "dev"


def bench_rows(include_owner):
    P = json.loads(PLAN.read_text())["benches"]
    rows, bad = [], excluded()
    for fam, path in P.items():
        if fam == "qa" or not (ROOT / path).exists():
            continue
        b = json.loads((ROOT / path).read_text())
        for it in b["items"]:
            if (it.get("persona") == OWNER and not include_owner) or it["id"] in bad:
                continue
            rows.append({"id": it["id"], "family": fam, "bench_version": b.get("version"), "skill": it.get("skill"), "split": split_of(it, fam),
                         "persona": it.get("persona"), "text": it["text"], "request": it.get("request"), "profile": it.get("profile"),
                         "priorities": it.get("priorities"), "assumptions": it.get("assumptions"), "answer_type": it.get("answer_type"),
                         "gold": json.dumps(it.get("gold"), default=str), "reference": json.dumps(it.get("reference"), default=str),
                         "checker": json.dumps(it.get("verify"), default=str) if it.get("verify") else None,
                         "reference_program": json.dumps(it.get("reference_program")) if it.get("reference_program") else None})
    return rows


def chat(messages):
    """The stored transcript in the OpenAI chat format (tool calls as function calls with JSON arguments)."""
    out = []
    for m in messages:
        role = m.get("role")
        if role == "assistant":
            calls = m.get("tool_calls")
            if isinstance(calls, str):
                try:
                    calls = ast.literal_eval(calls)
                except (ValueError, SyntaxError):
                    calls = []
            x = {"role": "assistant", "content": m.get("content") or ""}
            if m.get("reasoning"):
                x["reasoning_content"] = m["reasoning"]
            if calls:
                x["tool_calls"] = [{"id": c.get("id"), "type": "function", "function": {"name": c.get("name"), "arguments": json.dumps(c.get("args"), default=str)}}
                                   for c in calls if isinstance(c, dict)]
            out.append(x)
        elif role == "tool":
            out.append({"role": "tool", "tool_call_id": m.get("tool_call_id"), "name": m.get("name"), "content": m.get("content") or ""})
        else:
            out.append({"role": role, "content": m.get("content") or ""})
    return out


def trace_rows(items_by_id, include_owner):
    rows = []
    for p in sorted((LAB / "traces").glob("openrouter__*.jsonl")):
        _, mid, label = p.stem.split("__")
        arm, _, fam = label.partition("@")
        model = mid.replace("_", "/", 1)
        system = None
        latest = {}
        for l in p.read_text().splitlines():
            if not l.strip():
                continue
            t = json.loads(l)
            if t.get("type") != "item":
                system = t.get("system_prompt") or system
                continue
            latest[t["id"]] = (t, (system or "") + (f"\n\n{t['context']}" if t.get("context") else ""))  # three-part tasks: the context the agent had
        from evals.selfcheck import grade
        for iid, (t, sysp) in latest.items():
            it = items_by_id.get(iid)
            if it is None or (it.get("persona") == OWNER and not include_owner) or t.get("stop") == "error":
                continue
            try:  # graded again against the exact item exported (QA: v0.1.1 golds), not the grade stored at run time
                passed = bool(grade(it, t.get("answer")))
            except Exception:  # noqa: BLE001
                passed = bool(t.get("correct"))
            name, pattern = system_of(arm)
            rows.append({"id": f"{model}|{arm}|{iid}", "item_id": iid, "family": fam or "qa", "split": it["_split"], "model": model,
                         "setup": arm, "setup_name": name, "pattern": pattern, "system_prompt": sysp,
                         "messages": json.dumps(chat(t.get("messages") or [])), "passed": passed, "passed_at_run": bool(t.get("correct")),
                         "ended": t.get("stop"),
                         "checks": json.dumps(t.get("checks"), default=str), "answer": json.dumps(t.get("answer"), default=str),
                         "cost_usd": t.get("cost_usd"), "input_tokens": (t.get("tokens") or [None, None])[0],
                         "output_tokens": (t.get("tokens") or [None, None])[1], "reasoning_tokens": t.get("reasoning_tokens"),
                         "seconds": t.get("seconds"), "tool_calls": sum(1 for e in t.get("events", []) if e.get("type") == "tool")})
    return rows


def write(rows, d: Path, name):
    d.mkdir(parents=True, exist_ok=True)
    for sp in ("dev", "test"):
        part = [r for r in rows if r["split"] == sp]
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq
            pq.write_table(pa.Table.from_pylist(part), d / f"{sp}.parquet")
        except ImportError:
            with gzip.open(d / f"{sp}.jsonl.gz", "wt") as f:
                for r in part:
                    f.write(json.dumps(r, default=str) + "\n")
    return {sp: sum(1 for r in rows if r["split"] == sp) for sp in ("dev", "test")}


CARD_BENCH = """---
license: odbl
pretty_name: way2bay-Bench
task_categories: [question-answering]
language: [en]
tags: [agents, tool-use, geospatial, evaluation, benchmark, multi-objective, discovery]
configs:
- config_name: default
  data_files: [{{split: dev, path: "dev.*"}}, {{split: test, path: "test.*"}}]
---

# way2bay-Bench

Tasks for tool-using agents in one real place, the San Francisco Bay Area, built from open data
(https://github.com/prabakaranc98/way2bay). Families: {families}. {n} tasks ({splits}).

**What a model gets:** `text` (the request with its answer format). In the newer three-part tasks, it also gets `profile`
(the person's saved profile), `priorities` (what they said matters) and `assumptions` (house rules such as how walking
minutes are computed).

**What a grader gets:** `gold`, `reference`, `checker` (the deterministic checker's spec; the checkers are in the
repository) and `reference_program` (a graph program that computes the answer, where one exists).

**Splits:** dev/test, seeded, by persona (by skill for QA, life tasks and analytics, so no test item is a template twin of a
dev item). **Every result so far is a development result on both splits:** test personas' tasks were read while the
harness and tools were developed (trace findings, the request check, the index audit). Use the test split for your own
held-out work; do not read our numbers on it as held-out.

**Status:** candidates, not frozen. The task audit (realism, voice, clarity, coverage of task dimensions) is in the
repository (`lab/results/TASK_AUDIT.md`).

**Licence:** place names and attributes derive from OpenStreetMap (ODbL 1.0, share-alike), Wikidata (CC0), Census
(public domain), DataSF (PDDL) and transit agencies' GTFS (agency terms). The task database is shared under ODbL.

**Privacy:** personas are synthetic, written by a persona-designer agent. One persona (p0) describes the repository
owner and is left out of this export.
"""

CARD_TRACES = """---
license: other
pretty_name: way2bay agent traces
language: [en]
tags: [agents, tool-use, trajectories, distillation, process-supervision, evaluation]
configs:
- config_name: default
  data_files: [{{split: dev, path: "dev.*"}}, {{split: test, path: "test.*"}}]
---

# way2bay agent traces

{n} agent runs on way2bay-Bench ({splits}): {models} with {setups} setups (memory, retrieval rungs, graph tools, graph
programs, program loops). Each row holds:
- **`messages`:** the conversation in the OpenAI chat format, with tool calls and, where the model returned it, `reasoning_content`;
- **`system_prompt`**;
- **the outcome:** `passed` (graded again at export against the exact task version shipped in way2bay-bench), `passed_at_run`,
  `ended` (answer, out of calls, out of tokens, unparsed) and `checks` (every deterministic check with its note);
- **cost, tokens and seconds.**

**Uses:**
- distillation (filter `passed`, prefer few `tool_calls`);
- process supervision (every step with the final, checked outcome);
- failure analysis.

Splits follow way2bay-Bench's; as there, all results so far are development results on both splits. Tasks flagged as wrong
are left out. **Known checker limits** (fixed in the next version): the discovery checker can accept a generic name shared
by many places at an allowed station, and the abstain check can accept a hedged answer; filter on `passed` with that in mind.

**Terms:** outputs were produced through OpenRouter by the models listed. Each provider's terms govern their outputs,
including any limits on training other models; check them before training. Place data: as in way2bay-Bench (ODbL for
OSM-derived content). The owner's own persona (p0) is left out.
"""


def upload(user: str, private: bool):
    """Create (or update) the two dataset repositories and upload the packages, then list what is there. Publishing is
    the owner's decision; run only when they ask."""
    from huggingface_hub import HfApi
    api = HfApi()
    for name in ("way2bay-bench", "way2bay-agent-traces"):
        rid = f"{user}/{name}"
        api.create_repo(rid, repo_type="dataset", private=private, exist_ok=True)
        api.upload_folder(folder_path=str(OUT / name), repo_id=rid, repo_type="dataset",
                          commit_message="way2bay export (lab/evals/hf_export.py)")
        files = api.list_repo_files(rid, repo_type="dataset")
        print(f"https://huggingface.co/datasets/{rid}: {', '.join(sorted(files))}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--include-owner", action="store_true")
    ap.add_argument("--upload", metavar="HF_USER", help="upload to <HF_USER>/way2bay-bench and <HF_USER>/way2bay-agent-traces")
    ap.add_argument("--private", action="store_true")
    a = ap.parse_args()
    B = bench_rows(a.include_owner)
    items, bad = {}, excluded()
    P = json.loads(PLAN.read_text())["benches"]
    for fam, path in P.items():  # exactly the exported items (QA as v0.1.1, not v0.1), each with its split
        if fam == "qa" or not (ROOT / path).exists():
            continue
        for it in json.loads((ROOT / path).read_text())["items"]:
            if it["id"] not in bad:
                items[it["id"]] = {**it, "_split": split_of(it, fam)}
    T = trace_rows(items, a.include_owner)
    sb = write(B, OUT / "way2bay-bench", "bench")
    st = write(T, OUT / "way2bay-agent-traces", "traces")
    fams = sorted({r["family"] for r in B})
    (OUT / "way2bay-bench" / "README.md").write_text(CARD_BENCH.format(families=", ".join(fams), n=len(B), splits=f"dev {sb['dev']}, test {sb['test']}"))
    (OUT / "way2bay-agent-traces" / "README.md").write_text(CARD_TRACES.format(
        n=len(T), splits=f"dev {st['dev']}, test {st['test']}", models=", ".join(sorted({r["model"] for r in T})),
        setups=len({r["setup"] for r in T})))
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"bench {len(B)} tasks {sb}; traces {len(T)} runs {st}; {size / 1e6:.1f} MB in {OUT.relative_to(ROOT)}")
    if a.upload:
        upload(a.upload, a.private)


if __name__ == "__main__":
    main()
