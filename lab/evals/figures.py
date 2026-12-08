"""README figures, generated from the results and traces (never drawn by hand): docs/figures/*.svg.

    .venv/bin/python lab/evals/figures.py      (make figures)

Figures are narrow (640 px) with large type so they read on a phone; each embeds its own light surface so it reads on
GitHub in light and dark mode. Data colours are the Lab's validated set (s1 blue, s2 orange, s3 teal; checked with the
dataviz validator for colour-vision deficiency, light and dark); "from memory" is a neutral gray baseline.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
OUT = ROOT / "docs" / "figures"
sys.path.insert(0, str(LAB))

INK, INK2, LINE, PAGE, SURF, FOREST, OLIVE = "#2b2f28", "#5d6557", "#dcdccf", "#ffffff", "#fbfaf6", "#1d4a32", "#666c3a"
GRAY, S1, S2, S3 = "#9aa094", "#3567b0", "#c2602a", "#0f8f76"
FONT = 'font-family="Avenir Next, Avenir, Segoe UI, system-ui, sans-serif"'
W = 640


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def frame(h, title, subtitle, body, note=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="{esc(title)}">'
            f'<rect width="{W}" height="{h}" rx="14" fill="{PAGE}"/>'
            f'<text x="24" y="36" {FONT} font-size="19" font-weight="600" fill="{FOREST}">{esc(title)}</text>'
            f'<text x="24" y="60" {FONT} font-size="14" fill="{INK2}">{esc(subtitle)}</text>{body}'
            + (f'<text x="24" y="{h - 14}" {FONT} font-size="12" fill="{INK2}">{esc(note)}</text>' if note else "") + "</svg>")


def legend(items, x, y):
    out, cx = "", x
    for label, color, dash in items:
        out += (f'<rect x="{cx}" y="{y - 10}" width="14" height="14" rx="3" fill="{color}"/>' if not dash else
                f'<line x1="{cx}" y1="{y - 3}" x2="{cx + 18}" y2="{y - 3}" stroke="{color}" stroke-width="3" stroke-dasharray="5 3"/>')
        out += f'<text x="{cx + 20}" y="{y + 2}" {FONT} font-size="13.5" fill="{INK}">{esc(label)}</text>'
        cx += 36 + 8 * len(label)
    return out


# ------------------------------------------------------------------ data
def life_rows():
    from evals.verify import check
    items = {}
    for f in ("baygeobench_life_candidates.json", "baygeobench_life_next_candidates.json"):
        for i in json.loads((LAB / "data" / f).read_text())["items"]:
            items[i["id"]] = i
    flags = {f["id"] for f in json.loads((LAB / "data" / "baygeobench_life_flags.json").read_text())["flags"] if f["kind"] == "excluded"}
    runs = defaultdict(dict)
    for f in sorted((LAB / "results").glob("openrouter__*__*@life.jsonl")):
        _, model, label = f.stem.split("__")
        arm = label.split("@")[0]
        if "~r" in arm:
            continue
        for l in f.read_text().splitlines():
            if not l.strip():
                continue
            r = json.loads(l)
            if r["id"] not in items or r["id"] in flags or r.get("stop") == "error":
                continue
            if r.get("answer") is not None:
                r["correct"] = check(items[r["id"]], r["answer"])[0]
            runs[(model, arm)][r["id"]] = r
    return items, runs


CAPS = {"Plan": ["explore", "living", "experience", "opportunities", "culture"], "Decide": ["routine", "personal"],
        "Remember": ["memory"], "Traverse": ["graph"], "Decline": ["abstain"]}


def cap_rate(rows, fams):
    v = [r["correct"] for r in rows.values() if r["skill"] in fams]
    return (sum(v) / len(v), len(v)) if v else (None, 0)


# ------------------------------------------------------------------ figure 1: capabilities (best model)
def fig_capabilities(items, runs, model="qwen_qwen4-35b-a3b"):
    v01 = json.loads((LAB / "results" / "analysis.json").read_text())["runs"]
    ret = {r["arm"]: r.get("acc_v011") for r in v01 if model.replace("_", "/", 1) in r["model"] and r["arm"] in ("closed", "bespoke")}
    arms = [("from memory", "closed", GRAY), ("map tools", "analyst", S1), ("+ solver", "solver", S2), ("+ graph tools", "graph", S3)]
    caps = ["Retrieve", "Plan", "Decide", "Remember", "Traverse"]
    vals = {}
    for c in caps:
        for name, arm, _ in arms:
            if c == "Retrieve":
                vals[(c, arm)] = (ret.get("closed") if arm == "closed" else ret.get("bespoke") if arm == "analyst" else None, 147)
            else:
                vals[(c, arm)] = cap_rate(runs.get((model, arm), {}), CAPS[c])
    top, rowh, x0, x1 = 96, 74, 150, W - 60
    body = legend([(n, c, False) for n, _, c in arms], 24, 86)
    for i, c in enumerate(caps):
        y = top + i * rowh + 14
        body += f'<text x="24" y="{y + 22}" {FONT} font-size="15" font-weight="600" fill="{INK}">{c}</text>'
        for j, (name, arm, color) in enumerate(arms):
            v, n = vals[(c, arm)]
            by = y + j * 14
            if v is None:
                continue
            body += f'<rect x="{x0}" y="{by}" width="{max(2, (x1 - x0) * v):.1f}" height="11" rx="3" fill="{color}"/>'
            body += f'<text x="{x0 + (x1 - x0) * v + 6:.1f}" y="{by + 10}" {FONT} font-size="12" fill="{INK}">{v:.0%}</text>'
    h = top + len(caps) * rowh + 34
    for t in (0, .5, 1):
        body += f'<line x1="{x0 + (x1 - x0) * t}" y1="{top + 6}" x2="{x0 + (x1 - x0) * t}" y2="{h - 34}" stroke="{LINE}" stroke-width="1"/>'
    return frame(h, "What the map gives an agent (Qwen 4 35B)", "Share of tasks passed, by capability and by what the agent was given",
                 body, "Retrieve: 147 look-ups (v0.1.1). Others: life tasks, every check must pass. Missing bar = arm not run on that family.")


# ------------------------------------------------------------------ figure 2: size ladder (planning)
def fig_ladder(items, runs):
    models = [("lfm-3 1.7B", "liquid_lfm-3-1.7b"), ("ministral 3B", "mistralai_ministral-3b-2512"), ("qwen 3.5 9B", "qwen_qwen3.5-9b"),
              ("nemotron 3.5", "nvidia_nemotron-3.5-lightning"), ("qwen 4 35B-A3B", "qwen_qwen4-35b-a3b")]
    arms = [("from memory", "closed", GRAY), ("map tools", "analyst", S1), ("+ solver", "solver", S2)]
    top, x0, x1, rowh = 96, 170, W - 60, 56
    body = legend([(n, c, False) for n, _, c in arms], 24, 86)
    for i, (label, m) in enumerate(models):
        y = top + i * rowh + 22
        body += f'<text x="24" y="{y + 5}" {FONT} font-size="14.5" fill="{INK}">{label}</text>'
        body += f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{LINE}" stroke-width="1"/>'
        pts = []
        for name, arm, color in arms:
            v, n = cap_rate(runs.get((m, arm), {}), CAPS["Plan"])
            if v is not None and n:
                pts.append((v, color, n))
        for v, color, n in pts:
            body += f'<circle cx="{x0 + (x1 - x0) * v:.1f}" cy="{y}" r="7" fill="{color}" stroke="{PAGE}" stroke-width="2"/>'
        best = max(pts, key=lambda p: p[0]) if pts else None
        if best:
            body += f'<text x="{x0 + (x1 - x0) * best[0] + 12:.1f}" y="{y + 5}" {FONT} font-size="12.5" fill="{INK}">{best[0]:.0%}</text>'
    h = top + len(models) * rowh + 44
    for t, lab in ((0, "0%"), (.5, "50%"), (1, "100%")):
        body += f'<text x="{x0 + (x1 - x0) * t - 10}" y="{h - 30}" {FONT} font-size="12" fill="{INK2}">{lab}</text>'
    return frame(h, "Planning grows with model size; the solver lifts every model", "Pass rate on planning tasks (walks, essentials, weekends, companies, culture)",
                 body, "Label = best arm. From memory, no model passes any planning task.")


# ------------------------------------------------------------------ figure 3: efficiency (v0.1, memory -> tools)
def fig_efficiency():
    v01 = json.loads((LAB / "results" / "analysis.json").read_text())["runs"]
    models = [("Qwen 4 35B", "qwen4-35b"), ("Nemotron 3.5", "nemotron-3.5"), ("Inkling 2 Mini", "inkling-2-mini")]
    rows = []
    for label, key in models:
        c = next((r for r in v01 if key in r["model"] and r["arm"] == "closed"), None)
        b = next((r for r in v01 if key in r["model"] and r["arm"] == "bespoke"), None)
        if c and b:
            rows.append((label, c["mean_tokens"][1], b["mean_tokens"][1], c["cost_per_correct"] * 1000, b["cost_per_correct"] * 1000))
    top, x0, x1 = 100, 170, W - 70
    body = legend([("from memory", GRAY, False), ("with map tools", S1, False)], 24, 86)
    for panel, (title, i_c, i_b, unit) in enumerate([("Output tokens per question", 1, 2, ""), ("Cost per 1,000 correct answers (USD)", 3, 4, "$")]):
        y0 = top + panel * 170
        body += f'<text x="24" y="{y0 + 14}" {FONT} font-size="14.5" font-weight="600" fill="{INK}">{title}</text>'
        mx = max(max(r[i_c], r[i_b]) for r in rows) * 1.1
        for k, r in enumerate(rows):
            y = y0 + 44 + k * 38
            a, b = r[i_c], r[i_b]
            xa, xb = x0 + (x1 - x0) * a / mx, x0 + (x1 - x0) * b / mx
            body += f'<text x="24" y="{y + 5}" {FONT} font-size="13.5" fill="{INK}">{r[0]}</text>'
            body += f'<line x1="{xb:.1f}" y1="{y}" x2="{xa:.1f}" y2="{y}" stroke="{LINE}" stroke-width="3"/>'
            body += f'<circle cx="{xa:.1f}" cy="{y}" r="7" fill="{GRAY}"/><circle cx="{xb:.1f}" cy="{y}" r="7" fill="{S1}"/>'
            fa = f"{unit}{a:,.2f}" if unit else f"{a:,.0f}"
            fb = f"{unit}{b:,.2f}" if unit else f"{b:,.0f}"
            body += f'<text x="{xa + 11:.1f}" y="{y + 5}" {FONT} font-size="12" fill="{INK2}">{fa}</text>'
            body += f'<text x="{xb - 11:.1f}" y="{y + 5}" text-anchor="end" {FONT} font-size="12" fill="{INK}">{fb}</text>'
    h = top + 2 * 170 + 10
    return frame(h, "Grounding is also cheaper", "Look-ups (v0.1, 148 items): from memory vs with the 8 map tools over MCP",
                 body, "Tokens are mostly reasoning. Tools cut them 5-6× and cost per correct answer 3-5×.")


# ------------------------------------------------------------------ figure 4: behaviour from the traces
def fig_behaviour(items, runs):
    from evals.verify import abstained
    models = [("qwen 4 35B", "qwen_qwen4-35b-a3b"), ("nemotron 3.5", "nvidia_nemotron-3.5-lightning"), ("qwen 3.5 9B", "qwen_qwen3.5-9b"),
              ("lfm-3 1.7B", "liquid_lfm-3-1.7b"), ("ministral 3B", "mistralai_ministral-3b-2512")]
    cats = [("passed", S3), ("wrong plan (a check failed)", S2), ("ran out of calls exploring", S1), ("declined a solvable task", "#7b8275"),
            ("no parseable answer", "#b9bdb2")]
    top, x0, x1, rowh = 128, 150, W - 30, 44
    body = legend([(c, col, False) for c, col in cats[:3]], 24, 86) + legend([(c, col, False) for c, col in cats[3:]], 24, 108)
    for i, (label, m) in enumerate(models):
        cnt = Counter()
        for arm in ("analyst", "solver", "graph"):
            for r in runs.get((m, arm), {}).values():
                if items[r["id"]]["skill"] == "abstain":
                    continue
                if r["correct"]:
                    cnt["passed"] += 1
                elif r.get("stop") == "turn_limit":
                    cnt["ran out of calls exploring"] += 1
                elif r.get("answer") is not None and isinstance(r["answer"], str) and abstained(r["answer"]):
                    cnt["declined a solvable task"] += 1
                elif r.get("answer") is None:
                    cnt["no parseable answer"] += 1
                else:
                    cnt["wrong plan (a check failed)"] += 1
        n = sum(cnt.values())
        y = top + i * rowh
        body += f'<text x="24" y="{y + 16}" {FONT} font-size="14" fill="{INK}">{label}</text>'
        x = x0
        for c, col in cats:
            w = (x1 - x0) * cnt[c] / n if n else 0
            if w > 0:
                body += f'<rect x="{x:.1f}" y="{y}" width="{max(0, w - 2):.1f}" height="22" rx="3" fill="{col}"/>'
                if w > 34:
                    body += f'<text x="{x + 5:.1f}" y="{y + 16}" {FONT} font-size="12" fill="#ffffff">{cnt[c] / n:.0%}</text>'
            x += w
        body += f'<text x="{x1 + 4}" y="{y + 16}" {FONT} font-size="11" fill="{INK2}">{n}</text>'
    h = top + len(models) * rowh + 40
    return frame(h, "How tool-using runs end, by model", "Life tasks with map tools, solver or graph tools (solvable tasks only), from the traces",
                 body, "Right: tasks counted. Small models mostly run out of model calls while still exploring, not decline.")


# ------------------------------------------------------------------ figure 5: the Bay graph
def fig_graph():
    import graph as G
    nodes = json.loads((ROOT / "site" / "data" / "graph_nodes.json").read_text())["nodes"]
    edges = json.loads((ROOT / "site" / "data" / "rail_edges.json").read_text())["edges"]
    by = {n["id"]: n for n in nodes}
    import math
    lat0 = sum(n["lat"] for n in nodes) / len(nodes)
    k = math.cos(math.radians(lat0))
    xs, ys = [n["lon"] * k for n in nodes], [-n["lat"] for n in nodes]
    pad, top = 30, 90
    s = (W - 2 * pad) / (max(xs) - min(xs))
    P = lambda n: (pad + (n["lon"] * k - min(xs)) * s, top + (-n["lat"] - min(ys)) * s)  # noqa: E731
    h = int(top + (max(ys) - min(ys)) * s + 60)
    body, seen = legend([("BART ride", S1, False), ("Caltrain ride", S2, False), ("walking change", S3, True)], 24, 80), set()
    for e in edges:
        a, b = by.get(e["u"]), by.get(e["v"])
        key = tuple(sorted((e["u"], e["v"])))
        if not a or not b or key in seen:
            continue
        seen.add(key)
        (ax, ay), (bx, bb) = P(a), P(b)
        col = S3 if e["kind"] == "transfer" else S2 if e["system"] == "caltrain" else S1
        body += f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{bb:.1f}" stroke="{col}" stroke-width="2.4" stroke-linecap="round"' + (' stroke-dasharray="5 3"' if e["kind"] == "transfer" else "") + "/>"
    for n in nodes:
        x, y = P(n)
        r = min(11, 3.5 + math.sqrt(n["near"]["cafe"]) * 1.0)
        body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{S2 if n["system"] == "caltrain" else S1}" stroke="{PAGE}" stroke-width="2"/>'
    for name in ("Richmond BART", "Downtown Berkeley BART", "Montgomery Street BART", "Millbrae BART", "Palo Alto Caltrain", "San Jose Diridon Caltrain",
                 "Antioch BART", "Dublin / Pleasanton BART", "Berryessa / North San Jose BART", "Gilroy Caltrain", "Daly City BART"):
        n = next((x for x in nodes if x["name"] == name), None)
        if n:
            x, y = P(n)
            body += (f'<text x="{x + 10:.1f}" y="{y + 5:.1f}" {FONT} font-size="13" fill="{INK}" stroke="{PAGE}" stroke-width="3" paint-order="stroke">'
                     f'{esc(name.replace(" BART", "").replace(" Caltrain", ""))}</text>')
    g = G.G()
    n_near = sum(len(v) for v in g["station_near"].values())
    return frame(h, "The Bay as a graph", f"{len(nodes)} stations · {len([e for e in edges if e['kind'] == 'ride'])} timetable rides · {n_near:,} walking links",
                 body, "Node size: cafés within a 10-minute walk. Interactive: pracha.me/way2bay/site/graph/")


# ------------------------------------------------------------------ C08 discovery figures (from analyze_discovery.py / profile_personas.py)
DARMS = [("discover-memory", "memory"), ("discover-search", "search"), ("discover-graph", "graph tools"),
         ("discover-program", "program"), ("discover-loop", "program loop")]
DMODELS = [("openrouter:qwen/qwen4-35b-a3b", "Qwen 4 35B"), ("openrouter:nvidia/nemotron-3.5-lightning", "Nemotron 3.5"),
           ("openrouter:thinkingmachines/inkling-2-mini", "Inkling 2 Mini")]


def _disc():
    p = LAB / "results" / "analysis_discovery.json"
    return {(r["model"], r["arm"]): r for r in json.loads(p.read_text())["arms"]} if p.exists() else {}


def fig_discovery_status():
    A = _disc()
    cats = [("discovered", ["discovered"], S3), ("fits, but known or a search result", ["lookup", "known"], S1),
            ("real, but outside the request", ["off_request", "wrong_kind"], S2), ("not in the data, or unclear", ["invented", "ambiguous", "duplicate"], GRAY)]
    top, x0, x1, rowh, gap = 132, 168, W - 60, 27, 18
    body = legend([(c, col, False) for c, _, col in cats[:2]], 24, 88) + legend([(c, col, False) for c, _, col in cats[2:]], 24, 110)
    y = top
    for mid, mlabel in DMODELS:
        if not any((mid, a) in A for a, _ in DARMS):
            continue
        body += f'<text x="24" y="{y + 4}" {FONT} font-size="14" font-weight="600" fill="{FOREST}">{esc(mlabel)}</text>'
        y += 12
        for arm, alabel in DARMS:
            r = A.get((mid, arm))
            if not r:
                continue
            body += f'<text x="{x0 - 8}" y="{y + 15}" {FONT} font-size="13" fill="{INK}" text-anchor="end">{esc(alabel)}</text>'
            x = x0
            for _, keys, col in cats:
                share = sum(r["status_share"].get(k, 0) for k in keys)
                w = (x1 - x0) * share
                if w > 0.5:
                    body += f'<rect x="{x:.1f}" y="{y}" width="{max(0.5, w - 1.5):.1f}" height="20" rx="3" fill="{col}"><title>{esc(alabel)}: {share:.0%}</title></rect>'
                    if w > 34:
                        body += f'<text x="{x + 5:.1f}" y="{y + 14.5}" {FONT} font-size="11.5" fill="#ffffff">{share:.0%}</text>'
                x += w
            body += f'<text x="{x1 + 6}" y="{y + 15}" {FONT} font-size="12" fill="{INK2}">{r["discovered_per_task"]:.1f}</text>'
            y += rowh
        y += gap
    h = y + 30
    return frame(h, "Retrieval or discovery: what each setup returns", "Every pick, by the checker's status (share of picks); right: discovered picks per task",
                 body + f'<text x="{x1 + 6}" y="{top - 8}" {FONT} font-size="11" fill="{INK2}">disc./task</text>',
                 "25 persona tasks per bar. Discovered = fits the request, not known, not what a search for the request returns.")


def fig_discovery_judge():
    A = _disc()
    dims = [("curiosity", S1), ("surprise", S3), ("fit", S2)]
    top, x0, x1, rowh = 128, 168, W - 40, 24
    X = lambda v: x0 + (x1 - x0) * (v - 1) / 4  # noqa: E731
    body = legend([(d, c, False) for d, c in dims], 24, 88)
    for v in range(1, 6):
        body += f'<line x1="{X(v):.1f}" y1="{top - 14}" x2="{X(v):.1f}" y2="{top + 3 * (5 * rowh + 30)}" stroke="{LINE}"/>'
        body += f'<text x="{X(v):.1f}" y="{top - 18}" {FONT} font-size="11.5" fill="{INK2}" text-anchor="middle">{v}</text>'
    y = top
    for mid, mlabel in DMODELS:
        if not any((mid, a) in A and A[(mid, a)].get("judge_n") for a, _ in DARMS):
            continue
        body += f'<text x="24" y="{y + 4}" {FONT} font-size="14" font-weight="600" fill="{FOREST}">{esc(mlabel)}</text>'
        y += 12
        for arm, alabel in DARMS:
            r = A.get((mid, arm))
            if not r or not r.get("judge_n"):
                continue
            body += f'<text x="{x0 - 8}" y="{y + 12}" {FONT} font-size="13" fill="{INK}" text-anchor="end">{esc(alabel)}</text>'
            body += f'<line x1="{x0}" y1="{y + 8}" x2="{x1}" y2="{y + 8}" stroke="{LINE}" stroke-dasharray="2 3"/>'
            for d, col in dims:
                v = r["judge"][d]
                body += f'<circle cx="{X(v):.1f}" cy="{y + 8}" r="5.5" fill="{col}" stroke="{PAGE}" stroke-width="1.5"><title>{esc(alabel)} {d}: {v}</title></circle>'
            y += rowh
        y += 22
    h = y + 30
    return frame(h, "What the judge saw (uncalibrated)", "LLM judge, blind, both orders: mean 1-5 per arm",
                 body, "Judge: DeepSeek V4.1 Flash, a different family from every agent. Not checked against people yet.")


def fig_personas():
    import math
    prof = json.loads((LAB / "results" / "persona_profile.json").read_text())["personas"]
    nodes = json.loads((ROOT / "site" / "data" / "graph_nodes.json").read_text())["nodes"]
    edges = json.loads((ROOT / "site" / "data" / "rail_edges.json").read_text())["edges"]
    by = {n["id"]: n for n in nodes}
    pts = [(p["lon"], p["lat"]) for p in prof] + [(w["lon"], w["lat"]) for p in prof for w in p["weekly"] if w.get("lon")]
    lat0 = sum(y for _, y in pts) / len(pts)
    k = math.cos(math.radians(lat0))
    m = 0.04  # degrees of margin around the personas' stations
    xs, ys = [(x - m) * k for x, _ in pts] + [(x + m) * k for x, _ in pts], [-(y + m) for _, y in pts] + [-(y - m) for _, y in pts]
    pad, top = 30, 100
    s = min((W - 2 * pad) / (max(xs) - min(xs)), 720 / (max(ys) - min(ys)))
    P = lambda lon, lat: (pad + (lon * k - min(xs)) * s, top + (-lat - min(ys)) * s)  # noqa: E731
    h = int(top + (max(ys) - min(ys)) * s + 50)
    body = (f'<defs><clipPath id="pm"><rect x="{pad - 10}" y="{top - 10}" width="{W - 2 * pad + 20}" height="{h - top - 40}" rx="10"/></clipPath></defs>'
            + legend([("home", S3, False), ("weekly trip", S2, False), ("BART / Caltrain", "#c9cbbf", False)], 24, 86) + '<g clip-path="url(#pm)">')
    seen = set()
    for e in edges:
        a, b = by.get(e["u"]), by.get(e["v"])
        key = tuple(sorted((e["u"], e["v"])))
        if a and b and key not in seen:
            seen.add(key)
            (ax, ay), (bx, bb) = P(a["lon"], a["lat"]), P(b["lon"], b["lat"])
            body += f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{bb:.1f}" stroke="#c9cbbf" stroke-width="2.2" stroke-linecap="round"/>'
    for p in prof:
        hx, hy = P(p["lon"], p["lat"])
        for w in p["weekly"]:
            if w.get("lon"):
                wx, wy = P(w["lon"], w["lat"])
                body += f'<line x1="{hx:.1f}" y1="{hy:.1f}" x2="{wx:.1f}" y2="{wy:.1f}" stroke="{S2}" stroke-width="1.4" stroke-dasharray="4 3" opacity=".8"/>'
                body += f'<circle cx="{wx:.1f}" cy="{wy:.1f}" r="4.5" fill="{S2}" stroke="{PAGE}" stroke-width="1.5"/>'
    placed = []
    for p in prof:
        hx, hy = P(p["lon"], p["lat"])
        body += f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="7" fill="{S3}" stroke="{PAGE}" stroke-width="2"><title>{esc(p["id"] + ": " + p["curiosity"])}</title></circle>'
        dx, dy = 10, 5
        for (px, py) in placed:  # nudge a label that would sit on another
            if abs(px - (hx + dx)) < 26 and abs(py - (hy + dy)) < 14:
                dx, dy = -30, dy + 2
        placed.append((hx + dx, hy + dy))
        body += (f'<text x="{hx + dx:.1f}" y="{hy + dy:.1f}" {FONT} font-size="14" font-weight="600" fill="{INK}" stroke="{PAGE}" stroke-width="3" '
                 f'paint-order="stroke">{esc(p["id"])}</text>')
    body += "</g>"
    regions = Counter(p["region"] for p in prof)
    return frame(h, "Who asks: the personas", f"{len(prof)} personas · " + " · ".join(f"{r} {n}" for r, n in regions.items()),
                 body, "Written by the persona designer agent (p0 from the owner's brief). Dashed: home to weekly trip.")


# the five discovery arms, in ladder order; validated categorical palette (dataviz validate_palette.js, light, on #ffffff: all checks pass)
ARMCOL = {"discover-memory": "#3567b0", "discover-search": "#c2602a", "discover-graph": "#0f8f76", "discover-program": "#b8890f",
          "discover-loop": "#b8588c"}
ARMNAME = dict(DARMS)
JUDGE = "anthropic/claude-haiku-5.5"


def _disc_json():
    return json.loads((LAB / "results" / "analysis_discovery.json").read_text())


def _panels(models_needed):
    return [(mid, ml) for mid, ml in DMODELS if mid in models_needed]


def _judge_agreement():
    """Share of surprise scores the two judges put within 1 point of each other (same lists, same order)."""
    p = LAB / "results" / "judge_discovery.jsonl"
    rows = [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []
    sc = {}
    for j in rows:
        for arm, v in (j.get("scores") or {}).items():
            sc.setdefault((j["task"], j["agent_model"], j["pass"], arm), {})[j["judge"]] = v["surprise"]
    both = [list(v.values()) for v in sc.values() if len(v) == 2]
    return f"{sum(abs(a - b) <= 1 for a, b in both) / len(both):.0%} of {len(both)} scores" if both else "not run"


def fig_discovery_process():
    """Discovery as a process: discoverable places the agent has been shown, after each tool call."""
    D_ = _disc_json()
    prog = {tuple(k.split("|")): v for k, v in D_["progress"].items()}
    models = _panels({m for m, _ in prog})
    arms = ["discover-search", "discover-graph", "discover-program", "discover-loop"]
    K, ph, top, x0, x1 = 12, 210, 104, 64, W - 120
    body = legend([(ARMNAME[a], ARMCOL[a], False) for a in arms], 24, 86)
    y = top
    for mid, ml in models:
        vals = [prog[(mid, a)]["mean_seen"][:K + 1] for a in arms if (mid, a) in prog]
        ymax = max(4, max(max(v) for v in vals)) if vals else 4
        ymax = int(math.ceil(ymax / 5.0) * 5)
        X = lambda k: x0 + (x1 - x0) * k / K  # noqa: E731
        Y = lambda v: y + 22 + (ph - 52) * (1 - v / ymax)  # noqa: E731
        body += f'<text x="24" y="{y + 10}" {FONT} font-size="14" font-weight="600" fill="{FOREST}">{esc(ml)}</text>'
        for g in range(0, ymax + 1, max(1, ymax // 4)):
            body += f'<line x1="{x0}" y1="{Y(g):.1f}" x2="{x1}" y2="{Y(g):.1f}" stroke="{LINE}" stroke-width="1"/>'
            body += f'<text x="{x0 - 8}" y="{Y(g) + 4:.1f}" {FONT} font-size="11.5" fill="{INK2}" text-anchor="end">{g}</text>'
        for k in range(0, K + 1, 2):
            body += f'<text x="{X(k):.1f}" y="{y + ph - 12}" {FONT} font-size="11.5" fill="{INK2}" text-anchor="middle">{k}</text>'
        ends = []
        for a in arms:
            v = prog.get((mid, a))
            if not v:
                continue
            pts = " ".join(f"{X(k):.1f},{Y(val):.1f}" for k, val in enumerate(v["mean_seen"][:K + 1]))
            body += f'<polyline points="{pts}" fill="none" stroke="{ARMCOL[a]}" stroke-width="2" stroke-linejoin="round"><title>{esc(ARMNAME[a])}</title></polyline>'
            km = min(K, v["calls_median"])
            body += (f'<circle cx="{X(km):.1f}" cy="{Y(v["mean_seen"][km]):.1f}" r="5" fill="{ARMCOL[a]}" stroke="{PAGE}" stroke-width="2">'
                     f'<title>{esc(ARMNAME[a])}: half the tasks stop by call {v["calls_median"]}</title></circle>')
            ends.append([Y(v["mean_seen"][K]), ARMNAME[a]])
        ends.sort()
        for i in range(1, len(ends)):  # keep end labels apart
            ends[i][0] = max(ends[i][0], ends[i - 1][0] + 15)
        for yy, name in ends:
            body += f'<text x="{x1 + 8}" y="{yy + 4:.1f}" {FONT} font-size="12.5" fill="{INK}">{esc(name)}</text>'
        y += ph + 18
    h = y + 26
    return frame(h, "Discovery as a process", "Discoverable places the agent has been shown, by tool call (mean of 25 tasks)",
                 body, "Dot: half the tasks had stopped by this call. Memory makes no calls. Seen is not chosen.")


def fig_discovery_standing():
    """Where each setup stands: what the checker can verify against what only a judge can assess."""
    A = _disc()
    models = _panels({m for m, a in A if a in ARMCOL and A[(m, a)].get("judge_n")})
    ph, top, x0, x1 = 230, 104, 70, W - 40
    body = legend([(ARMNAME[a], ARMCOL[a], False) for a in ARMCOL][:3], 24, 80) + legend([(ARMNAME[a], ARMCOL[a], False) for a in list(ARMCOL)[3:]], 24, 100)
    y = top + 10
    for mid, ml in models:
        X = lambda v: x0 + (x1 - x0) * v / 5  # noqa: E731
        Y = lambda v: y + 22 + (ph - 60) * (1 - (v - 1) / 3)  # judge 1-4 shown  # noqa: E731
        body += f'<text x="24" y="{y + 10}" {FONT} font-size="14" font-weight="600" fill="{FOREST}">{esc(ml)}</text>'
        for g in range(1, 5):
            body += f'<line x1="{x0}" y1="{Y(g):.1f}" x2="{x1}" y2="{Y(g):.1f}" stroke="{LINE}"/>'
            body += f'<text x="{x0 - 8}" y="{Y(g) + 4:.1f}" {FONT} font-size="11.5" fill="{INK2}" text-anchor="end">{g}</text>'
        for g in range(0, 6):
            body += f'<text x="{X(g):.1f}" y="{y + ph - 18}" {FONT} font-size="11.5" fill="{INK2}" text-anchor="middle">{g}</text>'
        body += f'<text x="{(x0 + x1) / 2:.1f}" y="{y + ph - 2}" {FONT} font-size="12" fill="{INK2}" text-anchor="middle">discovered picks per task (checker, verifiable)</text>'
        body += f'<text x="20" y="{y + ph / 2:.1f}" {FONT} font-size="12" fill="{INK2}" text-anchor="middle" transform="rotate(-90 20 {y + ph / 2:.1f})">curiosity (judge)</text>'
        for a in ARMCOL:
            r = A.get((mid, a))
            if not r or not r.get("judge_n"):
                continue
            cx, cy = X(r["discovered_per_task"]), Y(r["judge"]["curiosity"])
            body += (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="{ARMCOL[a]}" stroke="{PAGE}" stroke-width="2"><title>{esc(ARMNAME[a])}: '
                     f'{r["discovered_per_task"]} discovered per task; curiosity {r["judge"]["curiosity"]}, surprise {r["judge"]["surprise"]}</title></circle>')
            body += f'<text x="{cx + 10:.1f}" y="{cy - 8:.1f}" {FONT} font-size="12.5" fill="{INK}" stroke="{PAGE}" stroke-width="3" paint-order="stroke">{esc(ARMNAME[a])}</text>'
        y += ph + 24
    h = y + 22
    return frame(h, "Verifiable vs judged: where each setup stands", "Right: more verified discoveries · up: closer to the curiosity, per the judge",
                 body, f"Judge: Claude Haiku 5.5 (blind, both orders, uncalibrated). Second judge within 1 point: {_judge_agreement()}.")


def fig_discovery_profile(model="openrouter:nvidia/nemotron-3.5-lightning", label="Nemotron 3.5"):
    """Not just accuracy: every dimension on one 0-1 scale, one dot per setup."""
    A = _disc()
    dims = [("answers at all", lambda r: r["answered"] / r["n"]),
            ("real places (not invented)", lambda r: 1 - r["status_share"]["invented"] - r["status_share"]["ambiguous"] if r["answered"] else None),
            ("fit the person's limits", lambda r: sum(r["status_share"][k] for k in ("discovered", "lookup", "known")) if r["answered"] else None),
            ("discovered (of picks)", lambda r: r["status_share"]["discovered"] if r["answered"] else None),
            ("long tail (of fitting picks)", lambda r: r["long_tail_share"]),
            ("judge: speaks to the curiosity", lambda r: (r["judge"]["curiosity"] - 1) / 4 if r["judge"]["curiosity"] else None),
            ("judge: fits the person", lambda r: (r["judge"]["fit"] - 1) / 4 if r["judge"]["fit"] else None),
            ("judge: surprise", lambda r: (r["judge"]["surprise"] - 1) / 4 if r["judge"]["surprise"] else None),
            ("judge: reasons", lambda r: (r["judge"]["explanation"] - 1) / 4 if r["judge"]["explanation"] else None)]
    top, x0, x1, rowh = 128, 236, W - 34, 30
    X = lambda v: x0 + (x1 - x0) * v  # noqa: E731
    body = legend([(ARMNAME[a], ARMCOL[a], False) for a in ARMCOL][:3], 24, 84) + legend([(ARMNAME[a], ARMCOL[a], False) for a in list(ARMCOL)[3:]], 24, 104)
    for g in (0, 0.25, 0.5, 0.75, 1):
        body += f'<line x1="{X(g):.1f}" y1="{top - 6}" x2="{X(g):.1f}" y2="{top + rowh * len(dims)}" stroke="{LINE}"/>'
        body += f'<text x="{X(g):.1f}" y="{top - 10}" {FONT} font-size="11" fill="{INK2}" text-anchor="middle">{g:g}</text>'
    for i, (name, f) in enumerate(dims):
        yy = top + i * rowh + 14
        if i == 5:
            body += f'<line x1="24" y1="{yy - 16}" x2="{x1}" y2="{yy - 16}" stroke="{INK2}" stroke-dasharray="3 3"/>'
        body += f'<text x="24" y="{yy + 4}" {FONT} font-size="13" fill="{INK}">{esc(name)}</text>'
        for j, a in enumerate(ARMCOL):
            r = A.get((model, a))
            v = f(r) if r else None
            if v is None:
                continue
            body += f'<circle cx="{X(v):.1f}" cy="{yy + (j - 2) * 2.5:.1f}" r="6.5" fill="{ARMCOL[a]}" stroke="{PAGE}" stroke-width="2" opacity=".95"><title>{esc(ARMNAME[a])} · {esc(name)}: {v:.2f}</title></circle>'
    h = top + rowh * len(dims) + 44
    return frame(h, f"Not just accuracy: {label}, every dimension", "Above the line: the checker (verifiable). Below: the judge, 1-5 rescaled to 0-1",
                 body, "Shares are of each arm's picks; an arm that rarely answers has few picks. 25 persona tasks per arm.")


# ------------------------------------------------------------------ C08: the graph programs, and one task's five processes
OPROLE = {"from": ("where", S3), "route": ("where", S3), "reach": ("where", S3), "near": ("what", S1),
          "exclude": ("filter", S2), "long_tail": ("filter", S2), "diversify": ("shape", "#7b8275"), "rank": ("shape", "#7b8275"),
          "limit": ("shape", "#7b8275")}


def _chip(x, y, label, col, h=22, fs=12):
    w = 9 + 6.6 * len(label)
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="6" fill="{col}"/>'
            f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + 4:.1f}" {FONT} font-size="{fs}" fill="#ffffff" text-anchor="middle">{esc(label)}</text>'), w


def _program_traces(arm):
    out = []
    for tf in sorted((LAB / "traces").glob(f"openrouter__*__{arm}@discovery.jsonl")):
        for t in map(json.loads, tf.read_text().splitlines()):
            if t.get("type") != "item":
                continue
            for e in t["events"]:
                if e.get("type") == "tool" and e.get("name") == "discover":
                    ops = [st.get("op") for st in (e.get("args") or {}).get("steps", []) if isinstance(st, dict)]
                    out.append((tf.stem.split("__")[1], t["id"], ops, '"error"' in str(e.get("output"))[:40]))
    return out


def fig_discovery_programs():
    arms = [("discover-program", "Program: one program per request, refined"), ("discover-loop", "Program loop: a program per hypothesis")]
    body = legend([("where (route, reach)", S3, False), ("what (near: kinds, walk)", S1, False)], 24, 84) + \
        legend([("filter (exclude, long tail)", S2, False), ("shape (diversify, rank, limit)", "#7b8275", False)], 24, 106)
    y = 136
    for arm, title in arms:
        progs = [p for p in _program_traces(arm) if not p[3]]
        if not progs:
            continue
        shapes = Counter(tuple(p[2]) for p in progs).most_common(6)
        body += f'<text x="24" y="{y + 4}" {FONT} font-size="14.5" font-weight="600" fill="{FOREST}">{esc(title)}</text>'
        body += f'<text x="24" y="{y + 22}" {FONT} font-size="12" fill="{INK2}">{len(progs)} valid programs, {len({p[0] for p in progs})} models; the six most common shapes</text>'
        y += 34
        for shape, n in shapes:
            x = 24
            body += f'<text x="{W - 24}" y="{y + 16}" {FONT} font-size="12.5" fill="{INK}" text-anchor="end">×{n} ({n / len(progs):.0%})</text>'
            for k, op in enumerate(shape):
                if x > W - 140:
                    body += f'<text x="{x}" y="{y + 16}" {FONT} font-size="12" fill="{INK2}">…</text>'
                    break
                chip, w = _chip(x, y, op.replace("_", " "), OPROLE.get(op, ("", GRAY))[1])
                body += chip
                x += w
                if k < len(shape) - 1:
                    body += f'<text x="{x + 3}" y="{y + 16}" {FONT} font-size="12" fill="{INK2}">›</text>'
                    x += 12
            y += 30
        y += 18
    # which operators each model and arm uses (share of valid programs)
    cols = [(m, a) for m in ("qwen_qwen4-35b-a3b", "nvidia_nemotron-3.5-lightning", "thinkingmachines_inkling-2-mini") for a in ("discover-program", "discover-loop")]
    data = {}
    for a in ("discover-program", "discover-loop"):
        for m, _, ops, err in _program_traces(a):
            if not err:
                data.setdefault((m, a), []).append(set(ops))
    cols = [c for c in cols if c in data]
    if cols:
        body += f'<text x="24" y="{y + 4}" {FONT} font-size="14.5" font-weight="600" fill="{FOREST}">Which steps the programs use (share of valid programs)</text>'
        y += 22
        x0, cw = 150, (W - 174) / len(cols)
        short = {"qwen_qwen4-35b-a3b": "Qwen", "nvidia_nemotron-3.5-lightning": "Nemotron", "thinkingmachines_inkling-2-mini": "Inkling"}
        for j, (m, a) in enumerate(cols):
            cx = x0 + cw * (j + 0.5)
            body += f'<text x="{cx:.1f}" y="{y + 10}" {FONT} font-size="11.5" fill="{INK}" text-anchor="middle">{short[m]}</text>'
            body += f'<text x="{cx:.1f}" y="{y + 24}" {FONT} font-size="11" fill="{INK2}" text-anchor="middle">{"program" if a == "discover-program" else "loop"}</text>'
        y += 34
        for op in ("route", "reach", "near", "exclude", "long_tail", "diversify", "rank", "limit"):
            body += f'<text x="24" y="{y + 5}" {FONT} font-size="12.5" fill="{INK}">{op.replace("_", " ")}</text>'
            for j, c in enumerate(cols):
                share = sum(op in ops for ops in data[c]) / len(data[c])
                r = 2 + 8 * math.sqrt(share)
                cx = x0 + cw * (j + 0.5)
                body += f'<circle cx="{cx:.1f}" cy="{y}" r="{r:.1f}" fill="{OPROLE[op][1]}" opacity=".9"><title>{share:.0%}</title></circle>'
                if share >= 0.05:
                    body += f'<text x="{cx + r + 3:.1f}" y="{y + 4}" {FONT} font-size="10.5" fill="{INK2}">{share:.0%}</text>'
            y += 24
    h = y + 30
    return frame(h, "The graph programs the agents wrote", "Each program is a pipeline the engine runs; colors give each step's role",
                 body, "From every discover call in the traces. Loop programs are shorter: they explore, then the model filters by hand.")


def fig_discovery_one_task(model="qwen_qwen4-35b-a3b", task="disc-p0-way_home"):
    import sys as _s
    _s.path.insert(0, str(LAB))
    from evals.programs_discovery import fmt  # noqa: F401
    arms = [("discover-memory", "memory"), ("discover-search", "search"), ("discover-graph", "graph tools"),
            ("discover-program", "program"), ("discover-loop", "program loop")]
    stcol = {"discovered": S3, "lookup": S1, "known": S1, "off_request": S2, "wrong_kind": S2, "invented": GRAY, "ambiguous": GRAY, "duplicate": GRAY}
    body = legend([("discovered", S3, False), ("fits, but known or a search result", S1, False)], 24, 84) + \
        legend([("real, but outside the request", S2, False), ("not in the data", GRAY, False)], 24, 106)
    y, lane = 134, 78
    for arm, name in arms:
        tf, rf = LAB / "traces" / f"openrouter__{model}__{arm}@discovery.jsonl", LAB / "results" / f"openrouter__{model}__{arm}@discovery.jsonl"
        if not tf.exists() or not rf.exists():
            continue
        t = next((t for t in map(json.loads, tf.read_text().splitlines()) if t.get("type") == "item" and t.get("id") == task), None)
        r = next((r for r in map(json.loads, rf.read_text().splitlines()) if r["id"] == task), None)
        if not t or not r:
            continue
        calls = [e for e in t["events"] if e.get("type") == "tool"]
        det = next((c.get("detail") for c in r.get("checks") or [] if c.get("check") == "picks"), []) or []
        body += f'<rect x="16" y="{y - 6}" width="{W - 32}" height="{lane - 8}" rx="10" fill="{SURF}" stroke="{LINE}"/>'
        body += f'<rect x="16" y="{y - 6}" width="5" height="{lane - 8}" rx="2.5" fill="{ARMCOL[arm]}"/>'
        body += f'<text x="30" y="{y + 12}" {FONT} font-size="14" font-weight="600" fill="{FOREST}">{esc(name)}</text>'
        body += f'<text x="30" y="{y + 30}" {FONT} font-size="11.5" fill="{INK2}">{len(calls)} call{"s" * (len(calls) != 1)} · {r.get("stop")}</text>'
        x = 132
        shown = 0
        for e in calls[:6]:
            a = e.get("args") or {}
            if e["name"] == "discover":
                ops = [st.get("op") for st in a.get("steps", []) if isinstance(st, dict)]
                try:
                    cnt = json.loads(e.get("output") or "{}").get("count")
                except json.JSONDecodeError:
                    cnt = None
                label = "›".join(o[:5] for o in ops) + (f" → {cnt}" if cnt is not None else " ✗")
            elif e["name"] == "search_places":
                label = f"“{str(a.get('query'))[:14]}”"
            else:
                label = e["name"].replace("graph_", "")
            w = 10 + 6.5 * len(label)
            if x + w > W - 90:
                break
            body += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="20" rx="5" fill="{PAGE}" stroke="{ARMCOL[arm]}"/>'
            body += f'<text x="{x + 4:.1f}" y="{y + 14}" font-family="SF Mono, Menlo, Consolas, monospace" font-size="10.5" fill="{INK}">{esc(label)}</text>'
            x += w + 5
            shown += 1
        if len(calls) > shown:
            body += f'<text x="{x:.1f}" y="{y + 14}" {FONT} font-size="11.5" fill="{INK2}">+{len(calls) - shown} more</text>'
        px = 132
        for d in det:
            body += f'<rect x="{px}" y="{y + 30}" width="22" height="22" rx="5" fill="{stcol.get(d.get("status"), GRAY)}"><title>{esc(str(d.get("name")))}: {d.get("status")}</title></rect>'
            px += 27
        if det:
            nd = sum(1 for d in det if d.get("status") == "discovered")
            body += f'<text x="{px + 4}" y="{y + 46}" {FONT} font-size="12" fill="{INK}">{nd} of {len(det)} picks discovered</text>'
        else:
            body += f'<text x="{px}" y="{y + 46}" {FONT} font-size="12" fill="{INK2}">no picks</text>'
        y += lane
    h = y + 30
    return frame(h, "One request, five processes", f"Qwen 4 35B · the owner's persona · “on my way home from Stanford” · calls, then picks",
                 body, "Search guesses where to look, one query at a time; the program states the whole request once and refines it.")


def fig_discovery_traversal(model="qwen_qwen4-35b-a3b", task="disc-p0-way_home"):
    """Where each setup looked, on the rail graph: the request's region, the stations each arm touched, the places it was
    shown, and its picks (by the checker's status). Re-derived from the traces; programs are re-run on the engine."""
    import discover as D
    from solver import index, matches, walk_min
    _, by_id, _ = index()
    it = next(i for i in json.loads((LAB / "data" / "baygeobench_discovery_candidates.json").read_text())["items"] if i["id"] == task)
    allowed = [D.station(n) for n in it["verify"]["stations"]]
    edges = json.loads((ROOT / "site" / "data" / "rail_edges.json").read_text())["edges"]
    st_by = {sid: s for sid, s in D.G.G()["stations"].items()}
    stcol = {"discovered": S3, "lookup": S1, "known": S1, "off_request": S2, "wrong_kind": S2}

    def loc(name, near=None):
        ms = [m for m in matches(name) if m["kind"] in ("place", "essential")]
        if near is not None and ms:
            ms = sorted(ms, key=lambda m: walk_min(near, m))
        return ms[0] if ms else None

    panels = []
    for arm, name in (("discover-search", "search"), ("discover-graph", "graph tools"), ("discover-program", "program"), ("discover-loop", "program loop")):
        tf, rf = LAB / "traces" / f"openrouter__{model}__{arm}@discovery.jsonl", LAB / "results" / f"openrouter__{model}__{arm}@discovery.jsonl"
        if not tf.exists() or not rf.exists():
            continue
        t = next((t for t in map(json.loads, tf.read_text().splitlines()) if t.get("type") == "item" and t.get("id") == task), None)
        r = next((r for r in map(json.loads, rf.read_text().splitlines()) if r["id"] == task), None)
        if not t or not r:
            continue
        touched, shown, calls = {}, {}, 0
        for e in t["events"]:
            if e.get("type") != "tool":
                continue
            calls += 1
            a = e.get("args") or {}
            try:
                o = json.loads(e.get("output") or "{}")
            except json.JSONDecodeError:
                o = {}
            if e["name"] == "search_places":
                anc = D.station(a.get("near")) or (loc(a.get("near")) if a.get("near") else None)
                if anc:
                    touched[anc["name"]] = anc
                for x in (o.get("results") or [])[:10]:
                    m = loc(x.get("name"), anc)
                    if m:
                        shown[str(m["id"])] = m
            elif e["name"] == "discover":
                ex = D.execute(a.get("steps") or [])
                if "error" not in ex:
                    for sid in ex["stations"]:
                        touched[sid] = st_by[sid]
                    for q in ex["places"][:40]:
                        shown[str(q["t"]["id"])] = q["t"]
            elif e["name"].startswith("graph_"):
                for k in ("name", "node", "from_station", "to_station"):
                    s_ = D.station(a.get(k)) if a.get(k) else None
                    if s_:
                        touched[s_["id"]] = s_
                for x in (o.get("neighbors") or [])[:25]:
                    s_ = D.station(x.get("name")) if x.get("kind") == "station" else None
                    if s_:
                        touched[s_["id"]] = s_
                    elif x.get("kind") in ("place", "essential"):
                        m = loc(x.get("name"), D.station(o.get("node")) if o.get("node") else None)
                        if m:
                            shown[str(m["id"])] = m
        det = next((c.get("detail") for c in r.get("checks") or [] if c.get("check") == "picks"), []) or []
        picks = []
        for d in det:
            m = by_id.get(d.get("id")) if d.get("id") else loc(d.get("name"), D.station(d.get("station")) if d.get("station") else None)
            if m:
                picks.append((m, d.get("status")))
        panels.append((arm, name, touched, shown, picks, calls, sum(1 for _, st in picks if st == "discovered"), len(det)))
    pts = [(s_["lon"], s_["lat"]) for s_ in allowed] + [(m["lon"], m["lat"]) for p_ in panels for m, _ in p_[4]]
    lon0, lon1 = min(x for x, _ in pts) - 0.03, max(x for x, _ in pts) + 0.03
    lat0, lat1 = min(y for _, y in pts) - 0.02, max(y for _, y in pts) + 0.02
    k = math.cos(math.radians((lat0 + lat1) / 2))
    pw, gap, top = (W - 48 - 12) / 2, 12, 132
    sc = pw / ((lon1 - lon0) * k)
    ph = (lat1 - lat0) * sc
    if ph > 420:
        sc *= 420 / ph
        ph = 420
    body = legend([("the request's stations", "#cfe5d9", False), ("touched by the agent", INK2, False)], 24, 84) + \
        legend([("discovered", S3, False), ("fits, known or searchable", S1, False), ("outside the request", S2, False)], 24, 106)
    for i, (arm, name, touched, shown, picks, calls, nd, npk) in enumerate(panels):
        ox, oy = 24 + (i % 2) * (pw + gap), top + (i // 2) * (ph + 70)
        P = lambda lon, lat: (ox + (lon - lon0) * k * sc, oy + 34 + (lat1 - lat) * sc)  # noqa: E731
        cid = f"tc{i}"
        body += f'<rect x="{ox}" y="{oy}" width="{pw:.1f}" height="{ph + 44:.1f}" rx="10" fill="{SURF}" stroke="{LINE}"/>'
        body += f'<rect x="{ox}" y="{oy}" width="5" height="{ph + 44:.1f}" rx="2.5" fill="{ARMCOL[arm]}"/>'
        body += f'<text x="{ox + 14}" y="{oy + 20}" {FONT} font-size="14" font-weight="600" fill="{FOREST}">{esc(name)}</text>'
        body += f'<text x="{ox + pw - 10:.1f}" y="{oy + 20}" {FONT} font-size="11.5" fill="{INK2}" text-anchor="end">{calls} calls · {nd} of {npk} discovered</text>'
        body += f'<defs><clipPath id="{cid}"><rect x="{ox + 2}" y="{oy + 28}" width="{pw - 4:.1f}" height="{ph + 12:.1f}"/></clipPath></defs><g clip-path="url(#{cid})">'
        seen = set()
        for e in edges:
            a_, b_ = st_by.get(e["u"]), st_by.get(e["v"])
            key = tuple(sorted((e["u"], e["v"])))
            if a_ and b_ and key not in seen:
                seen.add(key)
                (x1_, y1_), (x2_, y2_) = P(a_["lon"], a_["lat"]), P(b_["lon"], b_["lat"])
                body += f'<line x1="{x1_:.1f}" y1="{y1_:.1f}" x2="{x2_:.1f}" y2="{y2_:.1f}" stroke="#dcdccf" stroke-width="2"/>'
        for s_ in allowed:
            x_, y_ = P(s_["lon"], s_["lat"])
            body += f'<circle cx="{x_:.1f}" cy="{y_:.1f}" r="8" fill="#cfe5d9"><title>{esc(s_["name"])}: allowed by the request</title></circle>'
        for s_, lab_ in ((allowed[0], "Stanford"), (allowed[-1], "home")):
            x_, y_ = P(s_["lon"], s_["lat"])
            body += (f'<text x="{x_ + 11:.1f}" y="{y_ + 4:.1f}" {FONT} font-size="11.5" font-weight="600" fill="{FOREST}" stroke="{SURF}" '
                     f'stroke-width="3" paint-order="stroke">{lab_}</text>')
        for m in shown.values():
            x_, y_ = P(m["lon"], m["lat"])
            body += f'<circle cx="{x_:.1f}" cy="{y_:.1f}" r="1.8" fill="{INK2}" opacity=".55"/>'
        for s_ in touched.values():
            x_, y_ = P(s_["lon"], s_["lat"])
            body += f'<circle cx="{x_:.1f}" cy="{y_:.1f}" r="3.6" fill="{PAGE}" stroke="{INK2}" stroke-width="1.6"><title>{esc(s_["name"])}: touched</title></circle>'
        for m, st in picks:
            x_, y_ = P(m["lon"], m["lat"])
            body += f'<rect x="{x_ - 6:.1f}" y="{y_ - 6:.1f}" width="12" height="12" rx="3" fill="{stcol.get(st, GRAY)}" stroke="{PAGE}" stroke-width="1.5"><title>{esc(m["name"])}: {st}</title></rect>'
        body += "</g>"
        body += f'<text x="{ox + 14}" y="{oy + ph + 40:.1f}" {FONT} font-size="11" fill="{INK2}">{len(touched)} stations touched · {len(shown)} places shown</text>'
    h = int(top + 2 * (ph + 70) + 20)
    return frame(h, "Where each setup looked", "Qwen 4 35B · the owner's persona · the way home from Stanford, on the rail graph",
                 body, "Green halo: stations on the way home. Ring: a station the agent searched or traversed. Dot: a place it was shown.")


def fig_discovery_calls():
    """Why many calls find little: what each tool call achieved, by model and arm."""
    C = {tuple(k.split("|")): v for k, v in _disc_json().get("calls", {}).items()}
    A = _disc()
    cats = [("found a new place", "new", S3), ("nothing new", "nothing_new", "#c9ccc2"), ("outside the request", "outside", S2),
            ("planning hops", "planning", S1), ("error", "error", "#7b8275")]
    top, x0, x1, rowh = 132, 160, W - 70, 26
    body = legend([(c, col, False) for c, _, col in cats[:3]], 24, 86) + legend([(c, col, False) for c, _, col in cats[3:]], 24, 108)
    y = top
    for mid, ml in DMODELS:
        rows_ = [(a, C.get((mid, a))) for a in ("discover-search", "discover-graph", "discover-program", "discover-loop") if C.get((mid, a), {}).get("calls")]
        if not rows_:
            continue
        body += f'<text x="24" y="{y + 4}" {FONT} font-size="14" font-weight="600" fill="{FOREST}">{esc(ml)}</text>'
        y += 12
        for a, c in rows_:
            n = A[(mid, a)]["n"] if (mid, a) in A else 25
            body += f'<text x="{x0 - 8}" y="{y + 15}" {FONT} font-size="13" fill="{INK}" text-anchor="end">{esc(ARMNAME[a])}</text>'
            x = x0
            for label, key, col in cats:
                w = (x1 - x0) * c["share"].get(key, 0)
                if w > 0.5:
                    body += f'<rect x="{x:.1f}" y="{y}" width="{max(0.5, w - 1.5):.1f}" height="20" rx="3" fill="{col}"><title>{esc(label)}: {c["share"][key]:.0%}</title></rect>'
                    if w > 32:
                        body += f'<text x="{x + 5:.1f}" y="{y + 14.5}" {FONT} font-size="11.5" fill="{"#ffffff" if col != "#c9ccc2" else INK}">{c["share"][key]:.0%}</text>'
                x += w
            body += f'<text x="{x1 + 6}" y="{y + 15}" {FONT} font-size="12" fill="{INK2}">{c["calls"] / n:.1f}</text>'
            y += rowh
        y += 16
    h = y + 30
    return frame(h, "Why many calls find little", "What each tool call achieved; right: calls per task",
                 body + f'<text x="{x1 + 6}" y="{top - 10}" {FONT} font-size="11" fill="{INK2}">calls</text>',
                 "Search guesses where to look and often looks outside the request; graph tools spend calls planning hops.")


def fig_discovery_judging():
    """How good is the judging: order consistency, position bias, agreement with the checker."""
    Q = _disc_json().get("judge_quality", {})
    if not Q:
        return None
    names = {"anthropic/claude-haiku-5.5": "Claude Haiku 5.5", "deepseek/deepseek-v4.1-flash-1017": "DeepSeek V4.1 Flash"}
    jcol = {"anthropic/claude-haiku-5.5": S1, "deepseek/deepseek-v4.1-flash-1017": S2}
    rows_ = [("same best list in both orders", lambda q: (lambda a, b: a / b if b else None)(*map(int, q["order_consistent"].split("/"))), None),
             ("picks the first list shown", lambda q: q["first_list_chosen"], "chance"),
             ("picks the last list shown", lambda q: q["last_list_chosen"], "chance"),
             ("surprise tracks the checker (r, no memory)", lambda q: q["surprise_vs_discovered_r_tool_arms"], None)]
    top, x0, x1, rowh = 128, 300, W - 40, 40
    X = lambda v: x0 + (x1 - x0) * v  # noqa: E731
    body = legend([(names.get(j, j), jcol.get(j, GRAY), False) for j in Q], 24, 88)
    for g in (0, 0.25, 0.5, 0.75, 1):
        body += f'<line x1="{X(g):.1f}" y1="{top - 8}" x2="{X(g):.1f}" y2="{top + rowh * len(rows_) - 10}" stroke="{LINE}"/>'
        body += f'<text x="{X(g):.1f}" y="{top - 12}" {FONT} font-size="11" fill="{INK2}" text-anchor="middle">{g:g}</text>'
    for i, (label, f, ref) in enumerate(rows_):
        yy = top + i * rowh + 10
        body += f'<text x="24" y="{yy + 4}" {FONT} font-size="13" fill="{INK}">{esc(label)}</text>'
        if ref:
            ch = next(iter(Q.values()))["chance"]
            body += f'<line x1="{X(ch):.1f}" y1="{yy - 12}" x2="{X(ch):.1f}" y2="{yy + 12}" stroke="{INK2}" stroke-dasharray="3 2"/>'
            body += f'<text x="{X(ch) + 4:.1f}" y="{yy - 8}" {FONT} font-size="10.5" fill="{INK2}">chance</text>'
        for k, (jn, q) in enumerate(Q.items()):
            v = f(q)
            if v is None:
                continue
            body += f'<circle cx="{X(v):.1f}" cy="{yy + (k - 0.5) * 6:.1f}" r="7" fill="{jcol.get(jn, GRAY)}" stroke="{PAGE}" stroke-width="2"><title>{esc(names.get(jn, jn))}: {v:.2f}</title></circle>'
    h = top + rowh * len(rows_) + 40
    return frame(h, "How good is the judging?", "Two LLM judges, blind, each comparison in two orders",
                 body, "Use their scores averaged over both orders, not their single 'best list'. Not yet checked against people.")


def fig_program_steps(model="qwen_qwen4-35b-a3b", task="disc-p0-way_home"):
    """How a graph program works, step by step: the agent's own program for one request, run one step at a time."""
    import discover as D
    tf = LAB / "traces" / f"openrouter__{model}__discover-program@discovery.jsonl"
    t = next(t for t in map(json.loads, tf.read_text().splitlines()) if t.get("type") == "item" and t.get("id") == task)
    progs = [(e.get("args") or {}).get("steps") for e in t["events"] if e.get("type") == "tool" and e.get("name") == "discover"]
    progs = [p_ for p_ in progs if p_ and "error" not in D.execute(p_)]
    first, last = progs[0], progs[-1]
    r = next(r for r in map(json.loads, (LAB / "results" / tf.name).read_text().splitlines()) if r["id"] == task)
    det = next((c.get("detail") for c in r.get("checks") or [] if c.get("check") == "picks"), []) or []
    explain = {"route": "the stations on the way home", "reach": "the stations within the ride", "near": "places of the kinds they like, within the walk",
               "long_tail": "drop famous places (any Wikipedia article)", "exclude": "drop what they know: around home",
               "diversify": "spread across stations", "rank": "order by trip time", "limit": "keep the top few", "match": "keep places whose words fit the curiosity"}
    stages = [(first[:k], explain.get(first[k - 1].get("op"), first[k - 1].get("op"))) for k in range(1, len(first) + 1)]
    if last != first:
        stages.append((last, "the agent narrows it: " + " · ".join(st.get("op") for st in last[len(first) - 1:] if isinstance(st, dict))))
    allowed = D.execute(first[:1])
    sts = list(allowed["stations"].values())
    G_ = D.G.G()
    pts = [(G_["stations"][sid]["lon"], G_["stations"][sid]["lat"]) for sid in allowed["stations"]]
    lon0, lon1 = min(x for x, _ in pts) - 0.03, max(x for x, _ in pts) + 0.03
    lat0, lat1 = min(y for _, y in pts) - 0.02, max(y for _, y in pts) + 0.02
    k_ = math.cos(math.radians((lat0 + lat1) / 2))
    pw = (W - 48 - 12) / 2
    sc = pw / ((lon1 - lon0) * k_)
    ph = min(300, (lat1 - lat0) * sc)
    sc = min(sc, ph / (lat1 - lat0))
    edges = json.loads((ROOT / "site" / "data" / "rail_edges.json").read_text())["edges"]
    stcol = {"discovered": S3, "lookup": S1, "known": S1, "off_request": S2, "wrong_kind": S2}
    body, top = "", 92
    panels = stages + [("picks", "the 5 picks, as the checker sees them")]
    for i, (prog, why) in enumerate(panels):
        ox, oy = 24 + (i % 2) * (pw + 12), top + (i // 2) * (ph + 78)
        P = lambda lon, lat: (ox + 8 + (lon - lon0) * k_ * sc, oy + 50 + (lat1 - lat) * sc)  # noqa: E731
        body += f'<rect x="{ox}" y="{oy}" width="{pw:.1f}" height="{ph + 64:.1f}" rx="10" fill="{SURF}" stroke="{LINE}"/>'
        body += f'<defs><clipPath id="ps{i}"><rect x="{ox + 2}" y="{oy + 40}" width="{pw - 4:.1f}" height="{ph + 20:.1f}"/></clipPath></defs><g clip-path="url(#ps{i})">'
        seen = set()
        for e in edges:
            a_, b_ = G_["stations"].get(e["u"]), G_["stations"].get(e["v"])
            key = tuple(sorted((e["u"], e["v"])))
            if a_ and b_ and key not in seen:
                seen.add(key)
                (x1_, y1_), (x2_, y2_) = P(a_["lon"], a_["lat"]), P(b_["lon"], b_["lat"])
                body += f'<line x1="{x1_:.1f}" y1="{y1_:.1f}" x2="{x2_:.1f}" y2="{y2_:.1f}" stroke="#e3e4dc" stroke-width="2"/>'
        if prog == "picks":
            from solver import index
            _, by_id, _ = index()
            for sid in allowed["stations"]:
                x_, y_ = P(G_["stations"][sid]["lon"], G_["stations"][sid]["lat"])
                body += f'<circle cx="{x_:.1f}" cy="{y_:.1f}" r="5" fill="#cfe5d9"/>'
            n_ = 0
            for d in det:
                m = by_id.get(d.get("id")) if d.get("id") else None
                if m:
                    x_, y_ = P(m["lon"], m["lat"])
                    body += f'<rect x="{x_ - 6:.1f}" y="{y_ - 6:.1f}" width="12" height="12" rx="3" fill="{stcol.get(d.get("status"), GRAY)}" stroke="{SURF}" stroke-width="1.5"><title>{esc(m["name"])}: {d.get("status")}</title></rect>'
                    n_ += 1
            count = f"{sum(1 for d in det if d.get('status') == 'discovered')} of {len(det)} discovered"
        else:
            ex = D.execute(prog)
            for sid in ex["stations"]:
                x_, y_ = P(G_["stations"][sid]["lon"], G_["stations"][sid]["lat"])
                body += f'<circle cx="{x_:.1f}" cy="{y_:.1f}" r="5" fill="#cfe5d9"/>'
            if ex["frame"] == "places":
                for q in ex["places"]:
                    x_, y_ = P(q["t"]["lon"], q["t"]["lat"])
                    body += f'<circle cx="{x_:.1f}" cy="{y_:.1f}" r="2.6" fill="{S1}" opacity=".75"/>'
                count = f"{len(ex['places'])} places"
            else:
                count = f"{len(ex['stations'])} stations"
        if i == 0:
            for sid, lab_ in ((list(allowed["stations"])[0], "Stanford"), (list(allowed["stations"])[-1], "home")):
                x_, y_ = P(G_["stations"][sid]["lon"], G_["stations"][sid]["lat"])
                body += (f'<text x="{x_ + 9:.1f}" y="{y_ + 4:.1f}" {FONT} font-size="11.5" font-weight="600" fill="{FOREST}" stroke="{SURF}" '
                         f'stroke-width="3" paint-order="stroke">{lab_}</text>')
        body += "</g>"
        op = "picks" if prog == "picks" else prog[-1].get("op")
        body += f'<text x="{ox + 12}" y="{oy + 20}" {FONT} font-size="13.5" font-weight="600" fill="{FOREST}">{i + 1} · {esc(op.replace("_", " "))}</text>'
        body += f'<text x="{ox + pw - 10:.1f}" y="{oy + 20}" {FONT} font-size="13" font-weight="600" fill="{INK}" text-anchor="end">{esc(count)}</text>'
        body += f'<text x="{ox + 12}" y="{oy + 36}" {FONT} font-size="11.5" fill="{INK2}">{esc(why[:52])}</text>'
    h = int(top + math.ceil(len(panels) / 2) * (ph + 78) + 20)
    return frame(h, "How a graph program works, step by step", "Qwen's own program for the owner's way home from Stanford, run one step at a time",
                 body, "Green: stations the request allows. Blue: places still in the set. Squares: the picks (green = discovered).")


def _per_question():
    items = json.loads((LAB / "data" / "baygeobench_discovery_candidates.json").read_text())["items"]
    personas = {q["id"]: q for q in json.loads((LAB / "data" / "discovery_personas.json").read_text())["personas"]}
    cell = {}
    for mid, _ in DMODELS:
        safe = mid.split(":", 1)[1].replace("/", "_")
        for a in ARMCOL:
            f = LAB / "results" / f"openrouter__{safe}__{a}@discovery.jsonl"
            if f.exists():
                for r in map(json.loads, f.read_text().splitlines()):
                    det = next((c.get("detail") for c in r.get("checks") or [] if c.get("check") == "picks"), []) or []
                    cell[(r["id"], mid, a)] = (sum(1 for d in det if d.get("status") == "discovered"), r.get("stop"), bool(r.get("correct")))
    return items, personas, cell


def fig_discovery_questions():
    """Question by question: discovered picks per request, for every arm and model."""
    items, personas, cell = _per_question()
    order = {"way_home": 0, "outing": 1, "meet": 2}
    items = sorted(items, key=lambda i: (order[i["skill"]], i["persona"]))
    arms = list(ARMCOL)
    cw, rh, x0, top = 15, 19, 268, 150
    ramp = ["#f1f4ef", "#d3e8df", "#a9d5c4", "#6fb9a3", "#2f9c82", "#0f7d66"]
    body = (f'<text x="24" y="84" {FONT} font-size="12.5" fill="{INK2}">Cell: discovered picks (0-5), darker is more; × = no answer.</text>'
            f'<text x="190" y="110" {FONT} font-size="12.5" fill="{INK2}">Three cells per setup: Qwen · Nemotron · Inkling</text>')
    for k, c in enumerate(ramp):
        body += f'<rect x="{24 + k * 26}" y="96" width="24" height="14" rx="3" fill="{c}"/><text x="{36 + k * 26}" y="124" {FONT} font-size="10.5" fill="{INK2}" text-anchor="middle">{k}</text>'
    for j, a in enumerate(arms):
        cx = x0 + j * (3 * cw + 10) + 1.5 * cw
        body += f'<rect x="{x0 + j * (3 * cw + 10)}" y="{top - 14}" width="{3 * cw - 2}" height="5" rx="2" fill="{ARMCOL[a]}"/>'
        short_ = {"discover-graph": "graph", "discover-loop": "loop"}.get(a, ARMNAME[a])
        body += f'<text x="{cx:.1f}" y="{top - 20}" {FONT} font-size="11.5" fill="{INK}" text-anchor="middle">{esc(short_)}</text>'
    y, last = top, None
    for it in items:
        if it["skill"] != last:
            y += 8
            body += f'<text x="24" y="{y + 10}" {FONT} font-size="12.5" font-weight="600" fill="{FOREST}">{it["skill"].replace("_", " ")}</text>'
            y += 16
            last = it["skill"]
        req = next((r["text"] for r in personas[it["persona"]].get("requests", []) if r["intent"] == it["skill"]), "")
        body += f'<text x="24" y="{y + 13}" {FONT} font-size="11.5" fill="{INK}"><title>{esc(req)}</title>{esc(it["persona"])} · {esc(req[:34])}…</text>'
        for j, a in enumerate(arms):
            for k, (mid, _) in enumerate(DMODELS):
                v = cell.get((it["id"], mid, a))
                x = x0 + j * (3 * cw + 10) + k * cw
                if v is None:
                    continue
                n, stop, ok = v
                body += f'<rect x="{x}" y="{y}" width="{cw - 2}" height="{rh - 3}" rx="2" fill="{ramp[min(n, 5)]}"><title>{esc(ARMNAME[a])} · {mid.split("/")[-1]}: {n} discovered ({stop})</title></rect>'
                if stop in ("length", "turn_limit", "error", "format"):
                    body += f'<text x="{x + (cw - 2) / 2:.1f}" y="{y + 12}" {FONT} font-size="10" fill="{INK2}" text-anchor="middle">×</text>'
        y += rh
    h = y + 40
    return frame(h, "Question by question", "Each of the 25 requests, answered five ways by three models",
                 body, "Hover a row for the full request; every row is in lab/results/QUESTIONS_DISCOVERY.md.")


def questions_md():
    items, personas, cell = _per_question()
    L = ["# C08 discovery: every question and how each setup did", "",
         "Discovered picks per request (passed ✓), per arm, for Qwen 4 35B · Nemotron 3.5 · Inkling 2 Mini. Generated by "
         "`lab/evals/figures.py` from the run files.", ""]
    for it in sorted(items, key=lambda i: (i["skill"], i["persona"])):
        p = personas[it["persona"]]
        req = next((r["text"] for r in p.get("requests", []) if r["intent"] == it["skill"]), "")
        L += [f"## {it['id']} · {it['skill'].replace('_', ' ')}", "", f"> {req}", "", f"*Curiosity:* {p['curiosity']}", "",
              "| arm | Qwen | Nemotron | Inkling |", "|---|---|---|---|"]
        for a in ARMCOL:
            row = []
            for mid, _ in DMODELS:
                v = cell.get((it["id"], mid, a))
                row.append("—" if v is None else f"{v[0]}{' ✓' if v[2] else ''}{' (' + v[1] + ')' if v[1] != 'answer' else ''}")
            L.append(f"| {ARMNAME[a]} | " + " | ".join(row) + " |")
        L.append("")
    (LAB / "results" / "QUESTIONS_DISCOVERY.md").write_text("\n".join(L) + "\n")


def _prog_diff(a, b):
    """What changed from program a to program b, in a few words."""
    import discover as D
    def heads(p_):
        for st in p_:
            if isinstance(st, dict) and st.get("op") in ("route", "reach", "from"):
                f = st.get("from") or st.get("station")
                f = f if isinstance(f, list) else [f]
                return st["op"] + ("" if st["op"] != "reach" else f" ×{len(f)}")
        return "?"
    def kinds(p_):
        return {D.cat_of(k) or k for st in p_ if isinstance(st, dict) and st.get("op") == "near" for k in (st.get("kinds") or [])}
    def words(p_):
        return {w for st in p_ if isinstance(st, dict) and st.get("op") == "match" for w in (st.get("words") or [])}
    ops = lambda p_: [st.get("op") for st in p_ if isinstance(st, dict)]  # noqa: E731
    out = []
    if heads(a) != heads(b):
        out.append(f"start: {heads(a)} → {heads(b)}")
    ka, kb = kinds(a), kinds(b)
    if kb - ka:
        out.append("+" + ", ".join(sorted(kb - ka))[:28])
    if ka - kb:
        out.append("−" + ", ".join(sorted(ka - kb))[:28])
    wa, wb = words(a), words(b)
    if wb != wa:
        out.append("match " + ", ".join(sorted(wb))[:26] if wb else "drops match")
    oa, ob = set(ops(a)), set(ops(b))
    for o in sorted(ob - oa - {"match"}):
        out.append(f"+{o}")
    for o in sorted(oa - ob - {"match"}):
        out.append(f"−{o}")
    return "; ".join(out) or "same steps, new limits"


def fig_discovery_iterations(model="qwen_qwen4-35b-a3b", tasks=("disc-p0-way_home", "disc-p0-meet")):
    """How the program and the loop iterate: each program in order, what it returned, what changed, then the picks."""
    import re as _re
    import discover as D
    sys.path.insert(0, str(LAB))
    from evals.programs_discovery import fmt
    colw, x_cols = (W - 60) / 2, (24, 24 + (W - 60) / 2 + 12)
    body, y0 = "", 96
    for task in tasks:
        it = next(i for i in json.loads((LAB / "data" / "baygeobench_discovery_candidates.json").read_text())["items"] if i["id"] == task)
        body += f'<text x="24" y="{y0}" {FONT} font-size="14.5" font-weight="600" fill="{FOREST}">{esc(task.split("-")[1])} · {esc(it["skill"].replace("_", " "))}</text>'
        y_end = y0
        for col, (arm, name) in enumerate((("discover-program", "program"), ("discover-loop", "program loop"))):
            x = x_cols[col]
            tf, rf = LAB / "traces" / f"openrouter__{model}__{arm}@discovery.jsonl", LAB / "results" / f"openrouter__{model}__{arm}@discovery.jsonl"
            t = next(t for t in map(json.loads, tf.read_text().splitlines()) if t.get("type") == "item" and t.get("id") == task)
            r = next(r for r in map(json.loads, rf.read_text().splitlines()) if r["id"] == task)
            calls = [e for e in t["events"] if e.get("type") == "tool" and e.get("name") == "discover"]
            y = y0 + 14
            body += f'<rect x="{x}" y="{y}" width="{colw:.1f}" height="6" rx="3" fill="{ARMCOL[arm]}"/>'
            body += f'<text x="{x}" y="{y + 24}" {FONT} font-size="13" font-weight="600" fill="{INK}">{name} · {len(calls)} programs</text>'
            y += 34
            prev = None
            for k, e in enumerate(calls[:7]):
                steps = (e.get("args") or {}).get("steps") or []
                try:
                    o = json.loads(e.get("output") or "{}")
                except json.JSONDecodeError:
                    o = {}
                res = f"✗ {str(o.get('error'))[:30]}" if o.get("error") else f"→ {o.get('count')} places" + (" ⚠" if o.get("warnings") else "")
                if prev is not None:
                    body += f'<text x="{x + 14}" y="{y + 11}" {FONT} font-size="10.5" fill="{OLIVE}">↓ {esc(_prog_diff(prev, steps)[:48])}</text>'
                    y += 16
                txt = " | ".join(fmt(st) for st in steps)
                lines = [txt[i:i + 44] for i in range(0, min(len(txt), 132), 44)]
                hh = 10 + 14 * len(lines) + 16
                body += f'<rect x="{x}" y="{y}" width="{colw:.1f}" height="{hh}" rx="7" fill="{SURF}" stroke="{ARMCOL[arm]}" stroke-width="1.2"/>'
                for li, line in enumerate(lines):
                    body += f'<text x="{x + 8}" y="{y + 16 + li * 14}" font-family="SF Mono, Menlo, Consolas, monospace" font-size="10" fill="{INK}">{esc(line)}</text>'
                body += f'<text x="{x + 8}" y="{y + hh - 6}" {FONT} font-size="11" font-weight="600" fill="{INK2}">{k + 1} {esc(res)}</text>'
                y += hh + 4
                if not o.get("error"):
                    prev = steps
            if len(calls) > 7:
                body += f'<text x="{x + 8}" y="{y + 12}" {FONT} font-size="11" fill="{INK2}">+{len(calls) - 7} more programs</text>'
                y += 18
            det = next((c.get("detail") for c in r.get("checks") or [] if c.get("check") == "picks"), []) or []
            picks = (r.get("answer") or {}).get("picks", []) if isinstance(r.get("answer"), dict) else []
            hyps = sorted({m.group(1).strip() for p_ in picks if isinstance(p_, dict) for m in [_re.search(r"[Ff]rom the (.{3,30}?) hypothesis", str(p_.get("why", "")))] if m})
            nd = sum(1 for d in det if d.get("status") == "discovered")
            body += f'<text x="{x}" y="{y + 16}" {FONT} font-size="12" font-weight="600" fill="{FOREST}">picks: {nd} of {len(det)} discovered</text>'
            y += 20
            if hyps:
                body += f'<text x="{x}" y="{y + 12}" {FONT} font-size="11" fill="{INK2}">hypotheses: {esc(", ".join(hyps)[:38])}{"…" if len(", ".join(hyps)) > 38 else ""}</text>'
                y += 16
            y_end = max(y_end, y)
        y0 = y_end + 34
    h = int(y0)
    return frame(h, "How the program and the loop iterate", "Qwen 4 35B: each program in order, what it returned, and what changed (↓)",
                 body, "⚠ = the engine warned that the program misses the request. ✗ = the engine rejected the program.")


def fig_discovery_picking():
    """How places get picked: where picks come from, and shown → picked share of discovered places."""
    PV = {tuple(k.split("|")): v for k, v in _disc_json().get("provenance", {}).items()}
    arms = [("discover-program", "program"), ("discover-loop", "program loop")]
    cats = [("first program", S1), ("a later program", S3), ("not shown by any program", S2)]
    top, x0, x1, rowh = 140, 150, W - 40, 28
    X = lambda v: x0 + (x1 - x0) * v  # noqa: E731
    body = f'<text x="24" y="86" {FONT} font-size="13.5" font-weight="600" fill="{FOREST}">Where each pick came from</text>'
    body += legend([(c, col, False) for c, col in cats], 24, 110)
    y = top
    for mid, ml in DMODELS:
        rows_ = [(a, n, PV.get((mid, a))) for a, n in arms if PV.get((mid, a), {}).get("picks")]
        if not rows_:
            continue
        body += f'<text x="24" y="{y + 4}" {FONT} font-size="13" font-weight="600" fill="{INK}">{esc(ml)}</text>'
        y += 10
        for a, n, v in rows_:
            body += f'<text x="{x0 - 8}" y="{y + 14}" {FONT} font-size="12.5" fill="{INK}" text-anchor="end">{n}</text>'
            x = x0
            for c, col in cats:
                w = (x1 - x0) * v["source"].get(c, 0)
                if w > 0.5:
                    body += f'<rect x="{x:.1f}" y="{y}" width="{max(0.5, w - 1.5):.1f}" height="18" rx="3" fill="{col}"><title>{c}: {v["source"].get(c, 0):.0%}</title></rect>'
                    if w > 30:
                        body += f'<text x="{x + 5:.1f}" y="{y + 13}" {FONT} font-size="11" fill="#ffffff">{v["source"][c]:.0%}</text>'
                x += w
            y += rowh - 4
        y += 12
    y += 16
    body += f'<text x="24" y="{y}" {FONT} font-size="13.5" font-weight="600" fill="{FOREST}">How well the model chooses: discovered share, shown → picked</text>'
    y += 24
    for g in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        gx = x0 + (x1 - x0) * (g - 0.5) / 0.5
        nrows = sum(1 for mid, _ in DMODELS for a, _ in arms if PV.get((mid, a), {}).get("discovered_share_shown") is not None)
        body += f'<line x1="{gx:.1f}" y1="{y - 6}" x2="{gx:.1f}" y2="{y + 6 + nrows * 22 - 10}" stroke="{LINE}"/>'
        body += f'<text x="{gx:.1f}" y="{y - 10}" {FONT} font-size="11" fill="{INK2}" text-anchor="middle">{g:.0%}</text>'
    XS = lambda v: x0 + (x1 - x0) * (max(0.5, v) - 0.5) / 0.5  # noqa: E731
    y += 6
    for mid, ml in DMODELS:
        for a, n in arms:
            v = PV.get((mid, a))
            if not v or v.get("discovered_share_shown") is None:
                continue
            a_, b_ = XS(v["discovered_share_shown"]), XS(v["discovered_share_picked"])
            body += f'<text x="{x0 - 8}" y="{y + 5}" {FONT} font-size="12" fill="{INK}" text-anchor="end">{esc(ml.split()[0])} · {n}</text>'
            body += f'<line x1="{a_:.1f}" y1="{y}" x2="{b_:.1f}" y2="{y}" stroke="{ARMCOL[a]}" stroke-width="2.5"/>'
            body += f'<circle cx="{a_:.1f}" cy="{y}" r="5" fill="{PAGE}" stroke="{ARMCOL[a]}" stroke-width="2"><title>shown: {v["discovered_share_shown"]:.0%}</title></circle>'
            body += f'<circle cx="{b_:.1f}" cy="{y}" r="6" fill="{ARMCOL[a]}"><title>picked: {v["discovered_share_picked"]:.0%}</title></circle>'
            y += 22
    h = y + 36
    return frame(h, "How places get picked", "The engine proposes (at most 15 per call); the model chooses",
                 body, "Ring: share of the places shown that count as discovered. Dot: share among the places picked.")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items, runs = life_rows()
    figs = {"capabilities.svg": fig_capabilities(items, runs), "ladder.svg": fig_ladder(items, runs), "efficiency.svg": fig_efficiency(),
            "behaviour.svg": fig_behaviour(items, runs), "bay_graph.svg": fig_graph()}
    if (LAB / "results" / "persona_profile.json").exists():
        figs["personas.svg"] = fig_personas()
    if (LAB / "results" / "analysis_discovery.json").exists():
        figs["discovery_status.svg"] = fig_discovery_status()
        figs["discovery_process.svg"] = fig_discovery_process()
        figs["discovery_programs.svg"] = fig_discovery_programs()
        figs["discovery_one_task.svg"] = fig_discovery_one_task()
        figs["discovery_traversal.svg"] = fig_discovery_traversal()
        figs["discovery_program_steps.svg"] = fig_program_steps()
        figs["discovery_questions.svg"] = fig_discovery_questions()
        figs["discovery_iterations.svg"] = fig_discovery_iterations()
        figs["discovery_picking.svg"] = fig_discovery_picking()
        questions_md()
        figs["discovery_calls.svg"] = fig_discovery_calls()
        jq = fig_discovery_judging()
        if jq:
            figs["discovery_judging.svg"] = jq
        if any(r.get("judge_n") for r in _disc().values()):
            figs["discovery_standing.svg"] = fig_discovery_standing()
            figs["discovery_profile.svg"] = fig_discovery_profile()
    for name, svg in figs.items():
        (OUT / name).write_text(svg)
    print("figures:", ", ".join(f"docs/figures/{n}" for n in figs))


if __name__ == "__main__":
    main()
