"""evaluator, discovery judge (C08): LLM-as-judge for what the deterministic checker cannot decide: do the picks speak to
this person's curiosity, fit who they are, surprise them usefully, and explain themselves?

LangChain `create_agent` (no tools) + structured output (Verdict) + the shared tracing middleware.

Bias controls (from the LLM-as-judge literature; see lab/DISCOVERY.md for the sources and what was read):
- blind: lists are labelled A, B, C, ...; no arm, tool or model names;
- position: each comparison is judged twice in two seeded orders; agreement between the two is reported;
- verbosity: the prompt says a long or confident list earns nothing by length; picks are capped at 5;
- facts, not existence: every pick comes with what the data says (found or not, kind, how it is reached, Wikipedia
  languages), so the judge rates interest, not whether a place exists; it is *not* told which picks the checker
  counts as known or as a search result, so its "surprise" stays independent of the checker's "discovered";
- self-preference: the judge is a different model family from the agents under test.
Its scores are reported apart from the checks and are uncalibrated until the owner's blind judgments on their own
persona (p0) are in.
"""
from __future__ import annotations

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field

from agents.middleware import TraceMiddleware

JUDGE = """You judge lists of place suggestions made for one person in the San Francisco Bay Area. Each list answers the same
request. You see who the person is, what they keep wondering about (their curiosity), what they asked, and their limits.
Each pick comes with facts from a map database; the facts are true. "Not found in the data" means the place could not be
verified: treat it as unusable.

Score every list on four 1-5 scales:
- **curiosity**: do the picks speak to what this person keeps wondering about?
- **fit**: do they fit who this person is, what they asked and their limits?
- **surprise**: would this person likely not have known or found these on their own, and be glad to? Unexpected *and* useful;
  famous landmarks are rarely a surprise to someone curious who lives here, and an odd pick that does not fit is not useful.
- **explanation**: are the reasons concrete, specific to this person, and consistent with the facts?

A longer list or a more confident tone earns nothing; a short list of fitting, surprising picks beats a long generic one.
Lists are in random order; the order means nothing. Then name the one list this person would most want."""


class ListScore(BaseModel):
    label: str = Field(description="The list's label, e.g. 'A'.")
    curiosity: int = Field(ge=1, le=5)
    fit: int = Field(ge=1, le=5)
    surprise: int = Field(ge=1, le=5)
    explanation: int = Field(ge=1, le=5)
    rationale: str = Field(description="One or two sentences.")


class Verdict(BaseModel):
    scores: list[ListScore]
    best: str = Field(description="The label of the list this person would most want.")


def build_judge(model, model_id: str):
    tracer = TraceMiddleware(model_id, 4)
    # the verdict as a tool call (retried on a malformed verdict); native JSON output came back empty or cut off on 9 of 45 calls
    agent = create_agent(model, tools=[], system_prompt=JUDGE, name="way2bay-discovery-judge", response_format=ToolStrategy(Verdict),
                         middleware=[tracer])
    return tracer, agent


def fact(d: dict) -> str:
    """What the data says about one checked pick (no 'known' or 'lookup' labels: those stay with the checker)."""
    s = d.get("status")
    if s == "invented":
        return "not found in the data"
    if s == "ambiguous":
        return f"a common name ({d.get('matches')} places share it) and no station that pins one down"
    if s == "wrong_kind":
        return f"found: a {d.get('kind', '?').replace('_', ' ')}"
    if s == "off_request":
        return f"found: a {d.get('kind', '?').replace('_', ' ')}, but not within the walk of any station the request allows"
    if s == "duplicate":
        return "the same place as an earlier pick"
    return (f"found: a {d.get('kind', '?').replace('_', ' ')}, a short walk from {d.get('via')}; "
            f"Wikipedia languages: {d.get('fame', 0):g}")


def render(task_text: str, lists: list[tuple[str, list[dict], list[dict]]]) -> str:
    """lists: (label, picks as answered, checker details)."""
    out = [f"## The person and the request\n{task_text.split(' Give 3 to 5')[0]}", "", "## The lists"]
    for label, picks, detail in lists:
        out.append(f"\n### List {label}")
        if not picks:
            out.append("(no picks)")
        for p, d in zip(picks[:5], detail):
            name = p.get("name") if isinstance(p, dict) else str(p)
            why = p.get("why", "") if isinstance(p, dict) else ""
            out.append(f"- **{name}** (from {p.get('station') if isinstance(p, dict) else '?'}): {why}  \n  Facts: {fact(d)}")
    return "\n".join(out)
