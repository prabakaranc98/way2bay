"""Run signatures: which setup produced a run? A run file's trace holds one manifest per session; its signature is the hash
of the system prompt, the tools (names, descriptions, schemas) and the limits (timeout left out). Repeats are folded into
pass^k, and a cell is resumed, only when signatures match; otherwise the runs are different setups and are reported apart.

Found by the eval audit (2026-12-08): Nemotron discover-program run 1 (git a33a557) used an older `discover` tool than runs
r2 and r3 (git 296dafe), so their pass^3 compared two setups; four life files mixed prompts within one run.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def signature(manifest: dict) -> str:
    tools = json.dumps(manifest.get("tools"), sort_keys=True, default=str)
    limits = {k: v for k, v in (manifest.get("limits") or {}).items() if k not in ("timeout", "timeout_s")}
    blob = json.dumps({"prompt": manifest.get("system_prompt_sha256"), "tools": hashlib.sha256(tools.encode()).hexdigest(),
                       "limits": limits}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


def signatures(trace_path: Path) -> list[str]:
    """Every session signature in a trace file, in order."""
    if not trace_path.exists():
        return []
    out = []
    for l in trace_path.read_text().splitlines():
        if l.strip():
            t = json.loads(l)
            if t.get("type") != "item":
                out.append(signature(t))
    return out


def item_signatures(trace_path: Path) -> dict:
    """{item id: signature of the session that produced its latest non-error trace}."""
    cur, out = None, {}
    if not trace_path.exists():
        return out
    for l in trace_path.read_text().splitlines():
        if not l.strip():
            continue
        t = json.loads(l)
        if t.get("type") != "item":
            cur = signature(t)
        elif t.get("stop") != "error":
            out[t["id"]] = cur
    return out


def run_signature(trace_path: Path) -> str | None:
    """The signature of a whole run if every item came from one setup, else None (a mixed run)."""
    s = set(item_signatures(trace_path).values())
    return s.pop() if len(s) == 1 else None


def consistent_reps(trace_paths: dict) -> tuple[list, str]:
    """From {rep: trace path}, the largest set of repeats that share one setup signature (ties: the set holding the
    earliest run), and a note naming what was left out."""
    sig = {r: run_signature(p) for r, p in trace_paths.items()}
    groups = {}
    for r, s in sig.items():
        if s is not None:
            groups.setdefault(s, []).append(r)
    if not groups:
        return [], "every run mixes setups"
    best = max(groups.values(), key=lambda g: (len(g), -min(g)))
    left = sorted(set(sig) - set(best))
    note = ""
    if left:
        note = "runs " + ", ".join(f"r{r}" for r in left) + " used a different setup (prompt, tools or limits) and are left out"
    return sorted(best), note
