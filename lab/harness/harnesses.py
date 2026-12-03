"""Three harnesses, kept as small as possible so the comparison is about the harness, not the prompt.

closed_book  no tools. The model answers from what it knows.
bespoke      eight purpose-built map tools (lab/geo.py): find_place, geo_relation, nearest_station, ...
freehand     FreeHand-style (microsoft.github.io/FreeHand: one general tool, a descriptive prompt with
             no workflow, a meter after every turn). Adapted: the one tool is read-only SQL over all
             of way2bay's data instead of bash, because bash runs with the user's permissions.

Every harness ends the same way: the final message carries {"answer": ..., "confidence": ...}.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field

from lab_paths import LAB

sys.path.insert(0, str(LAB))
import geo  # noqa: E402

ANSWER_PROTOCOL = ('Finish with one JSON object on its own line: {"answer": <string or number>, "confidence": <0-1>}. '
                   "For choices use one option exactly as written; for numbers give a number.")


@dataclass
class Tool:
    name: str
    description: str
    schema: dict
    fn: object = None

    def __call__(self, **kw):
        return self.fn(**kw)


@dataclass
class Harness:
    name: str
    system: str
    tools: list = field(default_factory=list)
    meter: bool = False
    max_turns: int = 10

    def run_tool(self, name, args):
        for t in self.tools:
            if t.name == name:
                try:
                    out = t(**args)
                except Exception as e:  # noqa: BLE001
                    return f"error: {e}", True
                return (out if isinstance(out, str) else json.dumps(out, default=str)), False
        return f"error: unknown tool {name}", True


def closed_book():
    return Harness("closed_book", "You answer questions about the San Francisco Bay Area from your own knowledge. "
                   "Give your single best answer even when unsure. " + ANSWER_PROTOCOL, max_turns=1)


def bespoke():
    tools = [Tool(s["name"], s["description"], s["input_schema"], geo.TOOLS[s["name"]]) for s in geo.TOOL_SCHEMAS]
    return Harness("bespoke", "You answer questions about the San Francisco Bay Area. You have map tools built on public data "
                   "(Census, DataSF, OpenStreetMap, Wikidata, transit timetables). Use them to check facts instead of guessing. "
                   + ANSWER_PROTOCOL, tools, max_turns=10)


def freehand():
    from sqltool import SCHEMA_DOC, SqlTool
    sql = SqlTool()
    tool = Tool(sql.name, sql.description, sql.schema, lambda query: sql(query))
    system = ("You are answering a question about the San Francisco Bay Area. You have one tool, `sql`, a read-only DuckDB "
              "database of way2bay's public data, described below. After each tool result you see a meter with your turn, "
              "tokens and cost so far.\n\n" + SCHEMA_DOC + "\n\n" + ANSWER_PROTOCOL)
    return Harness("freehand", system, [tool], meter=True, max_turns=12)


HARNESSES = {"closed_book": closed_book, "bespoke": bespoke, "freehand": freehand}
