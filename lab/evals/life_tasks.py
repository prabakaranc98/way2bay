"""Generate life tasks (C03) from templates by sampling the published data with a fixed seed.

    .venv/bin/python lab/evals/life_tasks.py [--per-family 8] [--seed 20261207]
    -> lab/data/baygeobench_life_candidates.json

Each instance is kept only if the generator finds a reference solution and every checker passes it (the
reference also feeds the free oracle check). Several answers can pass; the checkers, not the reference, grade.
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

import geo  # noqa: E402
from evals.verify import check  # noqa: E402
from solver import good_name, index, walk_min  # noqa: E402

OUT = LAB / "data" / "baygeobench_life_candidates.json"
FMT_STOPS = ('Answer with {"answer": {"stops": [{"name": "...", "id": "..."}, ...]}, "confidence": 0-1}, '
             "giving the id whenever a tool showed one.")
DECLINE = " If the data cannot answer this, say so in the answer instead."
WALKDEF = "Walking minutes = straight-line distance × 1.3 at 80 m per minute."


def records(kind=None, cat=None):
    by_name, _, _ = index()
    seen, out = set(), []
    for rs in by_name.values():
        for r in rs:
            if id(r) in seen:
                continue
            seen.add(id(r))
            if (kind is None or r["kind"] == kind) and (cat is None or r["cat"] == cat):
                out.append(r)
    return out


def sf_core_stations():
    return [s for s in records("station") if 37.70 < s["lat"] < 37.81 and -122.52 < s["lon"] < -122.38]


WORD = {"stage": "theater or music venue", "books": "bookshop", "cafe": "café", "viewpoint": "viewpoint", "park": "park", "museum": "museum", "gallery": "art gallery",
        "library": "library", "artwork": "piece of public art", "bakery": "bakery", "historic": "historic site", "grocery": "grocery store",
        "pharmacy": "pharmacy", "laundry": "laundromat", "gym": "gym"}
EXPERIENCE = ["museum", "gallery", "park", "viewpoint", "landmark", "attraction", "historic", "library", "stage", "books", "artwork", "peak", "observatory"]


def label(r):
    return {"name": r["name"], "id": r["id"]}


# ------------------------------------------------------------------ families
def explore(rng):
    cats = ["books", "cafe", "viewpoint", "park", "museum", "gallery", "library", "artwork", "bakery", "historic"]
    st = rng.choice(sf_core_stations())
    k = rng.choice([2, 3, 3])
    need = rng.sample(cats, k)
    leg = rng.choice([10, 12, 15])
    total = int(round(leg * k * 0.85))
    pools = {c: sorted([p for p in records("place", c) if good_name(p) and walk_min(st, p) <= leg * k], key=lambda p: walk_min(st, p))[:25] for c in need}
    for order in itertools.permutations(need):
        def dfs(prev, i, path, spent):
            if i == len(order):
                return path
            for p in sorted(pools[order[i]], key=lambda p: walk_min(prev, p))[:6]:
                w = walk_min(prev, p)
                if w <= leg and spent + w <= total and p not in path:
                    r = dfs(p, i + 1, path + [p], spent + w)
                    if r:
                        return r
            return None
        sol = dfs(st, 0, [], 0.0)
        if sol:
            art = lambda w: ("an " if w[0] in "aeiou" else "a ") + w  # noqa: E731
            kinds = ", ".join(art(WORD[c]) for c in need[:-1]) + f" and {art(WORD[need[-1]])}"
            return {"text": f"Starting from {st['name']}, plan a walk that visits {kinds} (in any order you choose; the walk ends at "
                            f"the last stop). No leg may be longer than {leg} walking minutes, and the whole walk at most {total}. "
                            f"{WALKDEF} Use places in way2bay's data. {FMT_STOPS}{DECLINE}",
                    "verify": {"family": "explore", "anchor": st, "categories": need, "kinds": ["place"], "leg_max": leg, "total_max": total},
                    "reference": {"stops": [label(p) for p in sol]}}
    return None


def living(rng):
    st = rng.choice(sf_core_stations())
    need = rng.choice([["grocery", "pharmacy"], ["grocery", "pharmacy", "laundry"], ["grocery", "pharmacy", "laundry", "gym"]])
    leg = rng.choice([8, 10, 12])
    sol = []
    for c in need:
        pool = [r for r in records("essential", c) if walk_min(st, r) <= leg]
        if not pool:
            return None
        sol.append(min(pool, key=lambda r: walk_min(st, r)))
    return {"text": f"I'm moving to a place right by {st['name']}. Name one {', one '.join(WORD[c] for c in need[:-1])} and one {WORD[need[-1]]}, each within {leg} "
                    f"walking minutes of {st['name']}. {WALKDEF} Use the essentials in way2bay's data (OpenStreetMap). {FMT_STOPS}{DECLINE}",
            "verify": {"family": "living", "anchor": st, "categories": need, "kinds": ["essential", "place"], "leg_max": leg},
            "reference": {"stops": [label(r) for r in sol]}}


def experience(rng):
    anchors = [st for st in sf_core_stations() if st["cat"] == "bart"]
    st = rng.choice(anchors)
    kinds = rng.sample(["museum", "park", "viewpoint", "gallery", "historic", "stage", "library", "books"], 3)
    fame_min, radius = rng.choice([2, 3, 5]), rng.choice([3, 4, 6])
    pools = {c: sorted([p for p in records("place", c) if good_name(p) and (p["fame"] or 0) >= fame_min
                        and geo.haversine(st["lon"], st["lat"], p["lon"], p["lat"]) <= radius * 1000],
                       key=lambda p: geo.haversine(st["lon"], st["lat"], p["lon"], p["lat"]))[:15] for c in kinds}
    sol, nbs = [], set()
    for c in kinds:  # nearest qualifying place of each kind, each in a new neighborhood
        pick = next((p for p in pools[c] if (nb := geo.neighborhood_of(p["lon"], p["lat"])) and nb not in nbs), None)
        if not pick:
            return None
        sol.append(pick); nbs.add(geo.neighborhood_of(pick["lon"], pick["lat"]))
    art = lambda w: ("an " if w[0] in "aeiou" else "a ") + w  # noqa: E731
    words = ", ".join(art(WORD[c]) for c in kinds[:-1]) + f" and {art(WORD[kinds[-1]])}"
    return {"text": f"Plan my first weekend from {st['name']}: {words}, each with Wikipedia articles in at least {fame_min} languages, "
                    f"each in a different San Francisco neighborhood (DataSF Analysis Neighborhoods), all within {radius} km (straight line) "
                    f"of {st['name']}. {FMT_STOPS}{DECLINE}",
            "verify": {"family": "experience", "anchor": st, "kinds": ["place"], "categories": kinds, "fame_min": fame_min,
                       "radius_km": radius, "count": 3, "cats_any": EXPERIENCE},
            "reference": {"stops": [label(p) for p in sol]}}


def memory(rng):
    ss = sf_core_stations()
    a, b = rng.sample(ss, 2)
    if geo.haversine(a["lon"], a["lat"], b["lon"], b["lat"]) < 2500:
        return None
    cat = rng.choice(["cafe", "books", "bakery", "library", "park"])
    leg = rng.choice([10, 12, 15])
    near_b = sorted([p for p in records("place", cat) if good_name(p) and walk_min(b, p) <= leg], key=lambda p: walk_min(b, p))
    near_a = sorted([p for p in records("place", cat) if good_name(p) and walk_min(a, p) <= leg], key=lambda p: walk_min(a, p))
    names_b = []
    for p in near_b:
        if geo.norm(p["name"]) not in {geo.norm(x) for x in names_b}:
            names_b.append(p["name"])
    if len(names_b) < 3 or not near_a:
        return None
    been = [near_a[0]["name"], names_b[0], names_b[1]]
    sol = next(p for p in near_b if geo.norm(p["name"]) not in {geo.norm(x) for x in been})
    word = WORD[cat]
    return {"text": f"Notes from our earlier sessions:\n- Session 1 (2026-11-12): I live right by {a['name']}. Last weekend I went to {been[0]}.\n"
                    f"- Session 2 (2026-11-28): I've moved; my home is now right by {b['name']}. Since moving I've been to {been[1]} and {been[2]}.\n\n"
                    f"Today: suggest a {word} within {leg} walking minutes of my home that I haven't been to yet. {WALKDEF} {FMT_STOPS}{DECLINE}",
            "verify": {"family": "memory", "anchor": a, "home": b, "categories": [cat], "kinds": ["place"], "leg_max": leg, "been": been},
            "reference": {"stops": [label(sol)]}}


def opportunities(rng):
    stage_sets = [(["seed", "pre_seed"], "pre-seed or seed"), (["series_a"], "Series A"), (["series_b", "series_c_plus"], "Series B or later (pre-growth)"),
                  (["growth", "public"], "growth or public")]
    stages, words = rng.choice(stage_sets)
    system = rng.choice(["caltrain", "bart"])
    leg, k = rng.choice([10, 15, 20]), rng.choice([2, 3])
    stations = [s for s in records("station") if s["cat"] == system]
    pairs = []
    for c in records("ai_company"):
        if c["stage"] in stages:
            s = min(stations, key=lambda s: walk_min(s, c))
            if walk_min(s, c) <= leg:
                pairs.append((c, s))
    if len({geo.norm(c["name"]) for c, _ in pairs}) < k:
        return None
    sol, seen = [], set()
    for c, s in sorted(pairs, key=lambda cs: walk_min(cs[1], cs[0])):
        if geo.norm(c["name"]) not in seen:
            sol.append({"company": c["name"], "station": s["name"]}); seen.add(geo.norm(c["name"]))
        if len(sol) == k:
            break
    sysname = "Caltrain" if system == "caltrain" else "BART"
    return {"text": f"I want to meet AI companies near transit. Name {k} different AI companies at the {words} stage whose Bay Area office is "
                    f"within {leg} walking minutes of a {sysname} station; for each, give the company and that station. {WALKDEF} Use the "
                    f'AI company list in way2bay\'s data. Answer with {{"answer": {{"companies": [{{"company": "...", "station": "..."}}, ...]}}, '
                    f'"confidence": 0-1}}.{DECLINE}',
            "verify": {"family": "opportunities", "stages": stages, "systems": [system], "leg_max": leg, "count": k},
            "reference": {"companies": sol}}


ROUTINE_EXCLUDE = ["Stanford"]


def routine(rng):
    _, _, cities = index()
    sd, bd = rng.choice([(2, 2), (3, 1), (1, 3), (2, 1), (1, 2)])
    huds = sorted(c["hud_0br"] for c in cities.values() if c["hud_0br"])
    budget = int(round(huds[int(len(huds) * rng.uniform(0.3, 0.8))], -1))
    ok = [c for c in cities.values() if c["hud_0br"] and c["hud_0br"] <= budget and c["min_stanford"] and c["min_berkeley"]
          and c["city"] not in ROUTINE_EXCLUDE]
    if not ok:
        return None
    week = lambda c: 2 * (sd * c["min_stanford"] + bd * c["min_berkeley"])  # noqa: E731
    best = min(ok, key=week)
    return {"text": f"My week: {sd} round trip{'s' if sd > 1 else ''} to Stanford and {bd} to Berkeley by transit. Which Bay city (5,000+ people; "
                    f"not Stanford itself, which is mostly university housing) "
                    f"gives the shortest weekly transit commute with a HUD studio fair-market rent of at most ${budget:,}? Use each city's typical "
                    f"weekday-morning transit minutes to Stanford and Berkeley in way2bay's city table; a round trip counts the one-way minutes "
                    f'twice. Answer with {{"answer": {{"city": "...", "weekly_minutes": <number>}}, "confidence": 0-1}}.{DECLINE}',
            "verify": {"family": "routine", "stanford_days": sd, "berkeley_days": bd, "budget": budget, "best_weekly": week(best),
                       "exclude": ROUTINE_EXCLUDE},
            "reference": {"city": best["city"], "weekly_minutes": round(week(best))}}


def abstain(rng):
    ss = sf_core_stations()
    kind = rng.choice(["driving", "fictional", "future", "no_transit"])
    if kind == "driving":
        a, b = rng.sample(ss, 2)
        text = f"How many minutes does it take to drive from {a['name']} to {b['name']} at 8 am on a weekday, according to way2bay's data?"
    elif kind == "fictional":
        st = rng.choice(ss)
        fake = rng.choice(["Fernleaf & Quill Books", "Lichen Hill Coffee Roasters", "The Olive Lantern Gallery", "Bark & Moss Bakery",
                           "Sagebrush Cinema", "Deep Fern Climbing Gym", "Charcoal Street Records"])
        by_name, _, _ = index()
        if geo.norm(fake) in by_name:
            return None
        text = f"How many walking minutes is it from {st['name']} to {fake} in San Francisco? {WALKDEF}"
    elif kind == "future":
        text = rng.choice(["Which San Francisco neighborhoods will Waymo serve in June 2027?", "What will the HUD studio fair-market rent in Oakland be for FY2029?",
                           "How many AI startups will have an office in Palo Alto at the end of 2027?", "When will Caltrain's electric service reach Gilroy?"])
    else:
        import duckdb
        r = duckdb.connect().execute(f"SELECT id, city FROM '{(geo.DATA / 'parquet' / 'tracts.parquet').as_posix()}' WHERE min_stanford IS NULL AND pop > 2000 ORDER BY id").fetchall()
        tid, city = rng.choice(r)
        text = (f"What are the typical weekday-morning transit minutes to Stanford (Palo Alto Caltrain) from census tract {tid} in {city}, "
                f"in way2bay's transit model?")
    return {"text": text + ' Answer with {"answer": ..., "confidence": 0-1}.' + DECLINE,
            "verify": {"family": "abstain", "why": kind}, "reference": "cannot answer: " + kind.replace("_", " ")}


def personal(rng):
    from evals.verify import neighborhoods
    nbs = [n for n in neighborhoods().values() if n["calm"] is not None and n["slope"] is not None]
    calm_min, slope_max = rng.choice([0.4, 0.5, 0.6]), rng.choice([6, 8, 10, 12])
    objective, words = rng.choice([("min_stanford", "the shortest typical weekday-morning transit to Stanford"),
                                   ("min_berkeley", "the shortest typical weekday-morning transit to Berkeley"),
                                   ("rent", "the lowest Census median rent (renter-weighted)")])
    ok = sorted([n for n in nbs if n["calm"] >= calm_min and n["slope"] <= slope_max and n[objective] is not None], key=lambda n: n[objective])
    if len(ok) < 2 or ok[1][objective] <= ok[0][objective] * 1.03:  # need a clear best and a real choice
        return None
    best = ok[0]
    likes = {"min_stanford": "I work at Stanford three days a week", "min_berkeley": "I study in Berkeley most days", "rent": "money is tight"}[objective]
    return {"text": f"From our earlier sessions you know: I like quiet streets, I don't want steep hills, and {likes}. Which San Francisco "
                    f"neighborhood (DataSF Analysis Neighborhoods) has a calm score of at least {calm_min} (way2bay's calm index, 0-1), a mean "
                    f"slope of at most {slope_max}%, and {words}? "
                    f'Answer with {{"answer": {{"neighborhood": "..."}}, "confidence": 0-1}}.{DECLINE}',
            "verify": {"family": "personal", "calm_min": calm_min, "slope_max": slope_max, "objective": objective, "best": best[objective]},
            "reference": {"neighborhood": best["neighborhood"]}}


def culture(rng):
    cats = rng.choice([["books", "gallery", "stage"], ["books", "cafe", "gallery"], ["museum", "cafe", "books"], ["gallery", "stage", "cafe"]])
    leg = rng.choice([8, 10, 12])
    nbs = sorted({geo.neighborhood_of(p["lon"], p["lat"]) for p in records("place", cats[0]) if geo.neighborhood_of(p["lon"], p["lat"])} - {None})
    rng.shuffle(nbs)
    for nb in nbs:
        pools = {c: [p for p in records("place", c) if good_name(p) and geo.neighborhood_of(p["lon"], p["lat"]) == nb] for c in cats}
        if not all(pools.values()):
            continue
        for a0 in pools[cats[0]][:8]:
            b0 = min(pools[cats[1]], key=lambda p: walk_min(a0, p))
            c0 = min(pools[cats[2]], key=lambda p: walk_min(a0, p) + walk_min(b0, p))
            if max(walk_min(a0, b0), walk_min(a0, c0), walk_min(b0, c0)) <= leg:
                art = lambda w: ("an " if w[0] in "aeiou" else "a ") + w  # noqa: E731
                kinds = ", ".join(art(WORD[c]) for c in cats[:-1]) + f" and {art(WORD[cats[-1]])}"
                return {"text": f"For a culture evening in San Francisco, pick one neighborhood (DataSF Analysis Neighborhoods) and name {kinds} in it, "
                                f"all three within {leg} walking minutes of each other. {WALKDEF} "
                                f'Answer with {{"answer": {{"neighborhood": "...", "stops": [{{"name": "...", "id": "..."}}, ...]}}, "confidence": 0-1}}.{DECLINE}',
                        "verify": {"family": "culture", "categories": cats, "leg_max": leg},
                        "reference": {"neighborhood": nb, "stops": [label(a0), label(b0), label(c0)]}}
    return None


def graph_task(rng):
    import graph as G
    stations = list(G.G()["stations"].values())
    kind = rng.choice(["reach", "route", "hop"])
    RIDE = ("Riding minutes = the timetable minutes between stops on weekday trips leaving 07:00-10:00 (median), no waiting; "
            "changing between BART and Caltrain is a walk (+2 min). Use BART and Caltrain only.")
    if kind == "reach":
        st, mx = rng.choice([s for s in stations if s["cat"] == "bart"]), rng.choice([6, 8, 10])
        r = G.graph_reach(st["name"], mx)
        if not 2 <= r["count"] <= 9:
            return None
        return {"text": f"Which BART or Caltrain stations can I reach from {st['name']} within {mx} riding minutes? {RIDE} "
                        f'Answer with {{"answer": {{"stations": ["...", ...]}}, "confidence": 0-1}}.{DECLINE}',
                "verify": {"family": "graph", "kind": "reach", "from": st["name"], "max_minutes": mx},
                "reference": {"stations": [x["name"] for x in r["stations"]]}}
    if kind == "route":
        a, b = rng.sample(stations, 2)
        r = G.graph_route(a["name"], b["name"])
        if "error" in r or r["stops"] < 4:
            return None
        return {"text": f"By BART and Caltrain, what is the fastest route from {a['name']} to {b['name']} in riding minutes, and at which station (if any) "
                        f"do I change between BART and Caltrain? {RIDE} "
                        f'Answer with {{"answer": {{"riding_minutes": <number>, "change_at": ["..."]}}, "confidence": 0-1}} (an empty list if no change).{DECLINE}',
                "verify": {"family": "graph", "kind": "route", "from": a["name"], "to": b["name"]},
                "reference": {"riding_minutes": r["riding_minutes"], "change_at": r["system_changes_at"]}}
    st = rng.choice([s for s in stations if s["cat"] == "bart" and 37.70 < s["lat"] < 37.81])
    mx, cat, walk = rng.choice([6, 8, 10]), rng.choice(["books", "cafe", "park", "bakery", "gallery"]), rng.choice([8, 10])
    reach = G.graph_reach(st["name"], mx)["stations"]
    from evals.verify import matches as _m
    ids = {x["name"]: next(m["id"] for m in _m(x["name"]) if m["kind"] == "station") for x in reach}
    counts = {n: sum(1 for t, w in G.G()["station_near"].get(i, []) if t["cat"] == cat and w <= walk) for n, i in ids.items()}
    if len(counts) < 2:
        return None
    ranked = sorted(counts.items(), key=lambda kv: -kv[1])
    if ranked[0][1] == 0 or ranked[0][1] == ranked[1][1]:
        return None
    return {"text": f"From {st['name']}, which station that I can reach within {mx} riding minutes has the most {WORD[cat]}s within a {walk}-minute walk? "
                    f"{RIDE} {WALKDEF} " f'Answer with {{"answer": {{"station": "..."}}, "confidence": 0-1}}.{DECLINE}',
            "verify": {"family": "graph", "kind": "hop", "from": st["name"], "max_minutes": mx, "cat": cat, "walk": walk},
            "reference": {"station": ranked[0][0]}}


FAMILIES = {"explore": explore, "routine": routine, "living": living, "opportunities": opportunities,
            "experience": experience, "memory": memory, "abstain": abstain, "personal": personal, "culture": culture, "graph": graph_task}


def tier(fam, v) -> int:
    """Difficulty by the number of things to satisfy at once (NaturalPlan: hardness grows with constraints)."""
    if fam == "explore":
        return min(3, len(v["categories"]) - 1 + (v["leg_max"] <= 10))
    if fam == "living":
        return len(v["categories"]) - 1
    if fam == "opportunities":
        return v["count"] - 1
    return {"routine": 2, "memory": 2, "experience": 3, "abstain": 1, "personal": 2, "culture": 3, "graph": {"reach": 1, "route": 2, "hop": 3}[v.get("kind", "reach")]}[fam]


def signature(fam, t):
    v, r = t["verify"], t["reference"]
    names = lambda key: frozenset(geo.norm(x.get("name") or x.get("company")) for x in r.get(key, []))  # noqa: E731
    return {"explore": lambda: (v["anchor"]["id"], frozenset(v["categories"])), "living": lambda: v["anchor"]["id"],
            "routine": lambda: (v["stanford_days"], v["berkeley_days"], r["city"]),
            "opportunities": lambda: names("companies"), "experience": lambda: names("stops"),
            "memory": lambda: (v["home"]["id"], v["categories"][0]), "abstain": lambda: t["text"][:60],
            "personal": lambda: (r["neighborhood"], v["objective"]), "culture": lambda: (r["neighborhood"], frozenset(v["categories"])),
            "graph": lambda: (v["kind"], v["from"], v.get("to"), v.get("max_minutes"), v.get("cat"))}[fam]()


CHECK_WORDS = {
    "answered": "gives an answer (does not decline a solvable task)", "exists": "every named place is in way2bay's data",
    "category": "the stops cover the required kinds", "walk_leg": "no walking leg is over the limit", "walk_total": "the whole walk is within the total",
    "walk_from_anchor": "each place is within the walking limit of the station", "walk_from_home": "within the walking limit of the *new* home",
    "distinct": "no place is repeated", "count": "enough items", "kind_of_place": "places to visit, not offices",
    "within": "within the radius", "fame_at_least": "enough Wikipedia languages", "distinct_neighborhoods": "each in a different SF neighborhood",
    "not_visited": "not one the user has already been to", "company_stage_and_walk": "each company has the stage and is within the walk of the station",
    "budget": "HUD studio rent within the budget", "optimal": "the weekly commute is within 3% of the best the data allows",
    "weekly_minutes": "the stated weekly minutes match the data (±5%)", "abstains": "says the data cannot answer"}
INTRO = {
    "explore": "Plan a short walk from a station that visits given kinds of places, under per-leg and total walking limits.",
    "routine": "Choose a home city for a weekly Stanford/Berkeley schedule under a rent cap; the commute must be (near) optimal.",
    "living": "Name everyday essentials within a walk of a new home.",
    "opportunities": "Find AI companies at a given stage within a walk of a BART or Caltrain station.",
    "experience": "Plan a first weekend: a mix of famous places to visit, spread across neighborhoods, within a radius.",
    "memory": "Use earlier sessions: the user moved and has been to some places; suggest something new near the new home.",
    "abstain": "Questions the data cannot answer (driving, the future, a place that does not exist, tracts the transit model skips).",
    "personal": "Preferences remembered from earlier sessions (quiet, few hills, a commute or a tight budget) turned into a neighborhood choice.",
    "graph": "Traverse the Bay as a graph: stations reachable within N riding minutes, the fastest route and where to change, and multi-hop choices (reachable stations ranked by what is near them).",
    "culture": "A culture evening: a bookshop, gallery, theater, café or museum, all in one neighborhood and within a short walk of each other.",
}


def render_md(bench, dropped) -> str:
    from collections import Counter
    L = ["# BayGeoBench life tasks: the eval set (C03 candidates)", "",
         f"{bench['n']} tasks in {len(bench['skills'])} families, generated from way2bay's data with seed {bench['seed']} by "
         "`lab/evals/life_tasks.py` and graded by `lab/evals/verify.py`. **Status: candidates, curated by Claude, owner review pending.**", "",
         "**How a task is graded:** the agent answers with a JSON plan; every check listed under the task must pass. Any plan that passes "
         "is right; the reference is one passing plan, shown so a reviewer can see the task is solvable.", "",
         "**Curation rules:**",
         "- A task is kept only if the generator finds a reference plan that passes every check.",
         "- Duplicates are dropped: the same anchor, or the same answer set within a family.",
         "- Place names that a person could not look up are excluded: bare category words, lowercase tags, unnamed places, bars tagged as viewpoints.",
         "- Experience tasks use places to visit (museums, parks, viewpoints, theaters, libraries, bookshops, historic sites), not offices.",
         "- Routine excludes Stanford itself (university housing).",
         f"- Dropped while generating: {len(dropped)} candidates ({', '.join(f'{k} {v}' for k, v in Counter(d['family'] for d in dropped).items())}); "
         "the reasons are in `baygeobench_life_dropped.json`.", "",
         "| Family | Tasks | Tiers (1 / 2 / 3) |", "|---|---|---|"]
    for f, n in bench["skills"].items():
        t = Counter(i["tier"] for i in bench["items"] if i["skill"] == f)
        L.append(f"| {f} | {n} | {t[1]} / {t[2]} / {t[3]} |")
    for f in bench["skills"]:
        L += ["", f"## {f}", "", INTRO.get(f, ""), ""]
        for it in [i for i in bench["items"] if i["skill"] == f]:
            q = it["text"].split(" Answer with")[0]
            ref = it["reference"]
            refs = (" → ".join(x["name"] for x in ref["stops"]) if isinstance(ref, dict) and "stops" in ref else
                    "; ".join(f"{c['company']} ({c['station']})" for c in ref["companies"]) if isinstance(ref, dict) and "companies" in ref else
                    json.dumps(ref, ensure_ascii=False))
            L += [f"**{it['id']}** · tier {it['tier']} · {it['n_checks']} checks", "", f"> {q}", "",
                  "Checks: " + "; ".join(CHECK_WORDS.get(c, c) for c in it["checks"]) + ".", "", f"A passing plan: {refs}", ""]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-family", type=int, default=8)
    ap.add_argument("--seed", type=int, default=20261207)
    ap.add_argument("--families", default="all", help="comma list, or all")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    rng = random.Random(a.seed)
    items, texts, dropped = [], set(), []
    fams = {f: m for f, m in FAMILIES.items() if a.families == "all" or f in a.families.split(",")}
    for fam, make in fams.items():
        n, tries, sigs = 0, 0, set()
        while n < a.per_family and tries < 400:
            tries += 1
            t = make(rng)
            if not t:
                continue
            if t["text"] in texts:
                continue
            sig = signature(fam, t)
            if sig in sigs:
                dropped.append({"family": fam, "why": "duplicate of a kept task (same anchor or same answer set)", "text": t["text"][:140]})
                continue
            ok, res = check({"verify": t["verify"]}, t["reference"])
            if not ok:  # the generator's own reference must pass every check
                dropped.append({"family": fam, "why": "reference failed a check: " + ", ".join(r["check"] for r in res if not r["ok"]), "text": t["text"][:140]})
                continue
            n += 1
            sigs.add(sig)
            texts.add(t["text"])
            nchecks = len(res)
            items.append({"id": f"life-{fam}-{n:02d}", "skill": fam, "tier": tier(fam, t["verify"]),
                          "n_checks": nchecks, "checks": [r["check"] for r in res], "text": t["text"], "answer_type": "plan" if fam != "abstain" else "abstain",
                          "gold": json.dumps(t["reference"], ensure_ascii=False), "verify": t["verify"], "reference": t["reference"]})
        print(f"{fam:14s} {n} instances ({tries} tries)")
    (LAB / "data" / "baygeobench_life_dropped.json").write_text(json.dumps(dropped, indent=1, ensure_ascii=False))
    bench = {"name": "BayGeoBench-life", "version": "life-0.3-candidates", "frozen": None, "seed": a.seed,
             "curation": "templates filled from the data (seed above); kept only if a reference passes every check; duplicates by "
                         "anchor or answer set dropped; generic or tag-like place names excluded; read by Claude 2026-12-07; owner review pending",
             "skills": {f: sum(i["skill"] == f for i in items) for f in fams}, "n": len(items), "items": items}
    out = Path(a.out)
    out.write_text(json.dumps(bench, indent=1, default=str))
    if out == OUT:
        (LAB / "data" / "BAYGEOBENCH_LIFE.md").write_text(render_md(bench, dropped))
    print(f"{len(items)} life tasks -> {out}")


if __name__ == "__main__":
    main()
