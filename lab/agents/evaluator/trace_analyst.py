"""evaluator, trace analyst (C08): an agent that reads the discovery traces and reports how the arms discover.

LangChain `create_agent` + local read-only tools over the Lab's own run files and traces (lab/results, lab/traces; they
are not public data, so they are not on the MCP server) + structured output (TraceFindings) + the tracing middleware.

It reads; it never grades. Every finding must cite task ids as evidence; `verify_findings` keeps only findings whose
evidence exists in the runs, and the deterministic analysis (lab/evals/analyze_discovery.py) holds the numbers.
"""
from __future__ import annotations

import json
from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain.agents.structured_output import ToolStrategy
from langchain.tools import tool
from pydantic import BaseModel, Field

from agents.middleware import TraceMiddleware

LAB = Path(__file__).resolve().parents[2]
ARMS = ["discover-memory", "discover-search", "discover-graph", "discover-program", "discover-loop"]
MAX_CALLS = 24

ANALYST = """You study how AI agents *discover* places for people, by reading the traces of a controlled experiment.

The experiment: each task is a person (home, weekly trips, tastes, limits, a curiosity) with a request. Five arms answer it
with the same model and the same answer format; they differ only in how much of the work goes to a symbolic engine:
memory (no tools), search (a search box), graph tools (one hop per call), program (the agent writes a graph program that an
engine runs and checks), program loop (hypothesize, write programs, compare, revise). A deterministic checker gives each
pick a status: invented, ambiguous, wrong_kind, off_request, known (they knew it), lookup (a search for the literal request
returns it), discovered (fits, and neither known nor lookup), duplicate.

Your job is to find *patterns in the process*, not to restate scores: how each arm goes about discovering, where it goes
wrong, what the programs look like, how the hypothesis loop changes what is found, when memory invents places, when search
stays near the stations the person named, how errors are repaired. Work like an analyst:
1. Start with `run_overview` to see the arms and models.
2. Pick tasks that contrast arms (`compare_task`), read a few traces closely (`read_trace`), and look at the programs
   (`list_programs`). Read enough to be sure: a pattern needs several tasks.
3. For each finding, give the task ids that show it, how often it happens (count what you saw), and why it matters for the
   question "when does structure help discovery?". Say plainly when something is a single case.
Return 4 to 8 findings and the open questions the traces raise."""


class Finding(BaseModel):
    pattern: str = Field(description="What happens in the process, in one or two sentences.")
    arms: list[str] = Field(description="Arms it applies to, e.g. ['discover-loop'].")
    models: list[str] = Field(description="Models it applies to (slugs), or ['all'].")
    evidence: list[str] = Field(description="Task ids where you saw it.")
    how_often: str = Field(description="What you counted, e.g. '7 of 9 traces read'.")
    why_it_matters: str


class TraceFindings(BaseModel):
    findings: list[Finding]
    open_questions: list[str]


def _runs():
    out = {}
    for p in sorted((LAB / "results").glob("openrouter__*__discover-*@discovery.jsonl")):
        _, mid, rest = p.stem.split("__")
        out[(mid, rest.split("@")[0])] = {r["id"]: r for r in map(json.loads, p.read_text().splitlines()) if r.get("stop") != "error"}
    return out


def _detail(row):
    return next((c.get("detail") for c in row.get("checks") or [] if c.get("check") == "picks"), []) or []


@tool
def run_overview() -> str:
    """Models and arms in the discovery runs, with tasks, passes and the status mix of picks."""
    lines = []
    for (mid, arm), rows in sorted(_runs().items()):
        st = {}
        for r in rows.values():
            for d in _detail(r):
                st[d.get("status")] = st.get(d.get("status"), 0) + 1
        lines.append(f"{mid} | {arm} | tasks {len(rows)} | pass {sum(1 for r in rows.values() if r.get('correct'))} | picks {st}")
    return "\n".join(lines) or "no runs"


@tool
def compare_task(task_id: str, model: str) -> str:
    """Every arm's picks for one task and one model (slug with _ for /, e.g. qwen_qwen4-35b-a3b): status, station, why."""
    out = []
    for (mid, arm), rows in sorted(_runs().items()):
        if mid != model or task_id not in rows:
            continue
        r = rows[task_id]
        picks = (r.get("answer") or {}).get("picks", []) if isinstance(r.get("answer"), dict) else []
        out.append(f"## {arm} · stop {r.get('stop')} · calls {len(r.get('calls') or [])} · ${r.get('cost_usd', 0):.5f}")
        for p, d in zip(picks, _detail(r)):
            out.append(f"- {d.get('status')}: {p.get('name')} (from {p.get('station')}; fame {d.get('fame', '?')}): {str(p.get('why', ''))[:160]}")
    return "\n".join(out) or "not found"


@tool
def read_trace(task_id: str, model: str, arm: str, max_chars: int = 6000) -> str:
    """One trace, condensed: each model turn (reasoning and text excerpts) and each tool call (arguments, output head)."""
    p = LAB / "traces" / f"openrouter__{model}__{arm}@discovery.jsonl"
    if not p.exists():
        return "no trace file"
    t = next((t for t in map(json.loads, p.read_text().splitlines()) if t.get("type") == "item" and t.get("id") == task_id), None)
    if not t:
        return "no trace for that task"
    out = [f"task {task_id} · {arm} · stop {t.get('stop')} · reasoning tokens {t.get('reasoning_tokens')}"]
    for e in t["events"]:
        if e.get("type") == "model":
            out.append(f"[model turn {e.get('turn')}] reasoning: {str(e.get('reasoning') or '')[:500]} | text: {str(e.get('text') or '')[:300]}")
        elif e.get("type") == "tool":
            out.append(f"[tool {e.get('name')}] args: {json.dumps(e.get('args'))[:400]} -> {str(e.get('output') or '')[:300]}")
    s = "\n".join(out)
    return s[:max_chars] + ("\n... (truncated)" if len(s) > max_chars else "")


@tool
def list_programs(model: str, arm: str, limit: int = 40) -> str:
    """The `discover` programs an arm wrote, per task, in order, with the operator sequence and whether each errored."""
    p = LAB / "traces" / f"openrouter__{model}__{arm}@discovery.jsonl"
    if not p.exists():
        return "no trace file"
    out = []
    for t in map(json.loads, p.read_text().splitlines()):
        if t.get("type") != "item":
            continue
        progs = []
        for e in t["events"]:
            if e.get("type") == "tool" and e.get("name") == "discover":
                ops = [s.get("op") for s in (e.get("args") or {}).get("steps", []) if isinstance(s, dict)]
                err = '"error"' in str(e.get("output"))[:40]
                progs.append(("✗ " if err else "") + ">".join(ops))
        out.append(f"{t['id']}: " + " | ".join(progs))
    return "\n".join(out[:limit]) or "no programs"


TOOLS = [run_overview, compare_task, read_trace, list_programs]


def build_trace_analyst(model, model_id: str):
    tracer = TraceMiddleware(model_id, MAX_CALLS)
    agent = create_agent(model, tools=TOOLS, system_prompt=ANALYST, name="way2bay-trace-analyst", response_format=ToolStrategy(TraceFindings),
                         middleware=[tracer, ModelCallLimitMiddleware(run_limit=MAX_CALLS, exit_behavior="end")])
    return tracer, agent


def verify_findings(f: TraceFindings) -> tuple[list[dict], list[dict]]:
    """Keep findings whose evidence task ids exist in the runs; report the rest."""
    ids = {tid for rows in _runs().values() for tid in rows}
    kept, dropped = [], []
    for x in f.findings:
        ok = [e for e in x.evidence if e in ids]
        (kept if ok else dropped).append({**x.model_dump(), "evidence": ok, "evidence_unverified": [e for e in x.evidence if e not in ids]})
    return kept, dropped
