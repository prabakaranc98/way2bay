"""Export the discovery runs for the replay page (site/discovery/): every step of every agent, on the map.

    .venv/bin/python lab/evals/export_replay.py      # -> site/data/discovery_replay.json (no model calls)

Per model, setup (search, graph tools, program, loop) and request: each tool call as a step with a plain-words label,
the stations it touched, the places it showed the agent (each marked worth discovering or not, by the same checker), and
for the loop a branch number (its hypothesis, grouped by where it starts and what kinds it asks for); then the final
picks with the checker's status. Places and stations are indexed once, so the file stays small.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(LAB))

import discover as D  # noqa: E402
from evals.analyze_discovery import _places_in  # noqa: E402
from evals.verify_discover import _pick_status  # noqa: E402
from solver import index, matches, walk_min  # noqa: E402

MODELS = ["qwen_qwen4-35b-a3b", "nvidia_nemotron-3.5-lightning", "thinkingmachines_inkling-2-mini"]
ARMS = ["discover-search", "discover-bm25", "discover-dense", "discover-vector", "discover-kgrag", "discover-graph", "discover-program", "discover-loop"]
SHORT = lambda n: str(n or "?").replace(" BART", "").replace(" Caltrain", "").replace("Street", "St").split(" / ")[0]  # noqa: E731


def main():
    G = D.G.G()
    _, by_id, _ = index()
    items = {i["id"]: i for i in json.loads((LAB / "data" / "baygeobench_discovery_candidates.json").read_text())["items"]}
    personas = {p["id"]: p for p in json.loads((LAB / "data" / "discovery_personas.json").read_text())["personas"]}
    st_ids, st_list, pl_ids, pl_list = {}, [], {}, []

    def sidx(s):
        if s["id"] not in st_ids:
            st_ids[s["id"]] = len(st_list)
            st_list.append([round(s["lon"], 5), round(s["lat"], 5), s["name"]])
        return st_ids[s["id"]]

    def pidx(m):
        key = str(m["id"])
        if key not in pl_ids:
            pl_ids[key] = len(pl_list)
            pl_list.append([round(m["lon"], 5), round(m["lat"], 5), m["name"], m.get("cat")])
        return pl_ids[key]

    def resolve(name, station):
        st = D.station(station) if station else None
        ms = [m for m in matches(name) if m["kind"] in ("place", "essential")]
        if st and ms:
            ms = sorted(ms, key=lambda m: walk_min(st, m))
        return ms[0] if ms else None

    tasks = []
    for tid, it in items.items():
        p = personas[it["persona"]]
        req = next((r["text"] for r in p.get("requests", []) if r["intent"] == it["skill"]), "")
        tasks.append({"id": tid, "persona": it["persona"], "intent": it["skill"], "request": req, "curiosity": p.get("curiosity"),
                      "allowed": [sidx(s) for s in (D.station(n) for n in it["verify"]["stations"]) if s]})
    runs = {}
    for m in MODELS:
        for arm in ARMS:
            tf, rf = LAB / "traces" / f"openrouter__{m}__{arm}@discovery.jsonl", LAB / "results" / f"openrouter__{m}__{arm}@discovery.jsonl"
            if not tf.exists() or not rf.exists():
                continue
            rows = {r["id"]: r for r in map(json.loads, rf.read_text().splitlines())}
            for t in map(json.loads, tf.read_text().splitlines()):
                if t.get("type") != "item" or t["id"] not in items:
                    continue
                v = items[t["id"]]["verify"]
                allowed = [s for s in (D.station(n) for n in v["stations"]) if s]
                steps, branches = [], {}
                for e in t["events"]:
                    if e.get("type") != "tool":
                        continue
                    a, name = e.get("args") or {}, e.get("name")
                    try:
                        o = json.loads(e.get("output") or "{}")
                    except json.JSONDecodeError:
                        o = {}
                    o = o if isinstance(o, dict) else {}
                    step = {"stations": [], "places": [], "error": bool(o.get("error"))}
                    if name == "discover":
                        prog = a.get("steps") or []
                        ex = D.execute(prog)
                        if "error" not in ex:
                            step["stations"] = [sidx(G["stations"][sid]) for sid in list(ex["stations"])[:60]]
                        head = next((s for s in prog if isinstance(s, dict) and s.get("op") in ("route", "reach", "from")), {})
                        kinds = sorted({(D.cat_of(k) or k) for s in prog if isinstance(s, dict) and s.get("op") == "near" for k in (s.get("kinds") or [])})
                        filt = [s.get("op").replace("_", " ") for s in prog if isinstance(s, dict) and s.get("op") in ("exclude", "long_tail", "match")]
                        if head.get("op") == "route":
                            where = f"on the way {SHORT(head.get('from'))} → {SHORT(head.get('to'))}"
                        elif head.get("op") == "reach":
                            f = head.get("from") if isinstance(head.get("from"), list) else [head.get("from")]
                            where = f"where {' and '.join(SHORT(x) for x in f)} can reach in {head.get('max_minutes')} min" if len(f) > 1 else f"within {head.get('max_minutes')} min of {SHORT(f[0])}"
                        elif head.get("op") == "from":
                            where = f"around {SHORT(head.get('station'))}"
                        else:
                            where = "?"
                        step["label"] = where + (f" · {', '.join(k.replace('_', ' ') for k in kinds[:4])}" if kinds else "") + (f" · {', '.join(filt)}" if filt else " · no filters")
                        step["kind"] = "program"
                        bkey = (where if arm == "discover-loop" else "all", tuple(kinds) if arm == "discover-loop" else ())
                        step["branch"] = branches.setdefault(bkey, len(branches))
                        step["count"] = o.get("count")
                    elif name == "search_places":
                        anc = D.station(a.get("near")) if a.get("near") else None
                        if anc:
                            step["stations"] = [sidx(anc)]
                        step["label"] = f"search “{a.get('query')}”" + (f" near {SHORT(a.get('near'))}" if a.get("near") else " anywhere")
                        step["kind"] = "search"
                        step["count"] = o.get("count")
                    elif name in ("semantic_search", "bm25_search", "dense_search", "kg_retrieve"):
                        anc = D.station(a.get("near") or a.get("from_station")) if (a.get("near") or a.get("from_station")) else None
                        if anc:
                            step["stations"] = [sidx(anc)]
                        lab_ = {"semantic_search": "hybrid search", "bm25_search": "BM25", "dense_search": "dense search", "kg_retrieve": "KG retrieve"}[name]
                        step["label"] = f"{lab_} “{a.get('query')}”" + (f" from {SHORT(a.get('from_station'))} ≤{a.get('max_minutes', 30)} min" if a.get("from_station") else
                                                                       f" near {SHORT(a.get('near'))}" if a.get("near") else " anywhere")
                        step["kind"] = "search"
                        step["count"] = o.get("count")
                    elif name.startswith("graph_"):
                        s_ = D.station(a.get("node") or a.get("name") or a.get("from_station"))
                        if s_:
                            step["stations"] = [sidx(s_)]
                        if name == "graph_route" and D.station(a.get("to_station")):
                            step["stations"].append(sidx(D.station(a.get("to_station"))))
                        rel = a.get("relation") or ""
                        step["label"] = {"graph_node": "look up", "graph_neighbors": f"{rel} of", "graph_route": "route from", "graph_reach": "reach from"}.get(name, name) + \
                            f" {SHORT(a.get('node') or a.get('name') or a.get('from_station'))}" + (f" → {SHORT(a.get('to_station'))}" if name == "graph_route" else "") + \
                            (f" ({a.get('kind')})" if a.get("kind") else "")
                        step["kind"] = "hop"
                        step["count"] = o.get("count")
                    else:
                        continue
                    for nm, st in _places_in(name, e.get("output"))[:25]:
                        mm = resolve(nm, st)
                        if mm:
                            d = _pick_status({"name": nm, "station": st}, v, allowed, set())
                            step["places"].append([pidx(mm), 1 if d.get("status") == "discovered" else 0])
                    steps.append(step)
                r = rows.get(t["id"], {})
                det = next((c.get("detail") for c in r.get("checks") or [] if c.get("check") == "picks"), []) or []
                picks = []
                for d in det:
                    mm = by_id.get(d.get("id")) if d.get("id") else resolve(d.get("name"), d.get("station"))
                    picks.append([pidx(mm) if mm else None, d.get("name"), d.get("status")])
                runs.setdefault(m, {}).setdefault(arm, {})[t["id"]] = {"steps": steps[:40], "picks": picks, "stop": r.get("stop"),
                                                                      "passed": bool(r.get("correct"))}
    # the evaluator agents' verdicts: per model, setup and request, each judge's 1-5 scores (mean of both orders) and its critique
    judges = {}
    jf = LAB / "results" / "judge_discovery.jsonl"
    for j in (map(json.loads, jf.read_text().splitlines()) if jf.exists() else []):
        m = j["agent_model"].split(":", 1)[1].replace("/", "_")
        for arm, sc in (j.get("scores") or {}).items():
            if arm not in ARMS:
                continue
            d = judges.setdefault(m, {}).setdefault(arm, {}).setdefault(j["task"], {}).setdefault(j["judge"], {"n": 0, "set": j.get("set", "main"), "sum": {}, "why": []})
            d["n"] += 1
            for k in ("curiosity", "fit", "surprise", "explanation"):
                d["sum"][k] = d["sum"].get(k, 0) + sc[k]
            if sc.get("rationale") and len(d["why"]) < 2:
                d["why"].append(sc["rationale"][:300])
    for m in judges.values():
        for arm in m.values():
            for task in arm.values():
                for jn, d in task.items():
                    task[jn] = {"scores": {k: round(v / d["n"], 2) for k, v in d["sum"].items()}, "n": d["n"], "set": d["set"], "why": d["why"]}
    out = {"note": "C08 discovery runs for the replay page; generated by lab/evals/export_replay.py from the traces",
           "judges": judges,
           "judge_names": {"anthropic/claude-haiku-5.5": "Claude Haiku 5.5", "deepseek/deepseek-v4.1-flash-1017": "DeepSeek V4.1 Flash"},
           "models": {"qwen_qwen4-35b-a3b": "Qwen 4 35B", "nvidia_nemotron-3.5-lightning": "Nemotron 3.5", "thinkingmachines_inkling-2-mini": "Inkling 2 Mini"},
           "arms": {"discover-search": "keyword search", "discover-bm25": "BM25 search", "discover-dense": "dense search", "discover-vector": "hybrid search",
                    "discover-kgrag": "knowledge-graph RAG", "discover-graph": "graph tools", "discover-program": "graph program", "discover-loop": "program loop"},
           "stations": st_list, "places": pl_list, "tasks": tasks, "runs": runs}
    path = ROOT / "site" / "data" / "discovery_replay.json"
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size // 1024} kB · {len(pl_list)} places · {len(st_list)} stations · {len(tasks)} tasks")


if __name__ == "__main__":
    main()
