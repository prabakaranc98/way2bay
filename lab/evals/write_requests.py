"""Write the person-facing parts of v2 tasks with the writer agents, and check them with code. Paid, small.

    .venv/bin/python lab/evals/write_requests.py --skeleton lab/data/baygeobench_decide_v2_skeleton.json --max-usd 0.05

1. **Profiles:** the profile writer turns each persona's structured facts into a short paragraph an assistant would keep
   about its user (lab/data/persona_profiles.json, keyed by persona and a hash of its facts). Code checks that every
   station name, every number of minutes and every weekly place survives; a profile that drops a fact is rejected.
2. **Requests:** the request writer turns each task's checkable core (situation, decision, objectives) into what the
   person would type. Code checks: at most 80 words, every objective named, anything not in the profile (a friend's
   station) named, no answer format and no house rules in it.
3. Writes the candidates next to the skeleton (`*_v2_candidates.json`): text = the request + the answer format line;
   profile and assumptions travel with the item and reach the agent as context (lab/evals/run.py).
Both writers are DeepSeek V4.1 Flash by default; the task auditor is another family (lab/evals/audit_tasks.py).
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

PROFILES = LAB / "data" / "persona_profiles.json"


def facts(p):
    wk = "\n".join(f"- {x['place']}, near {x['station']}, {x['day']}" for x in p["weekly"])
    return (f"About them, in their own words: {p['about']}\nHome: near {p['home_station']}\nWeekly places:\n{wk}\n"
            f"Kinds of place they like: {', '.join(k.replace('_', ' ') for k in p['likes'])}\n"
            f"Walks at most {p['walk_max']} minutes from a station. Rides at most {p['ride_max']} minutes for an outing, and at most "
            f"{p['ride_max'] + 15} minutes home from a weekly place.")


def fhash(p):
    return hashlib.sha256(facts(p).encode()).hexdigest()[:16]


def profile_ok(p, text):
    t = text.lower()
    need = [p["home_station"]] + [x["station"] for x in p["weekly"]] + [str(p["walk_max"]), str(p["ride_max"]), str(p["ride_max"] + 15)]
    missing = [n for n in need if n.lower() not in t]
    words = len(text.split())
    given = facts(p).lower()
    invented = [w for w in ("she", "her", "he", "his", "him", p["id"].lower()) if re.search(rf"\b{w}\b", t) and not re.search(rf"\b{w}\b", given)]
    if missing or invented:
        return False, "; ".join(x for x in (f"missing {missing}" if missing else "", f"uses {invented} (say 'they')" if invented else "") if x)
    return 60 <= words <= 180, f"{words} words"


def request_ok(it, d):
    t = d["request"]
    probs = []
    if len(t.split()) > 60:
        probs.append(f"{len(t.split())} words")
    if re.search(r"answer with|\{|straight line|07-10|× 1\.3|pareto", t, re.I):
        probs.append("format, jargon or house rules in the request")
    if re.search(r"\bweigh|\bpriorit|most important|above all|heavily", t, re.I):
        probs.append("adds a weighting the task does not have")
    if re.search(r"^(same|again|also|and )|same thing|as before|like last time", t.strip(), re.I):
        probs.append("refers to an earlier message the agent never saw")
    if re.search(r"\b(she|her|hers|he|him|his)\b", t, re.I):
        probs.append("gives someone a gender")
    if it["verify"]["format"] == "options" and not re.search(r"\b(options|every|all|which stations|worth considering|shortlist|list)\b", t, re.I):
        probs.append("does not ask for every option")
    nip = it["need"].get("not_in_profile")
    if nip:
        st = re.search(r"near (.+)$", nip)
        if st and st.group(1).lower().split(" bart")[0].split(" caltrain")[0] not in t.lower():
            probs.append(f"does not name {st.group(1)}")
    return not probs, "; ".join(probs)


async def main_async(a):
    from agents.evaluator.request_writer import build_profile_writer, build_writer, render, render_profiles
    from agents.models import make_model
    from evals import ledger
    model, mid = make_model(a.model, 16000), a.model.split(":", 1)[1]
    sk = json.loads(Path(a.skeleton).read_text())
    personas = {p["id"]: p for p in json.loads((LAB / "data" / "discovery_personas.json").read_text())["personas"]}
    store = json.loads(PROFILES.read_text()) if PROFILES.exists() else {}
    spent = 0.0

    async def call(build, content):
        nonlocal spent
        tracer, agent = build(model, mid)
        out = await asyncio.wait_for(agent.ainvoke({"messages": [{"role": "user", "content": content}]}), a.timeout)
        spent += tracer.cost
        ledger.record("evaluator:writer", mid, tracer.cost, tracer.estimated)
        return out.get("structured_response")

    # 1. profiles
    need = [p for pid, p in personas.items() if store.get(pid, {}).get("hash") != fhash(p) and any(i["persona"] == pid for i in sk["items"])]
    feedback = {}
    for attempt in range(3):  # a corrective loop: a rejected profile goes back with what code found missing
        if not need or spent >= a.max_usd:
            break
        fx = lambda p: facts(p) + (f"\nYour last draft was rejected: {feedback[p['id']]}. Keep those exactly." if p["id"] in feedback else "")  # noqa: E731
        res = await call(build_profile_writer, render_profiles(need, fx))
        for pr in (res.profiles if res else []):
            p = personas.get(pr.id)
            ok, why = profile_ok(p, pr.profile) if p else (False, "unknown id")
            print(f"  profile {pr.id}: {'kept' if ok else 'rejected'} ({why})")
            if ok:
                store[pr.id] = {"hash": fhash(p), "profile": pr.profile, "writer": mid}
            elif p:
                feedback[pr.id] = why
        need = [p for p in need if store.get(p["id"], {}).get("hash") != fhash(p)]
    PROFILES.write_text(json.dumps(store, indent=1, ensure_ascii=False))
    # 2. requests
    items = [it for it in sk["items"] if it["persona"] in store]
    dest = Path(a.skeleton.replace("_skeleton", "_candidates"))
    prev = {x["id"]: x for x in json.loads(dest.read_text())["items"]} if dest.exists() else {}
    drafts = {i: x["request"] for i, x in prev.items() if x.get("profile") == store.get(x["persona"], {}).get("profile")}  # still valid
    for attempt in range(3):
        todo = [it for it in items if it["id"] not in drafts]
        for i in range(0, len(todo), a.batch):
            if spent >= a.max_usd:
                break
            res = await call(build_writer, render([{**it, "profile": store[it["persona"]]["profile"]} for it in todo[i:i + a.batch]]))
            got = {d.id for d in (res.drafts if res else [])}
            for it in todo[i:i + a.batch]:
                if it["id"] not in got:
                    print(f"  request {it['id']}: not returned")
            for d in (res.drafts if res else []):
                it = next((x for x in todo if x["id"] == d.id), None)
                if it:
                    ok, why = request_ok(it, d.model_dump())
                    print(f"  request {d.id}: {'kept' if ok else 'rejected'} {why}")
                    if ok:
                        drafts[d.id] = d.request
    out = []
    for it in items:
        if it["id"] in drafts:
            x = {k: v for k, v in it.items() if k != "need"}
            x.update(text=drafts[it["id"]] + "\n\n" + it["answer_format"], request=drafts[it["id"]], profile=store[it["persona"]]["profile"],
                     priorities=it.get("priorities") or (f"For {it['need']['situation']}, they have said what matters to them: " + "; ".join(it["need"]["objectives"]) + "."),
                     need=it["need"], writer=mid)
            out.append(x)
    bench = {**{k: v for k, v in sk.items() if k != "items"}, "version": sk["version"].replace("skeleton", "candidates"), "n": len(out), "items": out}
    dest.write_text(json.dumps(bench, indent=1, ensure_ascii=False))
    print(f"{len(out)} of {len(sk['items'])} tasks written -> {dest} · writers ${spent:.4f} · ledger ${ledger.spent():.4f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skeleton", required=True)
    ap.add_argument("--model", default="openrouter:deepseek/deepseek-v4.1-flash-1017")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--max-usd", type=float, default=0.05)
    ap.add_argument("--timeout", type=float, default=400)
    asyncio.run(main_async(ap.parse_args()))


if __name__ == "__main__":
    main()
