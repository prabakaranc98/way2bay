"""Deterministic baselines on BayGeoBench (no LLM, no cost).

tools_oracle  calls lab/geo.py tools with each item's stored arguments. Gold was computed with the
              same functions, so this is an upper bound for the tool condition: it checks that the
              tools can answer every item, not that anything is smart.
always_first  picks the first option on choice items, the median gold on number items: a floor.
rule_parser   routes each question through the site's rule-based parser (site/js/parse.js) and
              records which intent it lands on. Reported as routing coverage, not accuracy.
Writes lab/results/baselines.json.
"""
from __future__ import annotations

import json
import statistics
import subprocess
from collections import defaultdict

import geo
from score import correct

ROOT = geo.ROOT


def oracle(item):
    a, s = item["args"], item["skill"]
    if s == "containment":
        return geo.find_place(a["place"], 1)[0]["sf_neighborhood"]
    if s == "walk_time":
        return geo.geo_relation(a["a"], a["b"])["walk_min"]
    if s == "nearest_station":
        return geo.nearest_station(a["place"])["station"]
    if s == "transit_time":
        return geo.transit_minutes(a["station"], a["target"])["typical_min"]
    if s in ("rent_compare", "hills_compare"):
        k = "rent_median_wavg" if s == "rent_compare" else "slope_mean_pct"
        pa, pb = geo.area_profile(a["a"]), geo.area_profile(a["b"])
        return a["a"] if pa[k] > pb[k] else a["b"]
    if s == "count_nearby":
        return geo.count_nearby(a["category"], a["place"], a["walk_min"])["count"]
    if s == "fame_compare":
        return a["a"] if geo.place_fame(a["a"])["wikipedia_languages"] > geo.place_fame(a["b"])["wikipedia_languages"] else a["b"]
    if s == "direction":
        return geo.geo_relation(a["a"], a["b"])["direction_of_b_from_a"]
    if s == "freshness":
        st = (geo.mobility_status(a["operator"]).get("status") or "").lower()
        return "yes" if st.startswith("public") else "no"
    return None


def main():
    bench = json.loads((ROOT / "lab" / "data" / "baygeobench.json").read_text())
    items = bench["items"]
    med = defaultdict(list)
    for it in items:
        if it["answer_type"] == "number":
            med[it["skill"]].append(it["gold"])
    res = {"tools_oracle": {}, "always_first": {}}
    for it in items:
        o = oracle(it)
        res["tools_oracle"][it["id"]] = {"answer": o, "correct": correct(it, o)}
        f = it["options"][0] if it.get("options") else statistics.median(med[it["skill"]]) if it["answer_type"] == "number" else None
        res["always_first"][it["id"]] = {"answer": f, "correct": correct(it, f)}
    # rule parser routing (Node)
    js = """
      import fs from 'node:fs';
      import { prepare } from '../site/js/data.js';
      import { parse } from '../site/js/parse.js';
      const r = (f) => JSON.parse(fs.readFileSync('../site/data/' + f, 'utf8'));
      const D = prepare({ tracts: r('tracts.geojson'), nbs: r('neighborhoods.geojson'), stations: r('stations.geojson'), lines: r('transit_lines.geojson'),
        places: r('places.geojson'), manhattan: r('manhattan_on_sf.geojson'), meta: r('meta.json') });
      const b = JSON.parse(fs.readFileSync('data/baygeobench.json', 'utf8'));
      console.log(JSON.stringify(Object.fromEntries(b.items.map((i) => [i.id, parse(i.text, D.gaz)]))));
    """
    out = subprocess.run(["node", "--input-type=module", "-e", js], cwd=ROOT / "lab", capture_output=True, text=True, check=True)
    routes = json.loads(out.stdout)
    res["rule_parser_routes"] = {k: v.get("intent") for k, v in routes.items()}
    summary = {}
    for cond in ("tools_oracle", "always_first"):
        by = defaultdict(lambda: [0, 0, 0])
        for it in items:
            s, l = res[cond][it["id"]]["correct"]
            by[it["skill"]][0] += s; by[it["skill"]][1] += l; by[it["skill"]][2] += 1
        summary[cond] = {k: {"strict": v[0] / v[2], "lenient": v[1] / v[2], "n": v[2]} for k, v in by.items()}
        tot = sum(v[2] for v in by.values())
        summary[cond]["_all"] = {"strict": sum(v[0] for v in by.values()) / tot, "lenient": sum(v[1] for v in by.values()) / tot, "n": tot}
    by = defaultdict(lambda: defaultdict(int))
    for it in items:
        by[it["skill"]][res["rule_parser_routes"][it["id"]]] += 1
    summary["rule_parser_routing"] = {k: dict(v) for k, v in by.items()}
    (ROOT / "lab" / "results").mkdir(exist_ok=True)
    (ROOT / "lab" / "results" / "baselines.json").write_text(json.dumps({"bench": bench["version"], "frozen": bench["frozen"], "summary": summary, "detail": res}, indent=1, default=str))
    for cond in ("tools_oracle", "always_first"):
        print(cond, {k: round(v["strict"], 2) for k, v in summary[cond].items()})
    print("rule parser routing:", {k: dict(v) for k, v in summary["rule_parser_routing"].items()})


if __name__ == "__main__":
    main()
