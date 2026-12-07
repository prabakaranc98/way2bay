"""What answering each BayGeoBench item takes: the reference tool calls, and the answer read from their output.

Used three ways, so they stay one definition:
- the scripted `oracle` model makes exactly these calls (free plumbing check through the real agent + MCP),
- the trajectory evaluator compares an agent's calls with them (agentevals, superset match),
- the evidence check asks whether a tool output held the deciding value (the failure taxonomy).
"""
from __future__ import annotations

import json

import geo


def reference_calls(item) -> list[tuple[str, dict]]:
    if item.get("gold_sql"):  # v0.2: the reference is the gold query itself
        return [("atlas_sql", {"query": item["gold_sql"]})]
    a, s = item["args"], item["skill"]
    return {
        "containment": lambda: [("find_place", {"name": a["place"]})],
        "walk_time": lambda: [("geo_relation", {"a": a["a"], "b": a["b"]})],
        "nearest_station": lambda: [("nearest_station", {"name": a["place"]})],
        "transit_time": lambda: [("transit_minutes", {"station": a["station"], "target": a["target"]})],
        "rent_compare": lambda: [("area_profile", {"neighborhood": a["a"]}), ("area_profile", {"neighborhood": a["b"]})],
        "hills_compare": lambda: [("area_profile", {"neighborhood": a["a"]}), ("area_profile", {"neighborhood": a["b"]})],
        "count_nearby": lambda: [("count_nearby", {"category": a["category"], "place": a["place"], "walk_min": a["walk_min"]})],
        "fame_compare": lambda: [("place_fame", {"name": a["a"]}), ("place_fame", {"name": a["b"]})],
        "direction": lambda: [("geo_relation", {"a": a["a"], "b": a["b"]})],
        "freshness": lambda: [("mobility_status", {"operator": a["operator"]})],
    }[s]()


def _json(text):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None


def answer_from(item, outputs: list[str]):
    """The answer the reference calls' outputs give, in order (the oracle's answer)."""
    if item.get("gold_sql"):  # first value of the first data row of the CSV
        lines = [l for l in (outputs[0] or "").splitlines() if l.strip()]
        return lines[1].split(",")[0].strip('"') if len(lines) > 1 else None
    o = [_json(t) for t in outputs]
    a, s = item["args"], item["skill"]
    if s == "containment":
        return (o[0] or [{}])[0].get("sf_neighborhood")
    if s in ("walk_time",):
        return o[0].get("walk_min")
    if s == "nearest_station":
        return o[0].get("station")
    if s == "transit_time":
        return o[0].get("typical_min")
    if s in ("rent_compare", "hills_compare"):
        k = "rent_median_wavg" if s == "rent_compare" else "slope_mean_pct"
        return a["a"] if o[0][k] > o[1][k] else a["b"]
    if s == "count_nearby":
        return o[0].get("count")
    if s == "fame_compare":
        return a["a"] if o[0]["wikipedia_languages"] > o[1]["wikipedia_languages"] else a["b"]
    if s == "direction":
        return o[0].get("direction_of_b_from_a")
    if s == "freshness":
        return "yes" if (o[0].get("status") or "").lower().startswith("public") else "no"
    return None


# ------------------------------------------------------------------ evidence (failure taxonomy)
KEY = {"containment": "sf_neighborhood", "walk_time": "walk_min", "nearest_station": "station", "transit_time": "typical_min",
       "count_nearby": "count", "direction": "direction_of_b_from_a", "freshness": "status"}


def _walk(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v)


def had_evidence(item, tool_outputs: list[str]) -> bool | None:
    """Did any tool output hold the deciding value? JSON outputs (map tools) by key; text outputs (SQL) by match."""
    from score import correct
    s, gold = item["skill"], item["gold"]
    dicts = [d for t in tool_outputs for d in _walk(_json(t))]
    texts = [geo.norm(t) for t in tool_outputs if _json(t) is None]
    if item.get("gold_sql"):  # v0.2: the gold value appears in some output (numbers within tolerance)
        import re
        blob = " ".join(texts + [geo.norm(json.dumps(d)) for d in dicts])
        if item["answer_type"] == "number":
            return any(correct(item, float(n))[0] for n in re.findall(r"-?\d+(?:\.\d+)?", blob))
        return geo.norm(gold) in blob
    if s in KEY:
        k = KEY[s]
        for d in dicts:
            if k in d:
                v = d[k]
                if s == "freshness":
                    v = "yes" if str(v).lower().startswith("public") else "no"
                if correct(item, v)[0]:
                    return True
        if s in ("walk_time", "transit_time", "count_nearby"):
            import re
            return any(correct(item, float(n))[0] for t in texts for n in re.findall(r"-?\d+(?:\.\d+)?", t))
        return any(geo.norm(gold) in t for t in texts) if texts else False
    # comparisons: both entities' values were fetched
    a, b = geo.norm(item["args"]["a"]), geo.norm(item["args"]["b"])
    names = {geo.norm(d.get("neighborhood") or d.get("name") or "") for d in dicts}
    if names & {a} and names & {b}:
        return True
    return all(any(x in t for t in texts) for x in (a, b)) if texts else False


# ------------------------------------------------------------------ C04: the spec a correct translation would write
CAT_WORD = {"books": "bookshop", "cafe": "café", "gallery": "art gallery", "historic": "historic site", "artwork": "public art",
            "stage": "theater", "laundry": "laundromat", "grocery": "grocery store"}


def gold_spec(item) -> dict | None:
    """The solver spec that encodes a life task's constraints exactly (None for abstain)."""
    v = item.get("verify") or {}
    w = lambda cs: [CAT_WORD.get(c, c) for c in cs]  # noqa: E731
    f = v.get("family")
    if f == "explore":
        return {"goal": "walk", "anchor": v["anchor"]["name"], "kinds": w(v["categories"]), "leg_max_min": v["leg_max"], "total_max_min": v["total_max"]}
    if f == "living":
        return {"goal": "nearby", "anchor": v["anchor"]["name"], "kinds": w(v["categories"]), "within_min": v["leg_max"]}
    if f == "memory":
        return {"goal": "nearby", "anchor": v["home"]["name"], "kinds": w(v["categories"]), "within_min": v["leg_max"], "exclude": v["been"]}
    if f == "experience":
        return {"goal": "weekend", "anchor": v["anchor"]["name"], "kinds": w(v["categories"]), "fame_min": v["fame_min"], "radius_km": v["radius_km"]}
    if f == "opportunities":
        return {"goal": "companies", "stages": v["stages"], "system": v["systems"][0], "within_min": v["leg_max"], "count": v["count"]}
    if f == "routine":
        return {"goal": "home_city", "stanford_days": v["stanford_days"], "berkeley_days": v["berkeley_days"], "max_hud_studio": v["budget"],
                "exclude": v.get("exclude", [])}
    return None


def answer_from_solution(item, sol) -> dict | None:
    """Turn the solver's output into the task's answer format (what an agent that trusts the solver would say)."""
    f = item["verify"]["family"]
    if f in ("explore", "experience"):
        return {"stops": [{"name": s["name"], "id": s["id"]} for s in sol["plans"][0]["stops"]]} if sol.get("plans") else None
    if f in ("living", "memory"):
        return {"stops": [{"name": k["options"][0]["name"], "id": k["options"][0]["id"]} for k in sol.get("found", [])]} or None
    if f == "opportunities":
        return {"companies": [{"company": m["company"], "station": m["station"]} for m in sol.get("matches", [])[: sol.get("count_requested", 3)]]}
    if f == "routine":
        return {"city": sol["ranked"][0]["city"], "weekly_minutes": sol["ranked"][0]["weekly_minutes"]} if sol.get("ranked") else None
    return None
