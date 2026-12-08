"""evaluator, Jev rubric judge: the same rubrics as the task auditor and the process judge, asked of TypeSafe's Jev, a
typed decision model. Each rubric scale is a `score` question with five ordered levels (the anchors of
lab/evals/dimensions.py and process_judge.SCALES), so the answer is a probability for every level, an expected score and
a confidence, in one pass with no generated text; the task's operation is a `choice` question over the dimension's values.

Why (owner, 2026-12-08: "use Jev typed decision model ... do the judging with score on various rubrics"; the owner's
decision-models lab found Jev calibrated, ECE 0.03 in distribution, 0.107 out of it): a calibrated distribution per
rubric shows where a judge is unsure, which a single integer from an LLM hides.
Price: $0.042 per million input tokens, output free (typesafe.ai/pricing, read 2026-12-08). Every response is cached
(~/.cache/way2bay/jev.jsonl). Jev is a reference, never a teacher: its outputs stay out of any training data and out of the
published datasets (the owner's lab records that TypeSafe's terms forbid using them to develop a competing model).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from evals.dimensions import DIMENSIONS, SCALES

MODEL = "jev-latest"
PRICE_PER_TOKEN = 0.042e-6
CACHE = Path.home() / ".cache" / "way2bay" / "jev.jsonl"
ROOT = Path(__file__).resolve().parents[3]


def _key() -> str:
    """TYPESAFE_API_KEY from the environment, this repository's .env, or the owner's decision-models lab .env (the path in
    WAY2BAY_TYPESAFE_ENV overrides). Never printed or written anywhere."""
    if os.environ.get("TYPESAFE_API_KEY", "").strip():
        return os.environ["TYPESAFE_API_KEY"].strip()
    for env in (ROOT / ".env", Path(os.environ.get("WAY2BAY_TYPESAFE_ENV", Path.home() / "Desktop/Experiments/decision-models/.env"))):
        if env.exists():
            for line in env.read_text().splitlines():
                name, _, value = line.partition("=")
                if name.strip() == "TYPESAFE_API_KEY":
                    return value.strip().strip('"').strip("'")
    raise RuntimeError("TYPESAFE_API_KEY not found")


def five_levels(anchors: dict[int, str]) -> list[str]:
    """Five ordered level descriptions from anchors at 1, 3 and 5 (levels 2 and 4 lie between their neighbours)."""
    return [f"1: {anchors[1]}", f"2: between '{anchors[1]}' and '{anchors[3]}'", f"3: {anchors[3]}",
            f"4: between '{anchors[3]}' and '{anchors[5]}'", f"5: {anchors[5]}"]


def _parse_anchors(text: str) -> tuple[str, dict[int, str]]:
    q, _, rest = text.partition("?")
    return q.strip() + "?", {int(n): a.strip().rstrip(".") for n, a in re.findall(r"(\d) = ([^;]+)", rest)}


def task_questions() -> dict:
    qs = {k: {"type": "score", "instructions": q, "criteria": five_levels(anchors)} for k, (q, anchors) in SCALES.items()}
    for d, spec in DIMENSIONS.items():  # every task dimension as a typed choice
        qs[d] = {"type": "choice", "instructions": f"Which fits this task best: {spec['about']}?", "criteria": dict(spec["values"])}
    return qs


def process_questions() -> dict:
    from agents.evaluator.process_judge import SCALES as P
    out = {}
    for k, text in P.items():
        q, anchors = _parse_anchors(text)
        out[k] = {"type": "score", "instructions": q + " Judge the agent's process shown in the trajectory, not whether its answer was right.",
                  "criteria": five_levels(anchors)}
    return out


class Jev:
    def __init__(self):
        from typesafe_sdk import TypeSafeClient
        self.client = TypeSafeClient(api_key=_key(), timeout=60.0)
        self.cache = {r["key"]: r["response"] for r in map(json.loads, CACHE.read_text().splitlines())} if CACHE.exists() else {}
        self.calls, self.tokens = 0, 0

    def ask(self, state: str, questions: dict) -> tuple[dict, float]:
        """(answers, dollars): scores mapped to the 1-5 scale (level index + 1), with confidence and level probabilities."""
        blob = json.dumps({"model": MODEL, "state": state, "questions": questions}, sort_keys=True)
        key = hashlib.sha256(blob.encode()).hexdigest()
        cost = 0.0
        if key not in self.cache:
            r = self.client.system_one(state=state, questions=questions, model=MODEL)
            self.cache[key] = json.loads(r.model_dump_json())
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            with CACHE.open("a") as f:
                f.write(json.dumps({"key": key, "response": self.cache[key]}) + "\n")
            self.calls += 1
            t = (self.cache[key].get("usage") or {}).get("input_tokens") or 0
            self.tokens += t
            cost = t * PRICE_PER_TOKEN
        resp = self.cache[key]
        out = {"_model": resp.get("model")}
        for name, a in (resp.get("answers") or {}).items():
            a = a.get("root", a) if isinstance(a, dict) else a
            if a.get("type") == "score":
                out[name] = round(a["score"] + 1, 3)
                out[f"{name}_confidence"] = a.get("confidence")
                out[f"{name}_probs"] = a.get("probabilities")
            elif a.get("type") == "choice":
                out[name] = a.get("choice") or a.get("answer")
                out[f"{name}_probs"] = a.get("probabilities")
        return out, cost
