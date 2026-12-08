"""Profile the C08 personas: who they are, what their tasks allow, and how alike they are (no model calls).

    .venv/bin/python lab/evals/profile_personas.py     # -> lab/results/PERSONA_PROFILE.md + persona_profile.json

Per persona: region of home (by coordinates), weekly trips, tastes, limits, tasks kept, and per task the stations the
request allows, what they already know, the lookup set and the discoverable pool. For the set: how many regions and
kinds it covers, and how alike the personas are (mean pairwise Jaccard of their tastes, and of the words of their
curiosities), compared with the first batch, set aside because 7 of 9 curiosities copied the prompt's example (a
light version of CoMPosT's homogeneity concern; Cheng et al. 2023).
"""
from __future__ import annotations

import itertools
import json
import re
import sys
from collections import Counter
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

import discover as D  # noqa: E402

STOP = set("a an the and or of to in on at for from with by is are was were be been it its i i'm my me we our you your they their "
           "that this these those what which who whom how why where when there here not no never ever every each one two as than then "
           "so if but about into over under after before just only still keep keeps wondering wonder know want".split())


def region(st):
    lon, lat = st["lon"], st["lat"]
    if -122.52 < lon < -122.35 and 37.70 < lat < 37.84:
        return "San Francisco"
    if lat < 37.45:
        return "South Bay"
    if st.get("cat") == "caltrain" or lon < -122.36:  # Peninsula and East Bay longitudes overlap; the line tells them apart
        return "Peninsula"
    return "East Bay"


def words(s):
    return {w for w in re.findall(r"[a-z']+", (s or "").lower()) if w not in STOP and len(w) > 2}


def jac(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def mean_pairwise(sets):
    pairs = list(itertools.combinations(sets, 2))
    return round(sum(jac(a, b) for a, b in pairs) / len(pairs), 3) if pairs else None


def main():
    store = json.loads((LAB / "data" / "discovery_personas.json").read_text())
    bench = json.loads((LAB / "data" / "baygeobench_discovery_candidates.json").read_text())
    old = json.loads((LAB / "data" / "discovery_personas_v0_homogeneous.json").read_text())["personas"] \
        if (LAB / "data" / "discovery_personas_v0_homogeneous.json").exists() else []
    rows = []
    for p in store["personas"]:
        h = D.station(p["home_station"])
        tasks = [i for i in bench["items"] if i["persona"] == p["id"]]
        rows.append({"id": p["id"], "source": p.get("source"), "home": p["home_station"], "region": region(h) if h else None,
                     "lon": h["lon"] if h else None, "lat": h["lat"] if h else None,
                     "weekly": [{"place": w["place"], "station": w["station"], "day": w["day"],
                                 "lon": (D.station(w["station"]) or {}).get("lon"), "lat": (D.station(w["station"]) or {}).get("lat")} for w in p["weekly"]],
                     "likes": [D.cat_of(k) or k for k in p["likes"]], "walk_max": p["walk_max"], "ride_max": p["ride_max"],
                     "friend": p["friend_station"], "curiosity": p["curiosity"], "about_words": len((p.get("about") or "").split()),
                     "tasks": {i["skill"]: {"stations": len(i["verify"]["stations"]), "known": len(i["verify"]["known"]),
                                            "lookup": len(i["verify"]["lookup"]), "pool": i["verify"]["pool"]} for i in tasks}})
    kinds = Counter(k for r in rows for k in r["likes"])
    summary = {"personas": len(rows), "regions": dict(Counter(r["region"] for r in rows)), "distinct_homes": len({r["home"] for r in rows}),
               "kinds_covered": len(kinds), "kinds_available": len(D.cats()), "kind_counts": dict(kinds.most_common()),
               "likes_jaccard_mean": mean_pairwise([set(r["likes"]) for r in rows]),
               "curiosity_word_jaccard_mean": mean_pairwise([words(r["curiosity"]) for r in rows]),
               "first_batch_curiosity_word_jaccard_mean": mean_pairwise([words(p.get("curiosity")) for p in old]) if old else None,
               "first_batch_likes_jaccard_mean": mean_pairwise([set(p.get("likes", [])) for p in old]) if old else None,
               "tasks": len(bench["items"]), "tasks_by_intent": bench["skills"]}
    (LAB / "results" / "persona_profile.json").write_text(json.dumps({"summary": summary, "personas": rows}, indent=1))
    L = ["# C08 personas: profile", "",
         f"{summary['personas']} personas written by the persona designer agent ({store['personas'][0]['source'].split(' from ')[0]}); "
         f"p0 from the owner's brief. {summary['tasks']} tasks kept ({', '.join(f'{k} {v}' for k, v in summary['tasks_by_intent'].items())}).", "",
         "## The set", "",
         f"- **Homes:** {summary['distinct_homes']} distinct; regions " + ", ".join(f"{k} {v}" for k, v in summary["regions"].items()) + ".",
         f"- **Tastes:** {summary['kinds_covered']} of {summary['kinds_available']} kinds used; most common " +
         ", ".join(f"{k} ({v})" for k, v in list(summary["kind_counts"].items())[:6]) + ".",
         f"- **How alike (mean pairwise Jaccard, lower = more varied):** tastes {summary['likes_jaccard_mean']}, curiosity words "
         f"{summary['curiosity_word_jaccard_mean']}; the first batch, set aside for copying the prompt's example: tastes "
         f"{summary['first_batch_likes_jaccard_mean']}, curiosity words {summary['first_batch_curiosity_word_jaccard_mean']}.", "",
         "## Each persona", "", "| id | home (region) | weekly | likes | walk / ride | curiosity |", "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['id']} | {r['home']} ({r['region']}) | {'; '.join(w['day'] + ' ' + w['place'] for w in r['weekly'])} | "
                 f"{', '.join(r['likes'])} | {r['walk_max']} / {r['ride_max']} min | {r['curiosity']} |")
    L += ["", "## What each task allows", "", "| persona | intent | stations allowed | known | lookup set | discoverable pool |", "|---|---|---|---|---|---|"]
    for r in rows:
        for k, t in r["tasks"].items():
            L.append(f"| {r['id']} | {k} | {t['stations']} | {t['known']} | {t['lookup']} | {t['pool']} |")
    (LAB / "results" / "PERSONA_PROFILE.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:14]))


if __name__ == "__main__":
    main()
    from evals import nav
    nav.stamp()  # back-links on every report
