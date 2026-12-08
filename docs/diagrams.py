"""The README's diagrams, generated from specs: vertical, 680 px wide, large type, so they read on GitHub mobile and desktop.

    python3 docs/diagrams.py        # -> docs/system.svg, docs/local_stack.svg, docs/discovery_study.svg

A spec is zones of rows of cards; cards with an `id` can be joined by `edges` (from, to, label). Edges are orthogonal
connectors routed in the gaps between rows (down from the source's bottom, across, down into the target's top; sideways
within a row; up the margin for a loop) and drawn beneath the cards, so a line never crosses a card. Every diagram has
its own off-white page, so it reads the same in GitHub's light and dark themes.

Owner's palette, fern on white: page and cards #ffffff, zones the off-white #f6f5ef, line #dcdccf, ink #2b2f28,
ink-2 #5d6557, forest #1d4a32, fern #2f6b2e, olive #666c3a, lichen #a7b8a0. Standard library only.
"""
from __future__ import annotations

from collections import defaultdict
from html import escape
from pathlib import Path

W, PAD, GAP_X, ROW_GAP, ZONE_GAP = 680, 22, 26, 40, 36
PAGE, SURF, ZONE, LINE, INK, INK2, FOREST, FERN, OLIVE, LICHEN = (
    "#ffffff", "#ffffff", "#f6f5ef", "#dcdccf", "#2b2f28", "#5d6557", "#1d4a32", "#2f6b2e", "#666c3a", "#a7b8a0")
LH, TITLE_H = 19, 22
ACCENT = {"fern": FERN, "olive": OLIVE, "forest": FOREST, "lichen": LICHEN}


def card_h(c):
    return 14 + TITLE_H + LH * len(c.get("lines", [])) + 12


def _text(line, x, y):
    code = line.startswith("`") and line.endswith("`") and line.count("`") == 2
    cls = "m" if code else "n" if line.startswith("~") else "x"
    txt = line.strip("`") if code else line.lstrip("~").replace("`", "")
    return f'<text x="{x:.1f}" y="{y}" class="{cls}">{escape(txt)}</text>'


def render(spec) -> str:
    y = 26
    head_txt = [f'<text x="{PAD}" y="{y + 8}" class="t">{escape(spec["title"])}</text>']
    y += 22
    if spec.get("subtitle"):
        head_txt.append(f'<text x="{PAD}" y="{y + 6}" class="s">{escape(spec["subtitle"])}</text>')
        y += 20
    y += 10
    zones, cards, labels, boxes, zone_flow, zone_of, label_end = [], [], [], {}, [], {}, {}
    targets = {e["to"] for e in spec.get("edges", [])}
    for zi, zone in enumerate(spec["zones"]):
        zy = y
        y += 34
        rows_ = zone["rows"]
        for ri, row in enumerate(rows_):
            cs = row["cards"]
            n = len(cs)
            cw = (W - 2 * PAD - 24 - GAP_X * (n - 1)) / n
            h = max(card_h(c) for c in cs)
            for i, c in enumerate(cs):
                x = PAD + 12 + i * (cw + GAP_X)
                if c.get("id"):
                    boxes[c["id"]] = (x, y, cw, h)
                    zone_of[c["id"]] = (zi, zy)
                col = ACCENT.get(c.get("accent", "fern"))
                hl = ' class="card hl"' if c.get("highlight") else ' class="card"'
                cards.append(f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{h}" rx="10"{hl}/>')
                cards.append(f'<rect x="{x:.1f}" y="{y}" width="5" height="{h}" rx="2.5" fill="{col}"/>')
                cards.append(f'<text x="{x + 16:.1f}" y="{y + 26}" class="b">{escape(c["title"])}</text>')
                for k, line in enumerate(c.get("lines", [])):
                    cards.append(_text(line, x + 16, y + 26 + TITLE_H + k * LH))
            nxt = rows_[ri + 1]["cards"] if ri + 1 < len(rows_) else []
            gap = ROW_GAP if any(c.get("id") in targets for c in nxt) else 14  # room for connectors only where they run
            y += h + gap
        y += -gap + 18
        zones.append(f'<rect x="{PAD}" y="{zy}" width="{W - 2 * PAD}" height="{y - zy}" rx="14" class="zone"/>')
        labels.append(f'<text x="{PAD + 14}" y="{zy + 22}" class="l">{escape(zone["label"].upper())}</text>')
        label_end[zi] = (zy + 34, PAD + 14 + 8.4 * len(zone["label"]))  # first-row top, and where the zone title ends
        if zone.get("then") and zi < len(spec["zones"]) - 1:
            zone_flow.append((y, zone["then"]))
        y += ZONE_GAP
    H = y - ZONE_GAP + 22
    edges = []
    for y0, label in zone_flow:  # a flow from one zone into the whole next zone
        edges.append(f'<line x1="{W / 2}" y1="{y0 + 1}" x2="{W / 2}" y2="{y0 + ZONE_GAP - 3}" class="flow" marker-end="url(#a)"/>')
        edges.append(f'<text x="{W / 2 + 10}" y="{y0 + 19}" class="e">{escape(label)}</text>')
    # ports: spread the edges that leave a card's bottom (or enter its top) across its middle
    outs, ins = defaultdict(list), defaultdict(list)
    for e in spec.get("edges", []):
        s, d = boxes[e["from"]], boxes[e["to"]]
        if d[1] > s[1] + s[3]:
            outs[e["from"]].append(e)
            ins[e["to"]].append(e)

    def port(box, k, n):
        x, _, w, _ = box
        return x + w / 2 + (k - (n - 1) / 2) * min(26, w / (n + 1))
    gap_use = defaultdict(int)  # staggers horizontal runs that share a gap
    for e in spec.get("edges", []):
        s, d = boxes[e["from"]], boxes[e["to"]]
        lab = escape(e.get("label", ""))
        if d[1] > s[1] + s[3]:  # downwards: out of the bottom, across in the gap above the target row, into the top
            sx = port(s, sorted(outs[e["from"]], key=lambda q: boxes[q["to"]][0]).index(e), len(outs[e["from"]]))
            dx = port(d, sorted(ins[e["to"]], key=lambda q: boxes[q["from"]][0]).index(e), len(ins[e["to"]]))
            first_row, title_end = label_end.get(zone_of[e["to"]][0], (None, 0))
            if d[1] == first_row and dx < title_end + 14:  # do not cut through the zone's title
                dx = min(title_end + 14, d[0] + d[2] - 20)
            sy, dy = s[1] + s[3], d[1] - 3
            if abs(sx - dx) > 3:
                cross = zone_of[e["from"]][0] != zone_of[e["to"]][0]
                gap_mid = zone_of[e["to"]][1] - ZONE_GAP / 2 if cross else d[1] - ROW_GAP / 2  # ROW_GAP: rows with incoming edges
                k = gap_use[gap_mid]
                gap_use[gap_mid] += 1
                hy = gap_mid + (k - 0.5) * 7 if k else gap_mid - 3
                path = f"M{sx:.1f},{sy} V{hy:.1f} H{dx:.1f} V{dy}"
            else:
                path = f"M{sx:.1f},{sy} V{dy}"
            edges.append(f'<path d="{path}" class="flow" fill="none" marker-end="url(#a)"/>')
            if lab:  # at the source end, beside the first vertical run
                edges.append(f'<text x="{sx + 7:.1f}" y="{sy + 15}" class="e">{lab}</text>')
        elif abs(d[1] - s[1]) < 2:  # same row: side to side, unlabelled (the gap is narrow)
            right = d[0] > s[0]
            sx, dx = (s[0] + s[2] + 2, d[0] - 3) if right else (s[0] - 2, d[0] + d[2] + 3)
            yy = s[1] + min(s[3], d[3]) / 2
            edges.append(f'<path d="M{sx:.1f},{yy:.1f} H{dx:.1f}" class="flow" fill="none" marker-end="url(#a)"/>')
        else:  # upwards: a dashed loop up the left or right margin
            side = e.get("side", "left")
            mx = PAD + 6 if side == "left" else W - PAD - 6
            sx = s[0] - 2 if side == "left" else s[0] + s[2] + 2
            dx = d[0] - 3 if side == "left" else d[0] + d[2] + 3
            sy, dy = s[1] + s[3] / 2, d[1] + d[3] / 2
            edges.append(f'<path d="M{sx:.1f},{sy:.1f} H{mx} V{dy:.1f} H{dx:.1f}" class="flow loop" fill="none" marker-end="url(#a)"/>')
            if lab:
                ty, tx = (sy + dy) / 2, mx + (-7 if side == "left" else 7)
                edges.append(f'<text x="{tx}" y="{ty:.1f}" class="e" text-anchor="middle" '
                             f'transform="rotate({-90 if side == "left" else 90} {tx} {ty:.1f})">{lab}</text>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
  <title id="t">{escape(spec["title"])}</title>
  <desc id="d">{escape(spec["desc"])}</desc>
  <defs><marker id="a" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="{OLIVE}"/></marker></defs>
  <style>
    text {{ font-family: "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif; fill: {INK}; }}
    .t {{ fill: {FOREST}; font-size: 19px; font-weight: 700; }}
    .s {{ fill: {INK2}; font-size: 13.5px; }}
    .l {{ fill: {OLIVE}; font-size: 12px; font-weight: 700; letter-spacing: .06em; paint-order: stroke; stroke: {ZONE}; stroke-width: 6px; }}
    .b {{ font-size: 15px; font-weight: 650; fill: {FOREST}; }}
    .x {{ font-size: 13.5px; }}
    .n {{ font-size: 12.5px; fill: {INK2}; }}
    .e {{ font-size: 12px; fill: {OLIVE}; font-weight: 600; paint-order: stroke; stroke: {PAGE}; stroke-width: 4px; }}
    .m {{ font-family: "SF Mono", Menlo, Consolas, monospace; font-size: 12px; fill: {FERN}; }}
    .card {{ fill: {SURF}; stroke: {LINE}; stroke-width: 1.2; }}
    .hl {{ stroke: {FERN}; stroke-width: 1.6; }}
    .zone {{ fill: {ZONE}; stroke: {LINE}; }}
    .flow {{ stroke: {OLIVE}; stroke-width: 1.6; }}
    .loop {{ stroke-dasharray: 5 4; }}
  </style>
  <rect x="0" y="0" width="{W}" height="{H}" rx="16" fill="{PAGE}"/>
'''
    body = head_txt + zones + edges + cards + labels  # edges beneath cards; zone labels on top, with a halo
    return svg + "\n".join("  " + b for b in body) + "\n</svg>\n"


SYSTEM = {
    "title": "way2bay: one data contract, three ways in",
    "subtitle": "Open data becomes one checked contract; people, agents and scripts all read the same thing",
    "desc": "Open data is fetched, joined and checked into one data contract, every value sourced and dated. People use it "
            "through the map; agents through a tool server (MCP) with 17 read-only tools; scripts through a data API. In the "
            "Lab, an agent under test answers tasks the evaluator agent writes; the evaluation checks every answer and traces "
            "every call; the analysis finds patterns and data gaps; a steward fixes gaps and re-measures.",
    "zones": [
        {"label": "Data",
         "rows": [{"cards": [{"id": "open", "title": "Open data", "accent": "olive", "lines": ["census, city and map data", "transit timetables", "ground hazards, filings"]},
                             {"id": "build", "title": "Build and check", "accent": "olive", "lines": ["fetch, join, test", "rail network from timetables", "every value sourced, dated"]}]},
                  {"cards": [{"id": "contract", "title": "One data contract", "lines": ["places, neighborhoods, stations, companies", "13.5k places · 79 stations · 169 rail links", "a guide for agents: what every field means"]}]}]},
        {"label": "Three ways in",
         "rows": [{"cards": [{"id": "map", "title": "Map", "lines": ["for people", "lenses · tours", "the Bay as a graph"]},
                             {"id": "mcp", "title": "Tool server", "highlight": True, "lines": ["for agents (MCP)", "17 read-only tools", "web file or local"]},
                             {"id": "api", "title": "Data API", "lines": ["for scripts", "tools over HTTP", "SQL over tables"]}]}]},
        {"label": "Lab",
         "rows": [{"cards": [{"id": "any", "title": "Any agent", "lines": ["Claude, Cursor,", "your own"]},
                             {"id": "test", "title": "Agent under test", "lines": ["one model,", "several setups"]},
                             {"id": "evaluator", "title": "Evaluator agent", "lines": ["writes tasks, personas;", "judges; reads traces"]}]},
                  {"cards": [{"id": "eval", "title": "Evaluation", "lines": ["checks every answer", "traces every call"]},
                             {"id": "analysis", "title": "Analysis", "lines": ["intervals, repeats", "patterns, gaps"]},
                             {"id": "steward", "title": "Steward", "accent": "olive", "lines": ["fixes a data gap,", "re-measures"]}]}]},
    ],
    "edges": [
        {"from": "open", "to": "build"}, {"from": "build", "to": "contract", "label": "publish"},
        {"from": "contract", "to": "map"}, {"from": "contract", "to": "mcp"}, {"from": "contract", "to": "api"},
        {"from": "mcp", "to": "any"}, {"from": "mcp", "to": "test"}, {"from": "mcp", "to": "evaluator"},
        {"from": "test", "to": "eval", "label": "answers"}, {"from": "evaluator", "to": "eval", "label": "tasks"},
        {"from": "eval", "to": "analysis"}, {"from": "analysis", "to": "steward"},
        {"from": "steward", "to": "build", "label": "better data", "side": "right"},
    ],
}

LOCAL = {
    "title": "way2bay on your own machine",
    "subtitle": "One local, read-only server runs the whole stack; the website is its static copy",
    "desc": "People open the map and the Lab in a browser; agents connect to the tool server over MCP; scripts call the data "
            "API. One local server serves all three. The tool server and the data API run the same tool logic, which reads the "
            "same data contract the map reads.",
    "zones": [
        {"label": "Who connects",
         "rows": [{"cards": [{"id": "people", "title": "People", "lines": ["a browser"]},
                             {"id": "agents", "title": "Agents", "lines": ["any MCP client", "and our evals"]},
                             {"id": "scripts", "title": "Scripts", "lines": ["plain HTTP"]}]}]},
        {"label": "One local server",
         "rows": [{"cards": [{"id": "pages", "title": "Map and Lab", "lines": ["the pages", "people use"]},
                             {"id": "mcp", "title": "Tool server", "highlight": True, "lines": ["MCP over HTTP", "17 tools"]},
                             {"id": "api", "title": "Data API", "lines": ["tools as JSON", "over HTTP"]}]},
                  {"cards": [{"id": "data", "title": "Data contract", "lines": ["tables and layers", "a guide for agents"]},
                             {"id": "logic", "title": "Tool logic", "lines": ["lookups · SQL · planner", "graph · discovery", "~the same logic as the web file"]}]}]},
    ],
    "edges": [
        {"from": "people", "to": "pages"}, {"from": "agents", "to": "mcp"}, {"from": "scripts", "to": "api"},
        {"from": "pages", "to": "data", "label": "reads"}, {"from": "mcp", "to": "logic", "label": "calls"}, {"from": "api", "to": "logic"},
        {"from": "logic", "to": "data"},
    ],
}

DISCOVERY = {
    "title": "C08 · Retrieval or discovery?",
    "subtitle": "A person with a curiosity; five setups that hand more of the work to symbols",
    "desc": "The persona designer agent writes people with a curiosity and three requests; a deterministic compiler turns them into "
            "checkable tasks. The baygeo agent answers each task in five arms that differ only in how much of the work is handed to "
            "a symbolic engine: none (memory), a lookup (search box), one hop at a time (graph tools), a whole program (discover), "
            "or programs inside a hypothesize-test-revise loop. A deterministic checker grades every pick, an LLM judge rates "
            "curiosity, fit, surprise and explanation blind in both orders, and the traces show the programs.",
    "zones": [
        {"label": "Who asks", "then": "25 tasks",
         "rows": [{"cards": [{"id": "designer", "title": "Persona designer (evaluator agent)", "accent": "olive",
                              "lines": ["home · weekly trips · tastes · walk and ride limits", "a curiosity: a gap in what they know (Loewenstein)", "requests: way home · outing · meet a friend", "~grounds each persona with the same MCP tools"]}]},
                  {"cards": [{"id": "compiler", "title": "Compiler (deterministic)", "accent": "olive",
                              "lines": ["stations the request allows: route or reach", "known: their kinds within 10 min of home", "lookup: what a search box returns for the request", "kept only if a reference program passes"]}]}]},
        {"label": "Five arms · more of the work handed to symbols →", "then": "every pick, graded",
         "rows": [{"cards": [{"title": "1 · Memory", "accent": "lichen", "lines": ["parametric only", "no tools"]},
                             {"title": "2 · Search", "accent": "lichen", "lines": ["a search box", "symbols: a lookup"]}]},
                  {"cards": [{"title": "3 · Graph tools", "lines": ["walk the graph", "symbols: one hop"]},
                             {"title": "4 · Program", "lines": ["write a program", "symbols: the search"]},
                             {"title": "5 · Program loop", "accent": "forest", "highlight": True, "lines": ["hypothesize → run", "compare → revise"]}]}]},
        {"label": "How it is graded",
         "rows": [{"cards": [{"id": "checker", "title": "Checker", "lines": ["real · fits · known?", "search result?", "→ discovered", "unexpected vs 1+2"]},
                             {"id": "judge", "title": "Judge (LLM)", "lines": ["curiosity · fit", "surprise · reasons", "blind, both orders", "~uncalibrated"]},
                             {"id": "traces", "title": "Traces", "lines": ["programs, steps", "errors, repairs", "trace analyst agent", "cost · tokens"]}]}]},
    ],
    "edges": [{"from": "designer", "to": "compiler", "label": "personas"}],
}

SETUPS = {
    "title": "How each setup splits the work",
    "subtitle": "Same person, request and model; what changes is who carries the request: the model, or the symbols",
    "desc": "Memory: the model recalls places and checks them in its head. Search box: the model guesses where to look and what "
            "words to use, the box matches words near one place, the model checks each result. Graph tools: the model walks "
            "the graph one hop at a time and keeps the frontier in mind. Graph program: the model writes the whole request as a "
            "program, the engine returns every place that meets it with its path, the model chooses and refines. Program "
            "loop: the model states hypotheses about the curiosity, tests each as a program, compares, then chooses.",
    "zones": [
        {"label": "1 · Memory",
         "rows": [{"cards": [{"id": "m1", "title": "Model recalls", "accent": "lichen", "lines": ["places it remembers", "checks the limits", "in its head"]},
                             {"id": "m2", "title": "No tools", "accent": "lichen", "lines": ["nothing to check", "against"]},
                             {"id": "m3", "title": "Comes back", "accent": "lichen", "lines": ["famous or invented;", "often runs out of tokens"]}]}]},
        {"label": "2 · Search box: retrieval",
         "rows": [{"cards": [{"id": "s1", "title": "Model guesses", "accent": "olive", "lines": ["where to look", "which words"]},
                             {"id": "s2", "title": "Search box", "accent": "olive", "lines": ["words near one place", "ranked by fame"]},
                             {"id": "s3", "title": "Model checks", "accent": "olive", "lines": ["each result, in its head", "↺ next guess"]}]}]},
        {"label": "3 · Graph tools: one hop at a time",
         "rows": [{"cards": [{"id": "g1", "title": "Model picks", "lines": ["the next node", "and relation"]},
                             {"id": "g2", "title": "Graph", "lines": ["one hop: route,", "reach, neighbors"]},
                             {"id": "g3", "title": "Model keeps", "lines": ["the frontier in mind", "↺ until out of calls"]}]}]},
        {"label": "4 · Graph program: the whole search",
         "rows": [{"cards": [{"id": "p1", "title": "Model writes", "highlight": True, "lines": ["where · what", "minus known, famous", "spread"]},
                             {"id": "p2", "title": "Engine runs", "highlight": True, "lines": ["every place that fits", "with its path;", "typed errors"]},
                             {"id": "p3", "title": "Model chooses", "highlight": True, "lines": ["from a valid, new set", "↺ refines the program"]}]}]},
        {"label": "5 · Program loop: hypotheses",
         "rows": [{"cards": [{"id": "l1", "title": "Model hypothesizes", "accent": "forest", "lines": ["2-3 ideas about", "the curiosity"]},
                             {"id": "l2", "title": "Engine tests", "accent": "forest", "lines": ["one program", "per idea"]},
                             {"id": "l3", "title": "Model compares", "accent": "forest", "lines": ["keeps the best idea", "↺ then chooses"]}]}]},
    ],
    "edges": [{"from": a, "to": b} for a, b in (("m1", "m2"), ("m2", "m3"), ("s1", "s2"), ("s2", "s3"), ("g1", "g2"), ("g2", "g3"),
                                                 ("p1", "p2"), ("p2", "p3"), ("l1", "l2"), ("l2", "l3"))],
}


LAB_LOOP = {
    "title": "The Lab: tasks, runs, evaluation, improvement",
    "subtitle": "Every step is a module or an agent; every result is traced; development agents close the loop",
    "desc": "Writer agents turn personas into realistic tasks and code checks every fact; an auditor rates realism and "
            "coverage and gates the bench. Registered experiments run the missing cells within a budget. Agents answer "
            "through the tool server and every step is traced. Checkers score answers, code and a blind judge score the "
            "process, and the shared metrics build one scoreboard. Traces feed the explorer and shareable datasets; "
            "development agents read the results and improve the tasks, the harness, the evals and the reports.",
    "zones": [
        {"label": "Tasks",
         "rows": [{"cards": [{"id": "persona", "title": "Personas", "accent": "olive", "lines": ["written by an agent", "home, week, tastes, limits"]},
                             {"id": "writers", "title": "Writer agents", "lines": ["a profile in prose", "a request in their words"]},
                             {"id": "codecheck", "title": "Code checks", "lines": ["every fact kept", "gold from the data"]}]},
                  {"cards": [{"id": "audit", "title": "Task audit and gate", "highlight": True, "lines": ["need, voice, clarity, value · coverage of task dimensions"]}]}]},
        {"label": "Runs",
         "rows": [{"cards": [{"id": "plan", "title": "Experiment registry", "lines": ["question, hypothesis", "sources, caps, gates"]},
                             {"id": "agents", "title": "Agents under test", "lines": ["one model, many setups", "tools through MCP"]},
                             {"id": "traces", "title": "Traces", "accent": "olive", "lines": ["every call: tokens, cost,", "reasoning, tool output"]}]}]},
        {"label": "Evaluation",
         "rows": [{"cards": [{"id": "checkers", "title": "Outcome", "lines": ["checkers per family", "pass, pass^k, cost per pass"]},
                             {"id": "process", "title": "Process", "lines": ["grounding, recovery (code)", "reasoning (blind judge)"]}]},
                  {"cards": [{"id": "score", "title": "Scoreboard", "lines": ["one definition per metric · every family, setup and model"]}]}]},
        {"label": "Use and improve",
         "rows": [{"cards": [{"title": "Explorer and health", "lines": ["from the traces:", "any item, step by step"]},
                             {"title": "Datasets", "accent": "olive", "lines": ["tasks and trajectories,", "dev / test, ready to share"]},
                             {"id": "devagents", "title": "Development agents", "highlight": True, "lines": ["tasks, harness, evals,", "experiments, reports"]}]}]},
    ],
    "edges": [
        {"from": "persona", "to": "writers"}, {"from": "writers", "to": "codecheck"}, {"from": "codecheck", "to": "audit"},
        {"from": "audit", "to": "plan", "label": "passes"}, {"from": "plan", "to": "agents"}, {"from": "agents", "to": "traces"},
        {"from": "traces", "to": "checkers"}, {"from": "traces", "to": "process"},
        {"from": "checkers", "to": "score"}, {"from": "process", "to": "score"},
        {"from": "score", "to": "devagents"},
        {"from": "devagents", "to": "audit", "label": "better tasks", "side": "right"},
    ],
}

def main():
    here = Path(__file__).resolve().parent
    for name, spec in (("system", SYSTEM), ("local_stack", LOCAL), ("discovery_study", DISCOVERY), ("discovery_setups", SETUPS), ("lab_loop", LAB_LOOP)):
        (here / f"{name}.svg").write_text(render(spec))
        print(f"wrote docs/{name}.svg")


if __name__ == "__main__":
    main()
