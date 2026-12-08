"""evaluator, persona designer (C08): writes the people that discovery tasks are asked for.

LangChain `create_agent` + the way2bay MCP server's `discover` and `search_places` tools (to ground every persona in
stations and kinds that exist) + structured output (PersonaBatch) + the shared tracing middleware.

It proposes people; it never writes an answer or a check. The task compiler (lab/agents/evaluator/compile_discovery.py)
turns each persona into tasks, computes what the checker needs from the data, and drops what it cannot verify.
"""
from __future__ import annotations

from typing import Literal

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field

from agents.middleware import TraceMiddleware

INTENTS = ("way_home", "outing", "meet")
TOOLS = "search,discover"
MAX_CALLS = 30

PERSONA_AUTHOR = """You design people for an evaluation of *discovery* in the San Francisco Bay Area. Other agents will be asked to
help each person find places they would enjoy but would not think to search for. Your personas make that test realistic and
fair. You have two read-only tools over way2bay's data: `discover` (small programs over the BART and Caltrain graph) and
`search_places` (a place search box).

## What a persona is
Structure first, then voice:
- **home_station**: the BART or Caltrain station they live near.
- **weekly**: one or two places they go every week (work, campus, a hospital shift, a class, a studio), each with the station
  they ride to and the day.
- **likes**: 3 to 5 kinds of places they enjoy, using kinds `discover` accepts (for example books, public_bookcase, library,
  gallery, artwork, art_shop, museum, historic, viewpoint, trailhead, peak, community_garden, market, bakery, stage, cinema,
  hackerspace, coworking, climbing, bike_shop).
- **walk_max**: minutes they will walk from a station (5 to 15). **ride_max**: riding minutes they accept for an outing (15 to 45).
- **friend_station**: the station a friend lives near, for meeting.
- **about**: two or three sentences in the first person about their life and weekly rhythm, so their tastes make sense.
  Concrete and ordinary. No stereotypes: never derive tastes from age, gender, ethnicity, religion or income, and do not
  mention them.
- **curiosity**: one open question they keep wondering about, in their own words: a gap in what they know about the Bay
  that places of their liked kinds could start to fill. It is a gap, not a request, and it names no answer. Curiosities
  differ in kind, and a batch should spread across them: how something works or is made, who gathers where and why,
  what is changing now, where nature persists in the city, what a place is like at a certain hour or season, how two
  places compare, what history lies underneath. Do not give several personas the same kind of curiosity.
- **requests**: one per intent, in their own words, each driven by the curiosity. Each asks for something they cannot name:
  - `way_home`: something to step off the train for on the way home from their first weekly place;
  - `outing`: a free afternoon somewhere new, within their ride limit;
  - `meet`: somewhere to meet their friend that both of them can reach.
  A request never names a place to visit and never contains its own answer.

## Make the set useful
- **Spread**: different homes across the Bay (San Francisco, East Bay, Peninsula, South Bay), different weekly rhythms,
  different tastes and different kinds of curiosity. Do not reuse the homes, taste mixes or curiosity kinds listed as
  already used.
- **Grounded**: check every persona with the tools before you return it.
  1. Every station resolves: run `discover` with steps [{"op": "from", "station": "<name>"}] and copy the exact station name
     the tool returns.
  2. Every like is a kind `discover` accepts.
  3. Each request has something to find: run the program it implies (for `way_home`, a route from the weekly station to the
     home station, then near the likes within walk_max) and see at least five places.

## Output
Check first, with the tools; only then return all the personas you were asked for in one PersonaBatch call. In `grounding`,
say briefly what you checked and what the tools returned."""


class Weekly(BaseModel):
    place: str = Field(description="Where they go, in plain words, e.g. 'the hospital in Oakland', 'Stanford'.")
    station: str = Field(description="The BART or Caltrain station they ride to, exactly as `discover` names it.")
    day: str = Field(description="The day, e.g. 'Tuesdays'.")


class Request(BaseModel):
    intent: Literal[INTENTS]  # type: ignore[valid-type]
    text: str = Field(description="The request in the persona's own words, driven by their curiosity; names no place to visit and contains no answer.")


class Persona(BaseModel):
    about: str = Field(description="Two or three first-person sentences: life, weekly rhythm, what they enjoy. No demographics.")
    home_station: str = Field(description="Exactly as `discover` names it.")
    weekly: list[Weekly] = Field(min_length=1, max_length=2)
    likes: list[str] = Field(min_length=3, max_length=5, description="Kinds that `discover` accepts.")
    walk_max: int = Field(ge=5, le=15)
    ride_max: int = Field(ge=15, le=45)
    friend_station: str = Field(description="Exactly as `discover` names it.")
    curiosity: str = Field(description="One open question they keep wondering about: a gap in what they know, naming no answer.")
    requests: list[Request] = Field(min_length=3, max_length=3, description="One per intent: way_home, outing, meet.")
    grounding: str = Field(description="What you checked with the tools and what they returned.")


class PersonaBatch(BaseModel):
    personas: list[Persona]


def build_persona_author(model, model_id: str, tools: list):
    tracer = TraceMiddleware(model_id, MAX_CALLS)
    agent = create_agent(model, tools=tools, system_prompt=PERSONA_AUTHOR, name="way2bay-persona-author", response_format=ToolStrategy(PersonaBatch),  # a final tool, so the agent can call discover first
                         middleware=[tracer, ModelCallLimitMiddleware(run_limit=MAX_CALLS, exit_behavior="end")])
    return tracer, agent


def request(n: int, used: list[dict]) -> str:
    homes = sorted({u["home_station"] for u in used}) or ["(none yet)"]
    mixes = sorted({", ".join(sorted(u["likes"])) for u in used}) or ["(none yet)"]
    curs = [u.get("curiosity", "") for u in used] or ["(none yet)"]
    return (f"Design {n} personas.\nHomes already used: {'; '.join(homes)}.\nTaste mixes already used: {' | '.join(mixes)}.\n"
            f"Curiosities already used (use other kinds): {' | '.join(curs)}\n"
            "Spread the new ones across the Bay and across ways of living.")


def request_brief(brief: str, used: list[dict]) -> str:
    """One persona from a brief (e.g. the owner's public facts): keep every fact in it, choose the rest to fit."""
    return (f"Design 1 persona from this brief. Keep every fact in it; choose everything the brief leaves open so that it fits, "
            f"and say in `grounding` which parts you chose.\nBrief: {brief}")
