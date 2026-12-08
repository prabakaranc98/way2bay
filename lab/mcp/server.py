"""way2bay MCP server: the Lab's map tools and its read-only SQL tool, over stdio.

From the repository (reads site/data):
    .venv/bin/python lab/mcp/server.py [--tools all|bespoke|sql]

From anywhere, the public copy the site serves (generated from this file by lab/mcp/build.py):
    uv run https://pracha.me/way2bay/site/mcp/way2bay_mcp.py
    claude mcp add way2bay -- uv run https://pracha.me/way2bay/site/mcp/way2bay_mcp.py

The tools are the same functions the Lab's harnesses call (lab/geo.py, lab/sqltool.py), with the same
names, descriptions, schemas and output text. Everything is read-only. The standalone copy downloads the
public data files it needs (about 12 MB) into ~/.cache/way2bay/ and refreshes them when the site's build
date changes. Logs go to stderr; stdout carries the protocol.
"""
import argparse
import asyncio
import json
import os
import sys
import urllib.request
from pathlib import Path

SITE_DATA = "https://pracha.me/way2bay/site/data/"
DATA_FILES = ["meta.json", "neighborhoods.geojson", "places.geojson", "stations.geojson", "tracts.geojson",
              "creeks.geojson", "trails.geojson", "mobility.json"] + [f"parquet/{t}.parquet" for t in (
              "tracts", "neighborhoods", "cities", "stations", "places", "living", "getaways", "ai_companies", "rooms",
              "quakes", "waymo_cities", "waymo_evidence", "waymo_hubs", "rail_edges")]
TOOLSETS = {"bespoke", "sql", "atlas", "solver", "graph", "search", "discover", "semantic", "bm25", "dense", "kgrag", "spatialrag", "facts"}
INSTRUCTIONS = (
    "way2bay: open data for people moving to San Francisco and the Bay Area (Census ACS, DataSF, OpenStreetMap, "
    "Wikidata, BART/Caltrain/Muni/VTA timetables). Tools are read-only. Transit minutes are weekday arrivals "
    "8-10 am; walking minutes are straight-line distance x 1.3 at 80 m/min. Map: https://pracha.me/way2bay/ · "
    "data dictionary: https://pracha.me/way2bay/site/llms.txt")


def log(*a):
    print("[way2bay]", *a, file=sys.stderr, flush=True)


def _get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "way2bay-mcp"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def download_data(base, cache):
    """Fetch the public data into `cache`, again only when meta.json's build_date changes. Offline: use the cache."""
    cache.mkdir(parents=True, exist_ok=True)
    have = cache / "meta.json"
    try:
        meta = _get(base + "meta.json", 30)
    except OSError as e:
        if all((cache / f).exists() for f in DATA_FILES):
            log(f"offline ({e}); using cached data in {cache}")
            return cache
        raise SystemExit(f"way2bay: cannot download data from {base}: {e}")
    fresh = not have.exists() or json.loads(have.read_bytes()).get("build_date") != json.loads(meta).get("build_date")
    for f in DATA_FILES[1:]:
        if fresh or not (cache / f).exists():
            log(f"downloading {f}")
            (cache / f).parent.mkdir(parents=True, exist_ok=True)
            (cache / f).write_bytes(_get(base + f))
    have.write_bytes(meta)
    return cache


def import_tools():
    """geo and sqltool: embedded in the standalone file, imported from lab/ in the repository."""
    emb = globals().get("_EMBEDDED")
    if emb:
        import types
        for name in ("geo", "sqltool", "solver", "graph", "discover"):
            mod = types.ModuleType(name)
            mod.__file__ = f"way2bay/lab/{name}.py"
            sys.modules[name] = mod
            exec(compile(emb[name], f"way2bay/lab/{name}.py", "exec"), mod.__dict__)
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import geo
    import sqltool
    return geo, sqltool


def build_server(toolsets):
    """The MCP server (mcp 2.x low-level API): read-only tools, arguments checked against each tool's schema."""
    from mcp import types
    from mcp.server.lowlevel import Server

    geo, sqltool = import_tools()
    specs, fns = [], {}
    if "bespoke" in toolsets:
        for s in geo.TOOL_SCHEMAS:
            specs.append((s["name"], s["description"], s["input_schema"]))
            fns[s["name"]] = geo.TOOLS[s["name"]]
    if "sql" in toolsets:
        holder = {}
        specs.append((sqltool.SqlTool.name, sqltool.SqlTool.description, sqltool.SqlTool.schema))

        def run_sql(query):
            if "tool" not in holder:  # built on first use: loads every table, a few seconds
                holder["tool"] = sqltool.SqlTool()
            return holder["tool"](query)
        fns["sql"] = run_sql
    if "atlas" in toolsets:
        atlas_holder = {}
        specs.append((sqltool.AtlasTool.name, sqltool.AtlasTool.description, sqltool.AtlasTool.schema))

        def run_atlas(query):
            if "tool" not in atlas_holder:
                atlas_holder["tool"] = sqltool.AtlasTool()
            return atlas_holder["tool"](query)
        fns["atlas_sql"] = run_atlas
    if "solver" in toolsets:
        import solver
        specs.append((solver.TOOL_SCHEMA["name"], solver.TOOL_SCHEMA["description"], solver.TOOL_SCHEMA["input_schema"]))
        fns["solve"] = lambda **spec: solver.solve(spec)
    if "graph" in toolsets:
        import graph
        for sch in graph.TOOL_SCHEMAS:
            specs.append((sch["name"], sch["description"], sch["input_schema"]))
            fns[sch["name"]] = graph.TOOLS[sch["name"]]
    if toolsets & {"search", "discover"}:  # C08: the search-box baseline and the graph-program tool
        import discover
        for sch in discover.TOOL_SCHEMAS:
            if (sch["name"] == "search_places" and "search" in toolsets) or (sch["name"] == "discover" and "discover" in toolsets):
                specs.append((sch["name"], sch["description"], sch["input_schema"]))
                fns[sch["name"]] = discover.TOOLS[sch["name"]]
    want = {"semantic_search": "semantic", "bm25_search": "bm25", "dense_search": "dense", "kg_retrieve": "kgrag",
            "spatial_rag": "spatialrag", "place_facts": "facts"}
    if toolsets & set(want.values()) and "_EMBEDDED" not in globals():  # C08 retrieval baselines: repository and local servers only
        try:
            import kgrag
            import semsearch
            for mod in (semsearch, kgrag):
                for sch in mod.TOOL_SCHEMAS:
                    if want[sch["name"]] in toolsets:
                        specs.append((sch["name"], sch["description"], sch["input_schema"]))
                        fns[sch["name"]] = mod.TOOLS[sch["name"]]
        except ImportError as e:
            log(f"retrieval tools unavailable ({e}); install fastembed")
    schemas = {n: sch for n, _, sch in specs}
    tools = [types.Tool(name=n, description=d, input_schema=sch,
                        annotations=types.ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False))
             for n, d, sch in specs]

    def text(t, error=False):
        return types.CallToolResult(content=[types.TextContent(type="text", text=t)], is_error=error)

    async def on_list_tools(ctx, params):
        return types.ListToolsResult(tools=tools)

    async def on_call_tool(ctx, params):
        fn = fns.get(params.name)
        if fn is None:
            return text(f"error: unknown tool {params.name}", True)
        try:
            out = await asyncio.to_thread(fn, **(params.arguments or {}))
        except Exception as e:  # noqa: BLE001  same text as the Lab's tool errors
            return text(f"error: {e}", True)
        return text(out if isinstance(out, str) else json.dumps(out, default=str))

    server = Server("way2bay", version="0.3", instructions=INSTRUCTIONS, website_url="https://pracha.me/way2bay/",
                    get_tool_input_schema=schemas.get, on_list_tools=on_list_tools, on_call_tool=on_call_tool)
    server.way2bay_functions = fns  # the same functions, for the local HTTP server's REST API
    return server, geo, tools


async def serve(toolsets):
    from mcp.server.stdio import stdio_server
    server, geo, _ = build_server(toolsets)
    if "bespoke" in toolsets:
        asyncio.get_running_loop().run_in_executor(None, geo.data)  # warm the data while the client connects
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main():
    ap = argparse.ArgumentParser(description="way2bay MCP server (stdio)")
    ap.add_argument("--tools", default="all", help="all, or a comma list of: bespoke (8 map tools), sql (v0.1 SQL tool), atlas (SQL over every published table), solver (constraint planner), graph (Bay graph traversal), search (place search box), discover (graph programs), semantic (BM25 + embeddings), bm25, dense, kgrag (knowledge-graph retrieval); these four repository only")
    ap.add_argument("--data", default=None, help="a local copy of site/data (default: the repository's, or a download)")
    ap.add_argument("--site", default=SITE_DATA, help="where the standalone copy downloads data from")
    ap.add_argument("--list", action="store_true", help="print the tool list as JSON and exit (no protocol)")
    a = ap.parse_args()
    toolsets = TOOLSETS if a.tools == "all" else set(a.tools.split(","))
    if not toolsets <= TOOLSETS:
        raise SystemExit(f"--tools must be all or a subset of {sorted(TOOLSETS)}")
    if a.data:
        os.environ["WAY2BAY_DATA"] = str(Path(a.data).resolve())
    elif "_EMBEDDED" in globals() and not os.environ.get("WAY2BAY_DATA"):
        os.environ["WAY2BAY_DATA"] = str(download_data(a.site, Path.home() / ".cache" / "way2bay" / "data"))
    if a.list:
        _, _, tools = build_server(toolsets)
        print(json.dumps([t.model_dump(by_alias=True, exclude_none=True) for t in tools], indent=1))
        return
    asyncio.run(serve(toolsets))


# --- build.py inserts the embedded modules here ---

if __name__ == "__main__":
    main()
