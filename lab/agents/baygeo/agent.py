"""baygeo: the agent under test. LangChain `create_agent` + tools from the way2bay MCP server + tracing middleware.

An arm is a system prompt, a tool set from the MCP server, and a model-call limit. Nothing else varies.

    async with mcp_tools(ARMS["bespoke"]["tools"]) as tools:
        tracer, agent = build_agent("bespoke", model, "qwen/qwen4-35b-a3b", tools)
        out = await agent.ainvoke({"messages": [{"role": "user", "content": "..."}]})
"""
from __future__ import annotations

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware

from agents.baygeo import prompts
from agents.middleware import TraceMiddleware
from sqltool import ATLAS_DOC, SCHEMA_DOC

ARMS = {
    "closed":  {"prompt": prompts.CLOSED_BOOK,          "tools": None,          "turns": 1,  "meter": False},
    "bespoke": {"prompt": prompts.BESPOKE,              "tools": "bespoke",     "turns": 10, "meter": False},
    "sql":     {"prompt": prompts.sql(SCHEMA_DOC),      "tools": "sql",         "turns": 12, "meter": True},
    "guided":  {"prompt": prompts.guided(SCHEMA_DOC),   "tools": "bespoke,sql", "turns": 12, "meter": False},
    # v0.2: every published table through atlas_sql, the same analyst method
    "analyst": {"prompt": prompts.guided(ATLAS_DOC),    "tools": "bespoke,atlas", "turns": 14, "meter": False},
    # C04: the same analyst plus the symbolic planner; the model translates, the solver searches
    "solver":  {"prompt": prompts.solver(ATLAS_DOC),    "tools": "bespoke,atlas,solver", "turns": 10, "meter": False},
    # C06: the same analyst plus graph traversal tools (the analyst arm sees the rail graph only as the rail_edges table)
    "graph":   {"prompt": prompts.graph(ATLAS_DOC),     "tools": "bespoke,atlas,graph", "turns": 12, "meter": False},
    # C08 discovery, the neurosymbolic ladder: same base prompt and answer format; only the representation and the
    # reasoning protocol change (memory -> search box -> graph tools -> graph programs -> hypothesis loop over programs)
    "discover-memory":  {"prompt": prompts.DISCOVER_MEMORY,  "tools": None,       "turns": 1,  "meter": False},
    "discover-search":  {"prompt": prompts.DISCOVER_SEARCH,  "tools": "search",   "turns": 12, "meter": False},
    "discover-vector":  {"prompt": prompts.DISCOVER_VECTOR,  "tools": "semantic", "turns": 12, "meter": False},
    "discover-bm25":    {"prompt": prompts.DISCOVER_BM25,    "tools": "bm25",     "turns": 12, "meter": False},
    "discover-dense":   {"prompt": prompts.DISCOVER_DENSE,   "tools": "dense",    "turns": 12, "meter": False},
    "discover-kgrag":   {"prompt": prompts.DISCOVER_KG,      "tools": "kgrag",    "turns": 12, "meter": False},
    # way2bay-Bench decisions (Pareto): the same ladder of tools, a decision prompt
    **{f"decide-{k}": {"prompt": prompts.DECIDE_BASE + "\n\n" + v, "turns": 1 if k == "memory" else 14, "meter": False,
                       "tools": {"memory": None, "search": "search", "hybrid": "semantic", "kgrag": "kgrag", "graph": "graph",
                                 "analyst": "bespoke,atlas", "program": "discover"}[k]} for k, v in prompts.DECIDE_PARAS.items()},
    "discover-graph":   {"prompt": prompts.DISCOVER_GRAPH,   "tools": "graph",    "turns": 14, "meter": False},
    "discover-program": {"prompt": prompts.DISCOVER_PROGRAM, "tools": "discover", "turns": 10, "meter": False},
    "discover-loop":    {"prompt": prompts.DISCOVER_LOOP,    "tools": "discover", "turns": 14, "meter": False},
    # round 2 (H10 meaning filter, H8 request check): same tools and limits, one added paragraph
    "discover-program2": {"prompt": prompts.DISCOVER_PROGRAM2, "tools": "discover", "turns": 10, "meter": False},
    "discover-loop2":    {"prompt": prompts.DISCOVER_LOOP2,    "tools": "discover", "turns": 14, "meter": False},
}


def build_agent(arm: str, model, model_id: str, tools: list, turns: int | None = None):
    """turns: the model-call limit; defaults to the arm's, and a run may override it (run.py --turns)."""
    cfg = ARMS[arm]
    turns = turns or cfg["turns"]
    tracer = TraceMiddleware(model_id, turns, cfg["meter"])
    agent = create_agent(model, tools=tools, system_prompt=cfg["prompt"], name=f"way2bay-{arm}",
                         middleware=[tracer, ModelCallLimitMiddleware(run_limit=turns, exit_behavior="end")])
    return tracer, agent
