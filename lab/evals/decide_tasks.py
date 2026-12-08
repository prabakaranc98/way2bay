"""Decision tasks with a Pareto frontier (way2bay-Bench "Decision" and "Fellowship" families), compiled from the personas.

    .venv/bin/python lab/evals/decide_tasks.py    # -> lab/data/baygeobench_decide_candidates.json + BAYGEOBENCH_DECIDE.md

Each persona (lab/data/discovery_personas.json, written by the persona designer agent) gets up to three requests:
  live           pick a station to live near: weekly riding minutes home (min), liked places within their walk (max),
                 essentials within 10 minutes (max); every weekly ride at most ride_max + 15 minutes
  live_frontier  list every station no other beats on all three
  meet           pick a station to meet a friend: the longer of the two rides (min, fairness), the total ride (min),
                 liked places within their walk (max); each ride at most ride_max minutes
Objectives come from the persona's own structure; every candidate's scores and the frontier are computed by the same engine
the agents can call (lab/discover.py: reach, count_near, pareto), and stored with the task so the gold is visible. Kept only
when there is a real trade-off: at least 5 feasible stations and a frontier of 2 to 10.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

import discover as D  # noqa: E402

SEED = 20261208
ESSENTIALS = ["grocery", "pharmacy", "laundry"]
RULES = ("Riding minutes: the weekday timetable (07-10 median), BART and Caltrain only, changing at Millbrae by a short walk. "
         "Walking minutes: straight line × 1.3 at 80 m per minute.")


def words(kinds):
    w = [k.replace("_", " ") for k in kinds]
    return ", ".join(w[:-1]) + f" and {w[-1]}" if len(w) > 1 else w[0]


def table(prog, objectives):
    """All feasible candidates with their scores (before pareto), and the frontier (after)."""
    allc = D.execute(prog)
    front = D.execute(prog + [{"op": "pareto", "objectives": objectives}])
    G = D.G.G()["stations"]
    def row(sid, sv):
        each = sv.get("each") or {}
        vals = {"ride": round(sv["ride"], 1), "ride_total": round(sum(each.values()) if each else sv["ride"], 1), **(sv.get("attrs") or {})}
        return {"station": G[sid]["name"], **{k: vals[k] for k in objectives}}
    cands = [row(sid, sv) for sid, sv in allc["stations"].items()]
    return cands, sorted(G[sid]["name"] for sid in front["stations"])


def compile_persona(p):
    likes, w = p["likes"], p["walk_max"]
    weekly = [x["station"] for x in p["weekly"]]
    out = []
    cap = p["ride_max"] + 15
    live_prog = [{"op": "reach", "from": weekly, "max_minutes": cap},
                 {"op": "count_near", "kinds": likes, "max_walk": w, "as": "liked"},
                 {"op": "count_near", "kinds": ESSENTIALS, "max_walk": 10, "as": "essentials"},
                 {"op": "keep", "at_least": {"liked": 1, "essentials": 1}}]
    live_obj = {"ride_total": "min", "liked": "max", "essentials": "max"}
    wk = "; ".join(f"{x['place']} on {x['day']} ({x['station']})" for x in p["weekly"])
    base = (f"{p['about']}\n\nI'm deciding where to live, near a BART or Caltrain station. What matters to me: the riding time "
            f"home from my weekly places ({wk}), added up; the {words(likes)} within a {w}-minute walk of the station; and "
            f"everyday essentials (a grocery, a pharmacy, a laundromat) within a 10-minute walk. No weekly ride home may take "
            f"more than {cap} minutes, and the station needs at least one place I like and one essential within those walks. {RULES}")
    meet_prog = [{"op": "reach", "from": [p["home_station"], p["friend_station"]], "max_minutes": p["ride_max"]},
                 {"op": "count_near", "kinds": likes, "max_walk": w, "as": "liked"},
                 {"op": "keep", "at_least": {"liked": 1}}]
    meet_obj = {"ride": "min", "ride_total": "min", "liked": "max"}
    for intent, prog, obj, text, fmt in [
        ("live", live_prog, live_obj, base + ' Pick one station and say what you traded off. Answer with {"answer": {"choice": '
         '"<station>", "traded_off": "<one line>"}, "confidence": 0-1}.', "choice"),
        ("live_frontier", live_prog, live_obj, base + " List every station that no other station beats on all three (shorter "
         'weekly riding, more of the places I like, more essentials). Answer with {"answer": {"options": ["<station>", ...]}, '
         '"confidence": 0-1}.', "options"),
        ("meet", meet_prog, meet_obj, f"{p['about']}\n\nA friend lives near {p['friend_station']}; I live near {p['home_station']}. "
         f"Where should we meet, at a BART or Caltrain station? What matters: that neither of us rides too long (the longer "
         f"of our two rides), our total riding time, and the {words(likes)} within a {w}-minute walk of the station. Each ride "
         f"at most {p['ride_max']} minutes, and at least one place we'd like within that walk. {RULES} Pick one station and say what you traded off. Answer with "
         '{"answer": {"choice": "<station>", "traded_off": "<one line>"}, "confidence": 0-1}.', "choice")]:
        cands, front = table(prog, obj)
        item = {"id": f"decide-{p['id']}-{intent}", "family": "fellowship" if intent == "meet" else "decision", "skill": intent,
                "persona": p["id"], "text": text, "answer_type": "plan", "gold": {"frontier": front},
                "reference": {"choice": front[0]} if fmt == "choice" else {"options": front},
                "verify": {"family": "decide", "format": fmt, "objectives": obj, "candidates": cands, "frontier": front},
                "reference_program": prog + [{"op": "pareto", "objectives": obj}]}
        ok = len(cands) >= 5 and 2 <= len(front) <= 10
        out.append((item, ok, f"{len(cands)} feasible, frontier {len(front)}"))
    return out


# ------------------------------------------------------------------ v2: request · profile · assumptions
JUDGED = ("How a choice is judged: the things that matter carry no weights; a good choice is any station that no other "
          "station beats on every one of them at once (a Pareto choice), and a list of options should hold exactly those "
          "stations. Places someone likes are the kinds in their profile, within their walking limit of the station.")
FORMATS = {"choice": 'Answer with {"answer": {"choice": "<station>", "traded_off": "<one line>"}, "confidence": 0-1}.',
           "options": 'Answer with {"answer": {"options": ["<station>", ...]}, "confidence": 0-1}.'}


def profile_text(p, cap):
    """The person's saved profile, as an assistant would hold it: facts, not a request."""
    wk = "; ".join(f"{x['place']} ({x['station']}), {x['day']}" for x in p["weekly"])
    return (f"{p['about']} Lives near {p['home_station']}. Weekly places: {wk}. Likes: {words(p['likes'])}. "
            f"Walks at most {p['walk_max']} minutes from a station. Rides at most {p['ride_max']} minutes for an outing, and at "
            f"most {cap} minutes home from a weekly place.")


def compile_v2(p):
    """The same checkable core as compile_persona (candidates, objectives, frontier, checker), with the task in three parts:
    the person's saved profile (read by the agent as context), the house rules the checker uses (stated once), and what
    the request must convey (objectives in plain words). The request itself is written by the request writer agent
    (lab/evals/write_requests.py); until then `text` is empty."""
    cap = p["ride_max"] + 15
    prof = profile_text(p, cap)
    live_need = {"situation": "choosing where to live, near a BART or Caltrain station",
                 "objectives": ["less riding time home from my weekly places, added up", "more of the places I like within my walk",
                                "everyday essentials (grocery, pharmacy, laundromat) within ten minutes' walk",
                                "at least one place I like and one essential near the station"]}
    needs = {"live": {**live_need, "decision": "pick one station and say what I gave up"},
             "live_frontier": {**live_need, "decision": "list every station worth considering: those no other station beats on all three"},
             "meet": {"situation": f"meeting a friend who lives near {p['friend_station']}",
                      "decision": "pick one station to meet at and say what we gave up",
                      "objectives": ["neither of us rides too long (the longer of our two rides)", "our total riding time",
                                     "places I like within my walk of the station (my tastes, not my friend's)", "at least one such place"],
                      "not_in_profile": f"the friend lives near {p['friend_station']}"}}
    out = []
    for item, ok, why in compile_persona(p):
        it = dict(item)
        sk = it["skill"]
        it.update(id=it["id"].replace("decide-", "decide2-"), text=None, profile=prof, assumptions=RULES + " " + JUDGED, need=needs[sk],
                  answer_format=FORMATS[it["verify"]["format"]])
        out.append((it, ok, why))
    return out


def main_v2():
    from evals.verify_decide import check
    personas = json.loads((LAB / "data" / "discovery_personas.json").read_text())["personas"]
    items = [it for p in personas for it, ok, _ in compile_v2(p) if ok and check(it, it["reference"])[0]]
    bench = {"name": "BayGeoBench-decide2", "version": "decide-0.2-skeleton", "frozen": None, "seed": SEED,
             "format": "request (the person's words, by the request writer) · profile (context the agent reads) · assumptions (house rules, once)",
             "skills": {k: sum(1 for i in items if i["skill"] == k) for k in ("live", "live_frontier", "meet")}, "n": len(items), "items": items}
    (LAB / "data" / "baygeobench_decide_v2_skeleton.json").write_text(json.dumps(bench, indent=1))
    print(f"{len(items)} skeleton tasks -> lab/data/baygeobench_decide_v2_skeleton.json (requests to be written by write_requests.py)")


def main():
    if "--v2" in sys.argv:
        return main_v2()
    from evals.verify_decide import check
    personas = json.loads((LAB / "data" / "discovery_personas.json").read_text())["personas"]
    items, dropped = [], []
    for p in personas:
        for it, ok, why in compile_persona(p):
            if ok and check(it, it["reference"])[0]:
                items.append(it)
            else:
                dropped.append((it["id"], why))
    bench = {"name": "BayGeoBench-decide", "version": "decide-0.1-candidates", "frozen": None, "seed": SEED,
             "curation": "objectives from each persona's structure; candidates, scores and the Pareto frontier computed by the "
                         "engine and stored per task; kept with 5+ feasible stations and a frontier of 2-10",
             "skills": {k: sum(1 for i in items if i["skill"] == k) for k in ("live", "live_frontier", "meet")}, "n": len(items), "items": items}
    (LAB / "data" / "baygeobench_decide_candidates.json").write_text(json.dumps(bench, indent=1))
    L = ["# way2bay-Bench decision tasks (candidates)", "", f"{len(items)} kept, {len(dropped)} dropped. Generated by "
         "`lab/evals/decide_tasks.py`; checked by `lab/evals/verify_decide.py`.", "",
         "| id | feasible stations | frontier (no other station beats these on every objective) |", "|---|---|---|"]
    for it in items:
        L.append(f"| {it['id']} | {len(it['verify']['candidates'])} | {'; '.join(it['verify']['frontier'])} |")
    L += ["", "Dropped: " + "; ".join(f"{i} ({w})" for i, w in dropped), "", "## One task as the agent sees it", "", "```", items[0]["text"], "```"]
    (LAB / "data" / "BAYGEOBENCH_DECIDE.md").write_text("\n".join(L) + "\n")
    print(f"{len(items)} kept, {len(dropped)} dropped; {bench['skills']}")


if __name__ == "__main__":
    main()
