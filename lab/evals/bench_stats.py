"""way2bay-Bench statistics: the places (POIs) and the questions, like a dataset card's table one (no model calls).

    .venv/bin/python lab/evals/bench_stats.py     # -> lab/results/BENCH_STATS.md + bench_stats.json
"""
from __future__ import annotations

import json
import statistics as st
import sys
from collections import Counter
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(LAB))

import discover as D  # noqa: E402
import graph as G  # noqa: E402

BENCHES = [("QA", "baygeobench_v0.1.1.json"), ("Experience", "baygeobench_life_candidates.json"),
           ("Experience", "baygeobench_life_next_candidates.json"), ("Discovery", "baygeobench_discovery_candidates.json"),
           ("Decision", "baygeobench_decide_candidates.json")]


def region(lon, lat):
    if -122.52 < lon < -122.35 and 37.70 < lat < 37.84:
        return "San Francisco"
    if lat < 37.45:
        return "South Bay"
    if lon < -122.33 and lat < 37.70:
        return "Peninsula"
    if lon > -122.33 and lat > 37.45:
        return "East Bay"
    return "North Bay and beyond"


def main():
    g = G.G()
    things = g["things"]
    T = D.texts()
    pois = {"total": len(things), "by_kind": dict(Counter(t["kind"] for t in things)),
            "categories": len({t["cat"] for t in things}), "top_categories": Counter(t["cat"] for t in things).most_common(10),
            "by_region": dict(Counter(region(t["lon"], t["lat"]) for t in things)),
            "with_description": sum(1 for t in things if T.get(str(t["id"]), "") not in ("", t["name"].lower())),
            "near_a_station": sum(1 for t in things if g["near_station"].get(id(t))),
            "famous": sum(1 for t in things if (t.get("fame") or 0) > 0),
            "stations": len(g["stations"]), "rail_links": sum(len(v) for v in g["rides"].values()), "sf_neighborhoods": len(g["nb_type"])}
    fam = Counter()
    skills, words, personas = {}, [], set()
    for family, f in BENCHES:
        p = LAB / "data" / f
        if not p.exists():
            continue
        items = json.loads(p.read_text())["items"]
        for it in items:
            fm = it.get("family") if family == "Decision" else family
            fm = {"decision": "Decision", "fellowship": "Fellowship"}.get(fm, fm)
            if family == "Discovery" and it.get("skill") == "meet":
                fm = "Fellowship"
            fam[fm] += 1
            skills.setdefault(fm, Counter())[it.get("skill")] += 1
            words.append(len(it["text"].split()))
            if it.get("persona"):
                personas.add(it["persona"])
    qa = {"total": sum(fam.values()), "by_family": dict(fam), "skills": {k: dict(v) for k, v in skills.items()},
          "personas": len(personas), "words_median": st.median(words), "words_p90": sorted(words)[int(0.9 * len(words))],
          "planned": {"Analytics": "about 40 (GIS analytics with SQL golds; the evaluator agent's families)"}}
    out = {"pois": pois, "questions": qa}
    (LAB / "results" / "bench_stats.json").write_text(json.dumps(out, indent=1, default=str))
    L = ["# way2bay-Bench: places and questions", "",
         "| Dataset | #POIs | #QA items | Personas |", "|---|---|---|---|",
         f"| way2bay-Bench (candidates, 2026-12-08) | {pois['total']:,} | {qa['total']} | {qa['personas']} |",
         "| TourismQA-NYC (Spatial-RAG, for scale) | 9,470 | 17,448 | — |", "",
         "## The places", "",
         f"- **{pois['total']:,} places** the agents can reach: {', '.join(f'{v:,} {k}s' for k, v in pois['by_kind'].items())}; "
         f"{pois['categories']} categories; most common: {', '.join(f'{k} {v:,}' for k, v in pois['top_categories'])}.",
         f"- **By region:** {', '.join(f'{k} {v:,}' for k, v in sorted(pois['by_region'].items(), key=lambda kv: -kv[1]))}.",
         f"- **Text:** {pois['with_description']:,} ({pois['with_description'] / pois['total']:.0%}) have a description beyond the name "
         f"(Wikidata, notes, artwork type); {pois['famous']:,} have a Wikipedia article in some language.",
         f"- **Graph:** {pois['near_a_station']:,} ({pois['near_a_station'] / pois['total']:.0%}) within a 15-minute walk of one of "
         f"{pois['stations']} BART and Caltrain stations; {pois['rail_links']} rail links; {pois['sf_neighborhoods']} SF neighborhoods.", "",
         "## The questions", "", "| Family | Items | Kinds |", "|---|---|---|"]
    for f_ in ("QA", "Analytics", "Decision", "Experience", "Fellowship", "Discovery"):
        if f_ in fam:
            L.append(f"| {f_} | {fam[f_]} | {', '.join(f'{k} {v}' for k, v in sorted(skills[f_].items(), key=lambda kv: -kv[1]))} |")
        else:
            L.append(f"| {f_} | planned | {qa['planned'].get(f_, '')} |")
    L += ["", f"Questions are {qa['words_median']:.0f} words long at the median ({qa['words_p90']} at the 90th percentile): "
          "persona tasks carry the person's own words, their curiosity and the limits they are graded by."]
    (LAB / "results" / "BENCH_STATS.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
