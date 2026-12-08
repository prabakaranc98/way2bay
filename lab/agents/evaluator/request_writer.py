"""evaluator, request writer: turns a task's checkable core into what a real person would type to an assistant that
already knows them. It writes words, never limits: the objectives, limits and gold come from the compiler and stay
checked by code; the writer only says them the way the person would.

Why (lab/PRACTICES.md): tasks from real workflows in people's words [T]; the smallest set of high-signal tokens, with
context loaded when needed [C]; a user profile kept as memory, not repeated in every message [AC module 5]. The writer
and the task auditor are different model families, so the auditor does not grade its own writing.
"""
from __future__ import annotations

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field

from agents.middleware import TraceMiddleware

WRITER = """You write the message a real person types to their AI assistant about life in the San Francisco Bay Area. The
assistant already has the person's saved profile (where they live, their weekly places, what they like, how far they will
walk) and what they said matters to them for this kind of decision, so the person does not repeat it; they write the way
people text: short, first person, a little informal, with the reason they are asking. You are given the profile, the
situation, the decision they need, and what they already told the assistant matters. Write one message, at most 50 words,
that:
- asks for exactly that decision (one pick and what they give up, or every option worth considering);
- may lean on what the assistant knows ("the usual things", "you know my week") or name the one thing that matters most to
  them, but does not list every criterion;
- names anything the assistant does not already know (a friend's station, for instance);
- adds no new limits, numbers, places, wishes or weights (nothing matters "more" unless given); no formulas or definitions;
  no gender for anyone; no greeting; each message stands alone (never "same thing" or "as before");
- does not sound like a form, a quiz or a spec sheet.
Then list which of the things that matter your message mentions (possibly none)."""


class Draft(BaseModel):
    id: str = Field(description="The task id, exactly as given.")
    request: str = Field(description="The person's message, at most 60 words.")
    objectives_named: list[str] = Field(description="The objectives the message names, in the words given.")


class Drafts(BaseModel):
    drafts: list[Draft]


def build_writer(model, model_id: str):
    tracer = TraceMiddleware(model_id, 4)
    agent = create_agent(model, tools=[], system_prompt=WRITER, name="way2bay-request-writer", response_format=ToolStrategy(Drafts),
                         middleware=[tracer])
    return tracer, agent


def render(batch: list[dict]) -> str:
    out = [f"Write {len(batch)} messages."]
    for it in batch:
        n = it["need"]
        extra = f"Also known to the assistant: {it['priorities']}\n" if it.get("priorities") else ""
        out.append(f"\n--- task {it['id']}\nSaved profile: {it['profile']}\n{extra}Situation: {n['situation']}\nThe decision: {n['decision']}\n"
                   f"Already told the assistant matters: {'; '.join(n['objectives'])}\nThe assistant does not know yet: {n.get('not_in_profile') or 'nothing'}")
    return "\n".join(out)


PROFILE = """You write a person's saved profile for their AI assistant: a short, well-written paragraph (90-140 words) in the
third person that an assistant would keep about its user, from the facts you are given. Keep every fact exactly (station
names verbatim, every number of minutes, every weekly place and day, every kind of place they like, in plain words), add
nothing that is not given, and leave out anything that reads like a form ("Likes:", lists, semicolons). Write it so a
reader knows who this person is and how they move through the week. Refer to the person as "they": no name, no id, and
no gender the facts do not give."""


class Profile(BaseModel):
    id: str = Field(description="The persona id, exactly as given.")
    profile: str = Field(description="The profile paragraph, 90-140 words.")


class Profiles(BaseModel):
    profiles: list[Profile]


def build_profile_writer(model, model_id: str):
    tracer = TraceMiddleware(model_id, 4)
    agent = create_agent(model, tools=[], system_prompt=PROFILE, name="way2bay-profile-writer", response_format=ToolStrategy(Profiles),
                         middleware=[tracer])
    return tracer, agent


def render_profiles(personas: list[dict], facts) -> str:
    return "\n".join([f"Write {len(personas)} profiles."] + [f"\n--- persona {p['id']}\n{facts(p)}" for p in personas])
