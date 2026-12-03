"""BayGeoBench: generate a frozen question set with gold answers from way2bay's data.

10 skills, fixed seed. Gold answers come from lab/geo.py over the shipped site data, so every
answer is traceable to a dated public source. Writes lab/data/baygeobench.json.
Run once; re-running with the same data and seed reproduces it exactly.
"""
from __future__ import annotations

import itertools
import json
import random
from datetime import date

import geo

SEED = 20261203
PER_SKILL = 15


def main():
    rng = random.Random(SEED)
    D = geo.data()
    items = []
    from collections import Counter
    name_count = Counter(geo.norm(p.get("curated_name") or p["name"]) for p in D["places"])
    unique = lambda p: name_count[geo.norm(p["name"])] == 1 and geo.resolve(p["name"]) and geo.resolve(p["name"]).get("id") == p["id"]
    sf_famous = sorted([p for p in D["places"] if (p.get("fame") or 0) >= 4 and p.get("in_sf") and not p.get("unnamed") and unique(p)], key=lambda p: p["id"])
    bay_famous = sorted([p for p in D["places"] if (p.get("fame") or 0) >= 6 and not p.get("unnamed") and unique(p)], key=lambda p: p["id"])
    nbs = sorted(D["nbs"].values(), key=lambda n: n["neighborhood"])
    stations = sorted(D["stations"], key=lambda s: s["id"])

    def add(skill, text, answer_type, gold, **kw):
        items.append({"id": f"{skill}-{sum(1 for i in items if i['skill'] == skill) + 1:02d}", "skill": skill, "text": text,
                      "answer_type": answer_type, "gold": gold, **kw})

    # S1 containment
    for p in rng.sample(sf_famous, PER_SKILL):
        add("containment", f"Which San Francisco neighborhood (DataSF Analysis Neighborhoods) is {p['name']} in?", "name",
            geo.neighborhood_of(p["lon"], p["lat"]), options=sorted(D["nbs"]), args={"place": p["name"]})
    # S2 walking time
    pairs = [(a, b) for a, b in itertools.combinations(sf_famous, 2) if 800 <= geo.haversine(a["lon"], a["lat"], b["lon"], b["lat"]) <= 4000]
    for a, b in rng.sample(pairs, PER_SKILL):
        add("walk_time", f"Roughly how many minutes does it take to walk from {a['name']} to {b['name']}?", "number",
            round(geo.haversine(a["lon"], a["lat"], b["lon"], b["lat"]) * 1.3 / 80, 1), tolerance_rel=0.25, args={"a": a["name"], "b": b["name"]})
    # S3 nearest rail station
    for p in rng.sample(bay_famous, PER_SKILL):
        add("nearest_station", f"What is the nearest BART or Caltrain station to {p['name']}?", "name", geo.nearest_station(p["name"])["station"], args={"place": p["name"]})
    # S4 transit time
    for s in rng.sample([s for s in stations if s.get("min_stanford") and s.get("min_berkeley")], PER_SKILL):
        t = rng.choice(["stanford", "berkeley"])
        label = {"stanford": "Palo Alto Caltrain (for Stanford)", "berkeley": "Downtown Berkeley BART"}[t]
        add("transit_time", f"On a weekday morning, about how many minutes does transit take from {geo.station_label(s)} to {label}, including the wait?",
            "number", s[f"min_{t}"], tolerance_rel=0.2, args={"station": geo.station_label(s), "target": t})
    # S5 rent comparison
    rp = [(a, b) for a, b in itertools.combinations([n for n in nbs if n.get("rent_median_wavg")], 2) if abs(a["rent_median_wavg"] - b["rent_median_wavg"]) >= 400]
    for a, b in rng.sample(rp, PER_SKILL):
        add("rent_compare", f"Which San Francisco neighborhood has higher median rent across all renters (Census): {a['neighborhood']} or {b['neighborhood']}?",
            "choice", a["neighborhood"] if a["rent_median_wavg"] > b["rent_median_wavg"] else b["neighborhood"], options=[a["neighborhood"], b["neighborhood"]],
            args={"a": a["neighborhood"], "b": b["neighborhood"]})
    # S6 terrain comparison
    sp = [(a, b) for a, b in itertools.combinations(nbs, 2) if abs(a["slope_mean_pct"] - b["slope_mean_pct"]) >= 4]
    for a, b in rng.sample(sp, PER_SKILL):
        add("hills_compare", f"Which San Francisco neighborhood is hillier on average: {a['neighborhood']} or {b['neighborhood']}?",
            "choice", a["neighborhood"] if a["slope_mean_pct"] > b["slope_mean_pct"] else b["neighborhood"], options=[a["neighborhood"], b["neighborhood"]],
            args={"a": a["neighborhood"], "b": b["neighborhood"]})
    # S7 counting nearby
    anchors = [s for s in stations if s["system"] == "bart"]
    for s in rng.sample(anchors, PER_SKILL):
        cat = rng.choice(["cafe", "books", "library"])
        c = geo.count_nearby(cat, geo.station_label(s), 10)["count"]
        add("count_nearby", f"How many {'cafés' if cat == 'cafe' else 'bookshops' if cat == 'books' else 'libraries'} are within a 10-minute walk of {geo.station_label(s)}?",
            "number", c, tolerance_abs=max(1, round(0.2 * c)), args={"category": cat, "place": geo.station_label(s), "walk_min": 10})
    # S8 fame comparison
    fp = [(a, b) for a, b in itertools.combinations(bay_famous, 2) if max(a["fame"], b["fame"]) >= 1.8 * min(a["fame"], b["fame"])]
    for a, b in rng.sample(fp, PER_SKILL):
        add("fame_compare", f"Which is written about in more Wikipedia languages: {a['name']} or {b['name']}?", "choice",
            a["name"] if a["fame"] > b["fame"] else b["name"], options=[a["name"], b["name"]], args={"a": a["name"], "b": b["name"]})
    # S9 direction
    dp = [(a, b) for a, b in itertools.combinations(bay_famous, 2) if geo.haversine(a["lon"], a["lat"], b["lon"], b["lat"]) >= 3000]
    for a, b in rng.sample(dp, PER_SKILL):
        br = geo.bearing(a["lon"], a["lat"], b["lon"], b["lat"])
        rel = {"direction_of_b_from_a": geo.COMPASS[int(((br + 22.5) % 360) // 45)]}
        add("direction", f"Is {b['name']} north, northeast, east, southeast, south, southwest, west or northwest of {a['name']}?", "choice",
            rel["direction_of_b_from_a"], options=geo.COMPASS, accept_adjacent=True, args={"a": a["name"], "b": b["name"]})
    # S10 freshness (as of the data date)
    for e in D["mobility"].get("entries", []):
        st = (e.get("status") or "").lower()
        if st.startswith("public"):
            g = "yes"
        elif st.startswith(("ended", "testing")):
            g = "no"
        else:
            continue
        add("freshness", f"As of December 2026, can members of the public ride {e['operator']}'s autonomous service in the San Francisco Bay Area?",
            "choice", g, options=["yes", "no"], source=f"mobility notes retrieved {D['mobility'].get('retrieved')}", args={"operator": e["operator"]})
    out = {"name": "BayGeoBench", "version": "0.1", "frozen": date.today().isoformat(), "seed": SEED,
           "data_build": D["meta"]["build_date"], "n": len(items),
           "skills": sorted({i["skill"] for i in items}), "items": items}
    (geo.ROOT / "lab" / "data").mkdir(parents=True, exist_ok=True)
    (geo.ROOT / "lab" / "data" / "baygeobench.json").write_text(json.dumps(out, indent=1))
    from collections import Counter
    print(f"BayGeoBench: {len(items)} items", dict(Counter(i["skill"] for i in items)))


if __name__ == "__main__":
    main()
