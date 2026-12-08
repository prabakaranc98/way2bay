"""The checker for discovery tasks (C08). Deterministic; no model decides anything here.

Each pick {name, station, why} is resolved against the published data and given one status:
  invented     no place by that name in the data
  ambiguous    a common name (more than 3 places) with no station that pins one down
  wrong_kind   real, but not a kind the person likes
  off_request  real and of a liked kind, but not within the walk of any station the request allows
  known        fits, but the person already knows it (near their home station)
  lookup       fits, but a search box returns it for the literal request (the person could have found it)
  discovered   fits, and is neither known nor a lookup result: what discovery adds over retrieval
  duplicate    the same place as an earlier pick
Also per pick: long_tail (no Wikipedia article in any language) and path_ok (the station given is allowed and within
the walk). A task passes when at least `min_valid` picks fit and at least `min_discovered` are discovered (stated
before any run, 2026-12-07). Names resolve leniently, as in verify.py: any record with the name may satisfy a check.
"""
from __future__ import annotations

import discover as D
import geo
from solver import matches, walk_min

CHECKER = "discover-check-2 (2026-12-08)"  # v1 matched names by substring and let a station rescue a generic name:
# "Bookstore" x5 at allowed stations passed 14 of 25 tasks (eval audit, 2026-12-08). v2: exact names first; a name shared
# by more than SHARED places counts only when exactly one of them is within the walk of the stated station; a chain
# (more than CHAIN places share the name) fits but is never a discovery.
SHARED, CHAIN = 3, 20
FITS = ("known", "lookup", "discovered", "chain")


def _pick_status(p, v, allowed, seen):
    name = p.get("name") if isinstance(p, dict) else str(p)
    st = D.station(p.get("station")) if isinstance(p, dict) and p.get("station") else None
    w = v["walk_max"] + v.get("walk_tolerance_min", 0.5)
    cands = [m for m in matches(name) if m["kind"] in ("place", "essential")]
    out = {"name": name, "station": st["name"] if st else (p.get("station") if isinstance(p, dict) else None)}
    if not cands:
        return out | {"status": "invented"}
    exact = [m for m in cands if geo.norm(m["name"]) == geo.norm(name or "")]
    cands = exact or cands  # a name, not a fragment of many names
    near = [m for m in cands if st and walk_min(st, m) <= w]
    pool = near or cands
    if len(cands) > SHARED and len(near) != 1:
        return out | {"status": "ambiguous", "matches": len(cands)}
    liked = [m for m in pool if m["cat"] in v["kinds"]]
    if not liked:
        return out | {"status": "wrong_kind", "kind": pool[0]["cat"]}
    fits = [m for m in liked if any(walk_min(s, m) <= w for s in allowed)]
    if not fits:
        return out | {"status": "off_request", "kind": liked[0]["cat"]}
    known, lookup = set(v["known"]), set(v["lookup"])
    novel = [m for m in fits if str(m["id"]) not in known and str(m["id"]) not in lookup]
    m = (novel or fits)[0]
    key = str(m["id"])
    status = ("duplicate" if key in seen else "chain" if len(exact) > CHAIN else
              "discovered" if novel else "known" if key in known else "lookup")
    seen.add(key)
    return out | {"status": status, "id": key, "kind": m["cat"], "fame": m.get("fame") or 0, "long_tail": not (m.get("fame") or 0),
                  "path_ok": bool(st) and st["id"] in {s["id"] for s in allowed} and walk_min(st, m) <= w,
                  "via": min(allowed, key=lambda s: walk_min(s, m))["name"]}


def check(item, answer) -> tuple[bool, list[dict]]:
    v = item["verify"]
    picks = (answer or {}).get("picks") if isinstance(answer, dict) else None
    if not isinstance(picks, list) or not picks:
        return False, [{"check": "answered", "ok": False, "note": "no picks"}]
    allowed = [s for s in (D.station(n) for n in v["stations"]) if s]
    seen: set = set()
    detail = [_pick_status(p, v, allowed, seen) for p in picks[:5]]
    fit = [d for d in detail if d["status"] in FITS]
    disc = [d for d in detail if d["status"] == "discovered"]
    res = [
        {"check": "valid", "ok": len(fit) >= v["min_valid"], "note": f"{len(fit)}/{len(detail)} picks fit the request", "n": len(fit)},
        {"check": "discovered", "ok": len(disc) >= v["min_discovered"], "note": f"{len(disc)} neither known nor a lookup result", "n": len(disc)},
        {"check": "picks", "ok": True, "note": ", ".join(f"{d['status']}" for d in detail), "detail": detail,
         "stations": len({d.get("via") for d in fit}), "kinds": len({d.get("kind") for d in fit}),
         "long_tail": sum(1 for d in fit if d.get("long_tail")), "path_ok": sum(1 for d in fit if d.get("path_ok"))},
    ]
    return all(r["ok"] for r in res), res
