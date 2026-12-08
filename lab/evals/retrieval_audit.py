"""Retrieval audit (C08): each retriever on its own, no LLM, on the 25 discovery requests.

    .venv/bin/python lab/evals/retrieval_audit.py      # -> lab/results/RETRIEVAL_AUDIT.md + retrieval_audit.json

The query is built from the persona alone (their curiosity and the kinds they like), the same for every retriever. For the
top k results of each, the checker says how many fit the request (real, a liked kind, within the walk of a station the
request allows) and how many are discovered (fit, not known, not what the keyword search returns for the request).
Retrievers: keyword (the search box), BM25, dense, hybrid, anywhere in the Bay, with and without a filter on the liked
kinds; hybrid near every station the request allows (the best a search agent could do by covering the route); and
knowledge-graph RAG from the request's start station within its riding limit. Separates "the retriever cannot find it"
from "the agent did not look where the request allows".
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

import discover as D  # noqa: E402
import graph as G  # noqa: E402
import kgrag as K  # noqa: E402
import semsearch as S  # noqa: E402
from evals.verify_discover import _pick_status  # noqa: E402

K_TOP = 10


def main():
    items = json.loads((LAB / "data" / "baygeobench_discovery_candidates.json").read_text())["items"]
    personas = {p["id"]: p for p in json.loads((LAB / "data" / "discovery_personas.json").read_text())["personas"]}
    recs, docs = S.corpus()
    g = G.G()
    near_st = lambda t: (g["near_station"].get(id(t)) or (None, None))[0]  # noqa: E731
    out = defaultdict(lambda: {"fit": 0, "disc": 0, "n": 0})
    for it in items:
        p, v = personas[it["persona"]], it["verify"]
        allowed = [s for s in (D.station(n) for n in v["stations"]) if s]
        query = f"{p['curiosity']} {' '.join(k.replace('_', ' ') for k in p['likes'])}"
        def score(name, results):
            for nm, st in results[:K_TOP]:
                d = _pick_status({"name": nm, "station": st}, v, allowed, set())
                out[name]["n"] += 1
                out[name]["fit"] += d.get("status") in ("discovered", "lookup", "known")
                out[name]["disc"] += d.get("status") == "discovered"
        allidx = list(range(len(recs)))
        kidx = [i for i in allidx if recs[i].get("cat") in set(p["likes"])]
        for mode in ("bm25", "dense", "hybrid"):
            for label, idx in ((mode, allidx), (f"{mode} + kinds filter", kidx)):
                order = S.rank(query, idx, mode)[:K_TOP]
                score(label, [(recs[idx[k]]["name"], (near_st(recs[idx[k]]) or {}).get("name")) for k in order])
        kw = D.search(" ".join(p["likes"]), None)[:K_TOP]
        score("keyword", [(t["name"], (near_st(t) or {}).get("name")) for _, _, _, t in kw])
        # spatially complete: hybrid near every allowed station, top 2 each, best overall
        cover = []
        for s in allowed:
            r = S.semantic_search(query, near=s["name"], max_walk=v["walk_max"], kinds=p["likes"], limit=2)
            cover += [(x["name"], s["name"]) for x in r.get("results", [])]
        score("hybrid near every allowed station", cover)
        start = p["weekly"][0]["station"] if it["skill"] == "way_home" else p["home_station"]
        mins = max((D.execute([{"op": "route", "from": p["weekly"][0]["station"], "to": p["home_station"]}]).get("stations") or {0: {"ride": 30}}).values(),
                   key=lambda x: x["ride"])["ride"] if it["skill"] == "way_home" else p["ride_max"]
        r = K.kg_retrieve(query, from_station=start, max_minutes=mins, max_walk=v["walk_max"], limit=K_TOP)
        score("knowledge-graph RAG", [(x["name"], x["station"]) for x in r.get("results", [])])
        prog = D.run(it["reference_program"][:-1] + [{"op": "limit", "n": K_TOP}]) if it.get("reference_program") else {"results": []}
        score("graph program (reference)", [(x["name"], x["station"]) for x in prog.get("results", [])])
    rows = sorted(({"retriever": k, "results": v_["n"], "fit": round(v_["fit"] / v_["n"], 3), "discovered": round(v_["disc"] / v_["n"], 3)}
                   for k, v_ in out.items()), key=lambda r: r["discovered"])
    (LAB / "results" / "retrieval_audit.json").write_text(json.dumps(rows, indent=1))
    L = ["# Retrieval audit: each retriever on its own (C08)", "",
         f"No LLM. The query is the persona's curiosity and liked kinds; top {K_TOP} results per request, 25 requests; the checker "
         "decides. *Fit* = real, a liked kind, within the walk of a station the request allows. *Discovered* = fit, not known, "
         "not what the keyword search returns for the request.", "",
         "| retriever | results | fit the request | discovered |", "|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['retriever']} | {r['results']} | {r['fit']:.0%} | {r['discovered']:.0%} |")
    (LAB / "results" / "RETRIEVAL_AUDIT.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[5:]))


if __name__ == "__main__":
    main()
