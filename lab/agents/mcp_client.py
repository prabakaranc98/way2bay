"""Tools from the way2bay MCP server, for both agents: `langchain.mcp.MCPAdapter` (beta in langchain 1.5)
over stdio. One session stays open for a whole run, so the server loads its data once. The server process gets
the environment without the API key.

    async with mcp_tools("bespoke,sql") as tools: ...
"""
from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVED_URL = "https://pracha.me/way2bay/site/mcp/way2bay_mcp.py"


def server_command(toolset: str, server: str = "repo") -> tuple[str, list[str]]:
    """repo: lab/mcp/server.py · served: the generated site/mcp file on local data · url: the live file via uv."""
    if server == "repo":
        return sys.executable, [str(ROOT / "lab" / "mcp" / "server.py"), "--tools", toolset]
    if server == "served":
        return sys.executable, [str(ROOT / "site" / "mcp" / "way2bay_mcp.py"), "--tools", toolset, "--data", str(ROOT / "site" / "data")]
    if server == "url":
        return "uv", ["run", "--quiet", SERVED_URL, "--tools", toolset]
    raise ValueError(server)


@asynccontextmanager
async def mcp_tools(toolset: str | None, server: str = "repo"):
    """LangChain tools from the way2bay MCP server, one stdio session for the whole block."""
    if not toolset:
        yield []
        return
    import warnings
    from fastmcp.client.transports import StdioTransport
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # LangChainBetaWarning for langchain.mcp
        from langchain.mcp import MCPAdapter
    if server.startswith("http"):  # the local way2bay server (server/way2bay_server.py): MCP over streamable HTTP
        url = server if "://" in server else os.environ.get("WAY2BAY_MCP_URL", "http://127.0.0.1:8780/mcp")
        wanted = None if toolset == "all" else toolset.split(",")
        async with MCPAdapter(url) as adapter:
            tools = await adapter.list_tools()
            yield tools if wanted is None else [t for t in tools if _toolset_of(t.name) in wanted]
        return
    command, args = server_command(toolset, server)
    env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}
    async with MCPAdapter(StdioTransport(command=command, args=args, env=env, cwd=str(ROOT))) as adapter:
        yield await adapter.list_tools()


def _toolset_of(name: str) -> str:
    """Which toolset a tool belongs to (the HTTP server serves all of them; arms pick theirs)."""
    if name == "sql":
        return "sql"
    if name == "atlas_sql":
        return "atlas"
    if name == "solve":
        return "solver"
    if name.startswith("graph_"):
        return "graph"
    if name == "search_places":
        return "search"
    if name == "discover":
        return "discover"
    if name in ("semantic_search", "bm25_search", "dense_search", "kg_retrieve", "spatial_rag", "place_facts"):
        return {"semantic_search": "semantic", "bm25_search": "bm25", "dense_search": "dense", "kg_retrieve": "kgrag",
                "spatial_rag": "spatialrag", "place_facts": "facts"}[name]
    return "bespoke"
