"""way2bay as a local server: the map (GIS + UX), the Lab, the data contract, MCP over HTTP and a REST API, in one process.

    .venv/bin/python server/way2bay_server.py            # http://127.0.0.1:8780
    make server                                          # the same

    /site/                the map (as on GitHub Pages)            /lab/        the Lab page and results
    /site/data/...        the data contract (GeoJSON, Parquet, llms.txt, meta.json)
    /mcp                  MCP over streamable HTTP: all 17 tools (map, SQL, atlas SQL, solve, Bay graph, search, discover)
    /api/tools            GET: the tools with their JSON Schemas
    /api/tools/{name}     POST a JSON object of arguments: the tool's result as JSON
    /api/health           tools, data build date, endpoints

Connect an MCP client:   claude mcp add --transport http way2bay http://127.0.0.1:8780/mcp
GitHub Pages serves the same map and data as static files; this server is the local environment for agents, with MCP
over HTTP instead of a stdio process per client. It binds to 127.0.0.1 by default; every tool is read-only.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lab" / "mcp"))
sys.path.insert(0, str(ROOT / "lab"))

from starlette.requests import Request  # noqa: E402
from starlette.responses import JSONResponse, RedirectResponse  # noqa: E402
from starlette.routing import Mount, Route  # noqa: E402
from starlette.staticfiles import StaticFiles  # noqa: E402

import server as mcp_server  # noqa: E402  (lab/mcp/server.py)


def build_app(toolsets=None, host="127.0.0.1"):
    srv, geo, tools = mcp_server.build_server(toolsets or mcp_server.TOOLSETS)
    fns = srv.way2bay_functions
    schemas = [t.model_dump(by_alias=True, exclude_none=True) for t in tools]
    meta = json.loads((ROOT / "site" / "data" / "meta.json").read_text())

    async def list_tools(_: Request):
        return JSONResponse({"tools": schemas})

    async def call_tool(request: Request):
        name = request.path_params["name"]
        if name not in fns:
            return JSONResponse({"error": f"unknown tool {name}", "tools": sorted(fns)}, status_code=404)
        try:
            args = await request.json() if (await request.body()) else {}
            out = await asyncio.to_thread(fns[name], **args)
        except TypeError as e:
            return JSONResponse({"error": f"bad arguments: {e}"}, status_code=400)
        except Exception as e:  # noqa: BLE001
            return JSONResponse({"error": f"{type(e).__name__}: {e}"}, status_code=500)
        try:
            return JSONResponse(out if not isinstance(out, str) else {"text": out})
        except (TypeError, ValueError):
            return JSONResponse(json.loads(json.dumps(out, default=str)))

    async def health(_: Request):
        return JSONResponse({"ok": True, "tools": len(fns), "data_build_date": meta.get("build_date"),
                             "endpoints": {"map": "/site/", "lab": "/lab/", "data": "/site/data/", "mcp": "/mcp", "rest": "/api/tools"}})

    routes = [
        Route("/", lambda r: RedirectResponse("/site/")),
        Route("/api/health", health),
        Route("/api/tools", list_tools),
        Route("/api/tools/{name}", call_tool, methods=["POST"]),
        Mount("/site", StaticFiles(directory=ROOT / "site", html=True), name="site"),
        Mount("/lab", StaticFiles(directory=ROOT / "lab", html=True), name="lab"),
    ]
    if host == "127.0.0.1":
        mode = "local"
    else:
        mode = "lan"
    app = srv.streamable_http_app(streamable_http_path="/mcp", custom_starlette_routes=routes, host=host)
    app.state.way2bay = {"tools": len(fns), "mode": mode}
    if "bespoke" in (toolsets or mcp_server.TOOLSETS):
        geo.data()  # warm the map data before the first request
    return app


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1", help="127.0.0.1 (default) keeps it on this machine")
    ap.add_argument("--port", type=int, default=8780)
    ap.add_argument("--tools", default="all", help="all, or a comma list of bespoke, sql, atlas, solver, graph")
    a = ap.parse_args()
    import uvicorn
    toolsets = mcp_server.TOOLSETS if a.tools == "all" else set(a.tools.split(","))
    print(f"way2bay server: http://{a.host}:{a.port}/site/ (map) · /lab/ · /mcp (MCP) · /api/tools (REST)", file=sys.stderr)
    uvicorn.run(build_app(toolsets, a.host), host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
