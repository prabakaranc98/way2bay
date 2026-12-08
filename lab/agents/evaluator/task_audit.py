"""evaluator, task auditor: reads benchmark tasks the way a careful reviewer would, labels each on the dimensions of
lab/evals/dimensions.py, rates need, voice, clarity and value on anchored 1-5 scales, names its problems, and says how a
real person would ask for the same thing (keeping what makes it checkable).

LangChain `create_agent` (no tools) + structured output (ToolStrategy) + the shared tracing middleware, like the judge.
It audits tasks, never agents' answers, and never sees golds. Its ratings are uncalibrated until the owner rates a sample
blind (lab/EVALUATORS.md); they are reported beside code-computed measures of the same tasks (lab/evals/audit_tasks.py).
"""
from __future__ import annotations

from typing import Literal

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field, create_model

from agents.middleware import TraceMiddleware
from evals.dimensions import DIMENSIONS, SCALES, describe

AUDITOR = f"""You review tasks for a benchmark of AI agents that help people with the San Francisco Bay Area: where things are,
how to get around, where to live, where to meet, what to discover. Agents answer with map tools; code checks the answers.
A good task is something a real person in a real situation would ask, in words they would use, with one checkable answer
(or a clear way to judge it), and it exercises a skill that matters. Tasks were written by templates and by AI writers, so
be candid: say when one reads like a quiz, a form or a spec sheet.

Some families have many right answers by design (discovery, plans, decisions that list options): code checks them against
the limits the task states, and a judge rates the rest. For those, clarity means whether the limits are stated well enough
for code to check, not whether only one answer exists. Each task ends with the answer format the agents must use; that
line is required by the harness, so do not count it as a problem.

{describe()}

Some tasks come with the person's saved profile and the house rules, which the assistant already has: judge the message
the person types, given that context (a short message that relies on the profile is natural, not underspecified).

For every task you are given: label it on each dimension, rate it on each scale, list its problems (short phrases, at
most four; none if it is good), and write how a real person would ask for the same thing in at most 60 words, keeping
every limit that makes the answer checkable (you may move definitions into a plain 'assume ...' clause at the end)."""

Dim = create_model("Dimensions", **{d: (Literal[tuple(spec["values"])], Field(description=spec["about"])) for d, spec in DIMENSIONS.items()})


class TaskReview(BaseModel):
    id: str = Field(description="The task's id, exactly as given.")
    dimensions: Dim  # type: ignore[valid-type]
    need: int = Field(ge=1, le=5, description=SCALES["need"][0])
    voice: int = Field(ge=1, le=5, description=SCALES["voice"][0])
    clarity: int = Field(ge=1, le=5, description=SCALES["clarity"][0])
    value: int = Field(ge=1, le=5, description=SCALES["value"][0])
    problems: list[str] = Field(default_factory=list, description="Short phrases, at most four.")
    as_a_person_would_ask: str = Field(description="The same request in a real person's words, at most 60 words.")


class Audit(BaseModel):
    reviews: list[TaskReview]


def build_auditor(model, model_id: str):
    tracer = TraceMiddleware(model_id, 4)
    agent = create_agent(model, tools=[], system_prompt=AUDITOR, name="way2bay-task-auditor", response_format=ToolStrategy(Audit),
                         middleware=[tracer])
    return tracer, agent


def render(batch: list[dict]) -> str:
    """A batch of tasks as the auditor sees them: id, family, the text, and the answer form (never the gold)."""
    out = [f"Review these {len(batch)} tasks."]
    for it in batch:
        ctx = ""
        if it.get("profile"):  # v2 tasks: the agent reads the person's saved profile and the house rules as context
            ctx = (f"[The assistant already has this person's saved profile: {it['profile']}]\n"
                   + (f"[From earlier conversations the assistant knows: {it['priorities']}]\n" if it.get("priorities") else "") +
                   f"[House rules the assistant knows, stated once for all tasks: {it.get('assumptions', '')}]\nThe person types:\n")
        out.append(f"\n--- task {it['id']} (family: {it.get('family') or it.get('skill')}; answer type: {it.get('answer_type', '?')})\n{ctx}{it['text']}")
    return "\n".join(out)
