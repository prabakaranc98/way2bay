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
    "discover-spatialrag": {"prompt": prompts.DISCOVER_SPATIALRAG, "tools": "spatialrag", "turns": 12, "meter": False},
    "discover-agenticrag": {"prompt": prompts.DISCOVER_AGENTICRAG, "tools": "semantic,facts", "turns": 16, "meter": False},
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

# One name per system for every report, and the pattern it follows (lab/PRACTICES.md: [W] Anthropic's workflow and agent
# patterns, [LG] LangGraph's). A setup's name is its family prefix + system; files may add variants (~r2, ~idx2, ~c28).
SYSTEMS = {
    "memory": ("memory (no tools)", "single call"), "closed": ("memory (no tools)", "single call"),
    "bespoke": ("bespoke map tools", "agent with tools"), "sql": ("SQL over places", "agent with tools"),
    "guided": ("map tools + SQL", "agent with tools"), "analyst": ("SQL analyst (every table)", "agent with tools"),
    "solver": ("analyst + planner", "agent with a symbolic solver"),
    "search": ("keyword search", "retrieval"), "vector": ("hybrid search", "retrieval"), "hybrid": ("hybrid search", "retrieval"),
    "bm25": ("BM25 search", "retrieval"), "dense": ("dense search", "retrieval"), "kgrag": ("knowledge-graph RAG", "retrieval"),
    "spatialrag": ("Spatial-RAG-style", "retrieval with a spatial filter"),
    "agenticrag": ("agentic RAG", "chained retrieval with checks"),
    "graph": ("graph tools", "agent with tools"), "program": ("graph program", "agent writes a program"),
    "loop": ("program loop", "evaluator-optimizer"), "program2": ("program + match + request check", "agent writes a program"),
    "loop2": ("loop + match + request check", "evaluator-optimizer"),
}
_FULL = {"graph": ("analyst + graph tools", "agent with tools")}  # the C06 QA setup, not the discovery one


def system_of(arm: str) -> tuple[str, str]:
    """(display name, pattern) of a setup or a variant file label such as 'discover-dense~idx2'."""
    base, _, variant = arm.partition("~")
    name, pattern = _FULL.get(base) or SYSTEMS.get(base.split("-", 1)[-1], (base, ""))
    return (f"{name} ~{variant}" if variant else name), pattern


def build_agent(arm: str, model, model_id: str, tools: list, turns: int | None = None, context: str | None = None,
                harness: int = 1):
    """turns: the model-call limit; defaults to the arm's, and a run may override it (run.py --turns).
    context: what the assistant already knows for this task (three-part tasks: the person's saved profile, what they said
    matters, the house rules), appended to the system prompt as memory, the way an assistant holds a user's profile."""
    cfg = ARMS[arm]
    turns = turns or cfg["turns"]
    tracer = TraceMiddleware(model_id, turns, cfg["meter"])
    prompt = cfg["prompt"] + (prompts.WORKING_RULES.format(turns=turns) if harness >= 2 else "") + (f"\n\n{context}" if context else "")
    if harness >= 2:  # v2: the last call answers instead of being cut off
        from agents.middleware import FinalAnswerMiddleware
        final = FinalAnswerMiddleware(turns)
        tracer.final = final
        mw = [tracer, final, ModelCallLimitMiddleware(run_limit=turns + 1, exit_behavior="end")]
    else:
        mw = [tracer, ModelCallLimitMiddleware(run_limit=turns, exit_behavior="end")]
    agent = create_agent(model, tools=tools, system_prompt=prompt, name=f"way2bay-{arm}", middleware=mw)
    return tracer, agent
