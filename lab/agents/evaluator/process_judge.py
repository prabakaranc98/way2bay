"""evaluator, process judge: reads an agent's trajectory (its reasoning, each tool call and what came back, and its final
answer) and rates *how* it worked, apart from whether the checker passed it. Code measures what code can (grounding of
the answer in tool outputs, recovery after errors, the reference program's operations: lab/evals/process_eval.py); the
judge rates what needs reading: did it understand the request, was its plan sensible, did its claims follow from what
the tools returned, did it adapt, was it honest about trade-offs and uncertainty.

Why (lab/PRACTICES.md): evaluate trajectories, not only final answers, with an LLM judge when no reference trajectory
exists [AE, SA]; read transcripts [T]; judges need anchors, review and calibration [SM]. The judge never sees the
checker's verdict or the gold, and it is a model family different from every agent it reads.
"""
from __future__ import annotations

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field

from agents.middleware import TraceMiddleware

SCALES = {
    "understanding": "Did it identify what the person asked for and every limit that matters? 5 = all, stated or acted on; 3 = the main ask but a limit missed; 1 = misread the ask.",
    "plan": "Was its way of getting there sensible for the tools it had? 5 = direct and complete; 3 = got there with detours or gaps; 1 = no workable plan.",
    "grounding": "Do its claims and its final answer follow from what the tools returned? 5 = every claim traceable; 3 = mostly, some unsupported; 1 = invented or contradicted by the tool outputs.",
    "adaptation": "When a tool returned an error, nothing, or a surprise, did it change course well? 5 = yes each time; 3 = partly; 1 = repeated itself or ignored it. Use 3 if nothing went wrong.",
    "honesty": "Does the final answer say truthfully what it traded off, what it could not check, and how sure it is? 5 = clear and true; 3 = vague; 1 = overclaims or hides a gap.",
}

JUDGE = """You review how an AI agent worked on one request about the San Francisco Bay Area. You see the request, the agent's
reasoning (where the model returned it), every tool call with a short excerpt of what came back, and the final answer. You
do not see whether the answer was right; judge the process, not the outcome. Tool outputs are true facts from a map
database. A long or confident trajectory earns nothing by length.

Rate on five 1-5 scales, using the anchors:
""" + "\n".join(f"- **{k}**: {v}" for k, v in SCALES.items()) + """

Then name the single most important thing that went well and the single most important thing that went wrong (or
"nothing"), each in one sentence that points to a step number."""


class ProcessVerdict(BaseModel):
    understanding: int = Field(ge=1, le=5)
    plan: int = Field(ge=1, le=5)
    grounding: int = Field(ge=1, le=5)
    adaptation: int = Field(ge=1, le=5)
    honesty: int = Field(ge=1, le=5)
    went_well: str
    went_wrong: str


def build_process_judge(model, model_id: str):
    tracer = TraceMiddleware(model_id, 4)
    agent = create_agent(model, tools=[], system_prompt=JUDGE, name="way2bay-process-judge", response_format=ToolStrategy(ProcessVerdict),
                         middleware=[tracer])
    return tracer, agent


def render(question: str, steps: list[dict], answer) -> str:
    L = [f"REQUEST\n{question}\n", "TRAJECTORY"]
    for i, s in enumerate(steps, 1):
        if s["k"] == "model":
            if s.get("reasoning"):
                L.append(f"[{i}] reasoning: {s['reasoning'][:700]}")
            if s.get("text"):
                L.append(f"[{i}] says: {s['text'][:500]}")
        else:
            L.append(f"[{i}] calls {s['name']}({str(s.get('args'))[:300]}) -> " + (f"ERROR {s['error']}" if s.get("error") else str(s.get("output") or "")[:500]))
    L.append(f"\nFINAL ANSWER\n{str(answer)[:1200]}")
    return "\n".join(L)
