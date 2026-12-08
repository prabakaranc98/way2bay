"""Deterministic compiler from personas to discovery tasks (C08). No LLM decides anything here.

A persona (written by the persona designer, lab/agents/evaluator/personas.py, or by the owner) becomes up to three tasks,
one per intent. For each, the compiler computes from the data, with the same engine the agents call (lab/discover.py):
  stations   the stations the request allows: route(weekly -> home), reach(home, ride), reach([home, friend], ride)
  known      the places of the persona's kinds within a 10-minute walk of home (what they walk past already)
  lookup     what a search box returns for the literal request: each liked kind near each station the person names,
             top 10, by the same `search` the search arm calls
  pool       the places that would count as discovered (fit the request, not known, not lookup)
  reference  a program's answer, re-checked by the checker (lab/evals/verify_discover.py)
and appends the limits the checker enforces to the persona's own words, so the task states every rule it is graded by.

A task is dropped, with the reason kept for review, when a station or kind does not resolve, the request allows fewer
than 3 stations, fewer than 5 places are discoverable, the request names a place in the pool (a leak), the persona
duplicates one already kept, or the reference fails the checker.
"""
from __future__ import annotations

import discover as D
import geo
import graph as G
from solver import matches

PROTOCOL = {  # stated before any run (2026-12-07); copied into the bench file, which is what the checker reads
    "know_walk_min": 10.0,    # "known" = places of their kinds within this walk of the home station
    "lookup_top_k": 10,       # "lookup" = this many search results per liked kind per named station
    "min_valid": 3,           # a task passes with at least this many picks that fit the request ...
    "min_discovered": 2,      # ... and at least this many neither known nor lookup
    "min_pool": 5,            # a task is kept only if this many places could count as discovered
    "min_stations": 3,        # ... and the request allows at least this many stations
    "walk_tolerance_min": 0.5,
}
KNOW_WALK = PROTOCOL["know_walk_min"]
FORMAT = ('Give 3 to 5 different picks. Answer with {"answer": {"picks": [{"name": "<exact place name>", "station": "<the station you walk from>", '
          '"why": "<one line: why this fits me>"}]}, "confidence": 0-1}.')
RULES = "Use BART and Caltrain only (riding minutes as in the weekday timetable; the two connect at Millbrae by a short walk)."


def words(kinds):
    w = [k.replace("_", " ") for k in kinds]
    return ", ".join(w[:-1]) + f" and {w[-1]}" if len(w) > 1 else w[0]


def resolve(p: dict) -> tuple[dict | None, list[str]]:
    """Exact station names and data kinds, or the problems."""
    probs, q = [], dict(p)
    for key in ("home_station", "friend_station"):
        s = D.station(p.get(key))
        if s:
            q[key] = s["name"]
        else:
            probs.append(f"{key} {p.get(key)!r} is not a station")
    weekly = []
    for w in p.get("weekly") or []:
        s = D.station(w.get("station"))
        if s:
            weekly.append({**w, "station": s["name"]})
        else:
            probs.append(f"weekly station {w.get('station')!r} is not a station")
    q["weekly"] = weekly
    cats = [D.cat_of(k) for k in p.get("likes") or []]
    probs += [f"like {k!r} is not a kind" for k, c in zip(p.get("likes") or [], cats) if not c]
    q["likes"] = list(dict.fromkeys(c for c in cats if c))
    return (None if probs else q), probs


def known(p):
    h = D.station(p["home_station"])
    return sorted({str(t["id"]) for t, w in G.G()["station_near"].get(h["id"], []) if w <= KNOW_WALK and t["cat"] in p["likes"]})


def lookup(p, named):
    out = set()
    for st in named:
        for k in p["likes"]:
            out |= {str(t["id"]) for _, _, _, t in D.search(k, D.station(st), p["walk_max"])[: PROTOCOL["lookup_top_k"]]}
    return sorted(out)


def plan(p, intent):
    """The request's station set as a program head, the stations the person names, and the limits in words."""
    home, wk = p["home_station"], p["weekly"][0]
    if intent == "way_home":
        return ([{"op": "route", "from": wk["station"], "to": home}], [wk["station"], home],
                f"the way home is from {wk['place']} ({wk['station']}) to {home}")
    if intent == "outing":
        return ([{"op": "reach", "from": [home], "max_minutes": p["ride_max"]}, {"op": "exclude", "names": [home]}], [home],
                f"I ride at most {p['ride_max']} minutes from {home}")
    return ([{"op": "reach", "from": [home, p["friend_station"]], "max_minutes": p["ride_max"]}], [home, p["friend_station"]],
            f"my friend lives near {p['friend_station']}; each of us rides at most {p['ride_max']} minutes")


def task_text(p, req, limits):
    week = "; ".join(f"{w['day']} at {w['place']} ({w['station']})" for w in p["weekly"])
    cur = f"Something I keep wondering: {p['curiosity']}\n\n" if p.get("curiosity") else ""
    return (f"{p['about']}\n\n{cur}{req}\n\nThe limits (if my words and these differ, these hold): I live near {p['home_station']}; {week}; "
            f"{limits}. I like {words(p['likes'])}. I walk at most {p['walk_max']} minutes from a station. I already know the places "
            f"within a {KNOW_WALK:g}-minute walk of my home station. {RULES} {FORMAT}")


def compile_persona(p: dict, kept_personas: list[dict]) -> tuple[list[dict], list[dict]]:
    from evals.verify_discover import check
    q, probs = resolve(p)
    if not q:
        return [], [{"persona": p.get("id"), "intent": "*", "why": "; ".join(probs)}]
    sig = (q["home_station"], tuple(sorted(q["likes"])))
    if any((k["home_station"], tuple(sorted(k["likes"]))) == sig for k in kept_personas if k.get("id") != q.get("id")):
        return [], [{"persona": q["id"], "intent": "*", "why": "duplicate home and tastes"}]
    items, dropped, kn = [], [], known(q)
    reqs = {r["intent"]: r["text"] for r in q.get("requests") or []}
    for intent in ("way_home", "outing", "meet"):
        if intent not in reqs:
            dropped.append({"persona": q["id"], "intent": intent, "why": "no request"}); continue
        head, named, limits = plan(q, intent)
        ex = D.execute(head)
        if "error" in ex or len(ex["stations"]) < PROTOCOL["min_stations"]:
            dropped.append({"persona": q["id"], "intent": intent, "why": ex.get("error") or f"{len(ex['stations'])} stations allowed"}); continue
        stations = [G.G()["stations"][sid]["name"] for sid in ex["stations"]]
        lk = lookup(q, named)
        near = head + [{"op": "near", "kinds": q["likes"], "max_walk": q["walk_max"]}]
        reach = D.execute(near)["places"]
        pool = [x for x in reach if str(x["t"]["id"]) not in set(kn) | set(lk)]
        req_words = f" {geo.norm(reqs[intent])} "
        leak = [x["t"]["name"] for x in pool if len(geo.norm(x["t"]["name"]).split()) >= 2 and D.cat_of(x["t"]["name"]) is None
                and f" {geo.norm(x['t']['name'])} " in req_words]  # a distinctive name, as whole words; a kind word is not a leak
        common = [x["t"]["name"] for x in reach if len([m for m in matches(x["t"]["name"]) if m["kind"] in ("place", "essential")]) > 3]
        # the reference is an existence proof (a valid, discovering answer exists), not a gold: discovery has no single answer
        for per in (1, 2, 3):
            ref = D.run(near + [{"op": "exclude", "near_station": q["home_station"], "max_walk": KNOW_WALK}, {"op": "long_tail"},
                                {"op": "exclude", "names": sorted(set(common) | {x["t"]["name"] for x in reach if str(x["t"]["id"]) in set(lk)})},
                                {"op": "diversify", "by": "station", "per": per}, {"op": "limit", "n": 5}])
            if len(ref.get("results", [])) >= PROTOCOL["min_valid"]:
                break
        picks = [{"name": r["name"], "station": r["station"], "why": r["path"]} for r in ref.get("results", [])]
        item = {"id": f"disc-{q['id']}-{intent}", "skill": intent, "persona": q["id"], "tier": 2 if intent == "way_home" else 3,
                "text": task_text(q, reqs[intent], limits), "answer_type": "plan", "gold": {"picks": picks}, "reference": {"picks": picks},
                "verify": {"family": "discover", "intent": intent, "stations": stations, "kinds": q["likes"], "walk_max": q["walk_max"],
                           "known": kn, "lookup": lk, "pool": len(pool), "min_valid": PROTOCOL["min_valid"],
                           "min_discovered": PROTOCOL["min_discovered"], "walk_tolerance_min": PROTOCOL["walk_tolerance_min"]},
                "reference_program": ref.get("program")}
        ok, checks = check(item, item["reference"])
        why = ("leak: " + ", ".join(leak[:3])) if leak else f"pool {len(pool)} < {PROTOCOL['min_pool']}" if len(pool) < PROTOCOL["min_pool"] else None if ok else \
              "reference fails: " + "; ".join(c["note"] for c in checks if not c["ok"])
        if why:
            dropped.append({"persona": q["id"], "intent": intent, "why": why}); continue
        items.append(item)
    return items, dropped


# ------------------------------------------------------------------ v2: request · profile and priorities · house rules
def compile_v2(bench: dict, personas: dict, profiles: dict) -> dict:
    """The same tasks, checker and gold in three parts (lab/PRACTICES.md, the task redesign): the request is the persona's
    own words (written by the persona designer), the profile is the prose an assistant keeps about them (written by the
    profile writer and fact-checked, lab/evals/write_requests.py), the priorities hold their curiosity and this request's
    limits, and the house rules are stated once. Tasks whose persona has no checked profile are left out."""
    out = []
    for it in bench["items"]:
        p = personas.get(it["persona"])
        prof = profiles.get(it["persona"], {}).get("profile")
        if not p or not prof:
            continue
        req = next((r["text"] for r in p.get("requests") or [] if r["intent"] == it["skill"]), None)
        if not req:
            continue
        _, _, limits = plan(p, it["skill"])
        prio = ((f"Something they keep wondering: {p['curiosity']} " if p.get("curiosity") else "") +
                f"They already know the places within a {KNOW_WALK:g}-minute walk of their home station. For this request: {limits}.")
        out.append({**{k: v for k, v in it.items() if k != "text"}, "id": it["id"].replace("disc-", "disc2-"),
                    "text": f"{req}\n\n{FORMAT}", "request": req, "profile": prof, "priorities": prio, "assumptions": RULES})
    return {**{k: v for k, v in bench.items() if k != "items"}, "name": "BayGeoBench-discovery2", "version": "discovery-0.2-candidates",
            "format": "request (the persona's words) · profile and priorities (context the agent reads) · house rules (once)",
            "n": len(out), "items": out}
