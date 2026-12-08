"""evaluator: the agent that writes BayGeoBench v0.2 tasks. LangChain `create_agent` + the way2bay MCP server
(map tools + atlas_sql) + structured output (TaskBatch) + the same tracing middleware as baygeo.

It proposes; it never grades. Each task's gold is the output of its `gold_sql`, run by the curator
(lab/agents/evaluator/curate.py), which also rejects ties, leaks, empty results and duplicates.
"""
from __future__ import annotations

from typing import Literal

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain.agents.middleware import ModelCallLimitMiddleware
from pydantic import BaseModel, Field

from agents.evaluator.prompts import AUTHOR, FAMILIES
from agents.middleware import FinalAnswerMiddleware, TraceMiddleware
from sqltool import ATLAS_DOC

Family = Literal[tuple(FAMILIES)]  # type: ignore[valid-type]


class Task(BaseModel):
    family: Family
    question: str = Field(description="The question as a person would ask it, with every definition it needs.")
    answer_type: Literal["number", "name", "choice"]
    options: list[str] | None = Field(default=None, description="2-4 options for choice tasks; the gold is one of them.")
    gold_sql: str = Field(description="One read-only DuckDB query; the answer is row 1, column 1. Rankings put the ranking "
                                      "value in column 2 and end with ORDER BY ... LIMIT 1.")
    tolerance_rel: float | None = Field(default=None, description="For numbers: relative tolerance, e.g. 0.05.")
    steps: list[str] = Field(description="The reasoning steps a solver needs, in order.")
    tables: list[str] = Field(description="The tables the gold query uses.")
    why: str = Field(description="Why this task tells us something about an agent's geospatial reasoning.")


class TaskBatch(BaseModel):
    tasks: list[Task]


TOOLS = "bespoke,atlas"
MAX_CALLS = 30


def build_author(model, model_id: str, tools: list):
    tracer = TraceMiddleware(model_id, MAX_CALLS)
    agent = create_agent(model, tools=tools, system_prompt=AUTHOR.format(atlas_doc=ATLAS_DOC), name="way2bay-evaluator",
                         response_format=ToolStrategy(TaskBatch),  # a bare schema picks the provider's native JSON, enforced
                         # on the first reply, which leaves no room to explore with tools (2026-12-08: empty batches in 1 call)
                         middleware=[tracer, FinalAnswerMiddleware(MAX_CALLS, "No more tool calls. Submit now, with the output tool, the "
                                                                   "tasks whose gold query you ran and saw; leave out the rest."),
                                     ModelCallLimitMiddleware(run_limit=MAX_CALLS + 1, exit_behavior="end")])
    # 2026-12-08: at 30 calls the author was cut off mid-exploration and submitted nothing (3 of 4 empty families)
    return tracer, agent


def request(family: str, n: int, avoid: list[str], families: dict | None = None) -> str:
    seen = "\n".join(f"- {q}" for q in avoid[-40:]) or "- (none yet)"
    return (f"Write {n} tasks in the family `{family}`: {(families or FAMILIES)[family]}\n"
            f"Make them varied (different tables, places and kinds of reasoning) and of mixed difficulty.\n"
            f"Do not repeat or closely paraphrase these existing tasks:\n{seen}")
