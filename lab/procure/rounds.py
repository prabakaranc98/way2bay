"""Funding-round refresh from Firecrawl provider data: extract -> clean -> verify -> propose -> (gated) apply.

    .venv/bin/python lab/procure/rounds.py propose [--raw data/raw/firecrawl/2026-12-07]   # writes proposals, changes nothing
    .venv/bin/python lab/procure/rounds.py apply --ids openai,anthropic                     # merges accepted proposals

Input: raw provider responses saved by the get step (any JSON holding Fireround round records: dicts with `company`,
`amount`, `announced_on`, `certainty`, `evidence`, `primary_source`, `sources`).
Verify (deterministic):
  - the company matches a row of data/curated/ai_companies.csv (normalised name, or domain);
  - the round is newer than the row's last round (or the same round, filling a missing valuation);
  - certainty is "announced" (kept) or "reported" (kept, flagged in notes); "expected"/"unconfirmed" are dropped;
  - the evidence sentence states the amount (its number appears in the sentence);
  - at least one source URL, preferring the company's own (primary_source.kind == company) or a tier-1 publisher;
  - the headquarters or our row says Bay Area (a sanity check, not a filter).
Proposals: lab/results/procure/rounds_proposals.{json,md}. Apply writes only accepted rows, appends to the research log,
and never touches other columns.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "data" / "curated" / "ai_companies.csv"
LOG = ROOT / "data" / "curated" / "ai_companies_log.md"
OUT = ROOT / "lab" / "results" / "procure"
TIER1 = ("reuters.com", "bloomberg.com", "techcrunch.com", "ft.com", "wsj.com", "forbes.com", "cnbc.com", "theinformation.com",
         "axios.com", "nytimes.com", "businesswire.com", "prnewswire.com", "globenewswire.com")
BAY = ("san francisco", "palo alto", "mountain view", "menlo park", "berkeley", "oakland", "san mateo", "redwood city", "san jose",
       "sunnyvale", "santa clara", "south san francisco", "emeryville", "burlingame", "los altos", "cupertino", "foster city", "ca")
VAL_COLS = ["valuation_usd", "valuation_date", "valuation_source_url", "valuation_basis"]
FETCH = False  # set by `propose --fetch`


def norm(s):
    s = re.sub(r"\b(inc|corp|corporation|ltd|labs?|technologies|ai)\b\.?", " ", (s or "").lower())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def fetch_check(url, amount_m, company):
    """Independent check: fetch the cited page over plain HTTP (no Firecrawl) and look for the amount and the company."""
    import html as _html
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (way2bay data check)"})
        with urllib.request.urlopen(req, timeout=20) as r:
            text = _html.unescape(re.sub(r"<[^>]+>", " ", r.read(800_000).decode("utf-8", "ignore")))
    except Exception as e:  # noqa: BLE001
        return None, f"fetch failed: {type(e).__name__}", ""
    t = " ".join(text.split()).replace(",", "")
    has_amt = states(t, amount_m)
    has_co = norm(company).split()[0] in norm(t) if norm(company) else False
    return has_amt and has_co, f"page states amount: {has_amt}; names company: {has_co}", t


def states(text, amount_m):
    """Does the text state this many USD millions (as millions or billions, with or without a unit)?"""
    if amount_m is None:
        return False
    t = text.lower().replace(",", "")
    forms = {f"{amount_m:g} million", f"{amount_m:g}m", f"{amount_m:g} mn", f"${amount_m:g}"}
    if amount_m >= 1000:
        forms |= {f"{amount_m / 1000:g} billion", f"{amount_m / 1000:g}b", f"${amount_m / 1000:g}b", f"{amount_m / 1000:g} bn"}
    return any(f in t for f in forms)


def money_m(x):
    """USD millions from {usd_millions} or text like "$3 billion", "$750M", "$1.25 trillion"; None if not stated."""
    if isinstance(x, dict):
        return x.get("usd_millions")
    if not isinstance(x, str):
        return None
    m = re.search(r"\$?\s*([\d.,]+)\s*(trillion|billion|bn|b|million|mn|m)\b", x.replace(",", ""), re.I)
    if not m:
        return None
    n, unit = float(m.group(1)), m.group(2).lower()
    return n * (1e6 if unit.startswith("t") else 1e3 if unit in ("billion", "bn", "b") else 1)


def records(obj):
    if isinstance(obj, dict):
        if "company" in obj and "amount" in obj and "announced_on" in obj:
            yield obj
            return
        for v in obj.values():
            yield from records(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from records(v)


def load_rows():
    with CSV.open(newline="") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def verify(rec, row):
    why = []
    cert = rec.get("certainty")
    if cert not in ("announced", "reported"):
        return False, [f"certainty {cert}"]
    amt = (rec.get("amount") or {}).get("usd_millions")
    if amt is None:
        return False, ["no amount"]
    nums = re.findall(r"\d+(?:\.\d+)?", (rec.get("evidence") or "").replace(",", ""))
    if not any(abs(float(n) - amt) < 0.05 * amt or abs(float(n) * 1000 - amt) < 0.05 * amt for n in nums):
        why.append("evidence sentence does not state the amount")
    srcs = [s.get("url", "") for s in rec.get("sources") or []] + [(rec.get("primary_source") or {}).get("url", "")]
    if not any(srcs):
        return False, ["no source"]
    tier = (rec.get("primary_source") or {}).get("kind") == "company" or any(any(t in u for t in TIER1) for u in srcs)
    if not tier:
        why.append("no company or tier-1 source")
    hq = ((rec.get("company") or {}).get("headquarters") or "").lower()
    if hq and not any(b in hq for b in BAY) and "san francisco" not in (row.get("bay_office_city") or "").lower():
        why.append(f"headquarters {hq!r} (Bay office per our row: {row.get('bay_office_city')})")
    if cert == "reported":
        why.append("reported, not announced")
    return not any(w.startswith(("evidence", "no company")) for w in why), why


def propose(raw_dir: Path):
    fields, rows = load_rows()
    by_name = {norm(r["name"]): r for r in rows}
    recs = []
    for f in sorted(raw_dir.glob("*.json")) + sorted(raw_dir.glob("*.jsonl")):
        if f.suffix == ".jsonl":
            recs += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        else:
            recs += list(records(json.loads(f.read_text())))
    seen, props = set(), []
    for rec in sorted(recs, key=lambda r: r.get("announced_on") or "", reverse=True):
        c = rec.get("company") or {}
        row = by_name.get(norm(c.get("name")))
        if not row or (row["id"], rec.get("id")) in seen:
            continue
        seen.add((row["id"], rec.get("id")))
        newer = (rec.get("announced_on") or "") > (row.get("last_round_date") or "")
        same = (rec.get("announced_on") or "")[:7] == (row.get("last_round_date") or "")[:7]
        val_m = money_m(rec.get("valuation"))
        if not newer and not (same and val_m and not row.get("valuation_usd")):
            continue
        ok, why = verify(rec, row)
        try:
            old_amt = float(row.get("last_round_usd") or 0) / 1e6
        except ValueError:
            old_amt = 0
        if newer and old_amt and abs(rec["amount"]["usd_millions"] - old_amt) <= 0.05 * old_amt:
            ok = False
            why.append("same amount as the existing last round: possibly the same round with a later date (held)")
        src = (rec.get("primary_source") or {}).get("url") or (rec.get("sources") or [{}])[0].get("url")
        change = {}
        if newer:
            change.update({"last_round": rec.get("stage_as_written") or rec.get("stage"), "last_round_usd": str(int(rec["amount"]["usd_millions"] * 1e6)),
                           "last_round_date": rec.get("announced_on"), "last_round_source_url": src})
        if val_m:
            change.update({"valuation_usd": str(int(val_m * 1e6)), "valuation_date": rec.get("announced_on"), "valuation_source_url": src})
        page = ""
        if ok and FETCH:
            good, note, page = fetch_check(src, rec["amount"]["usd_millions"], row["name"])
            why.append(note)
            ok = bool(good)
        if val_m:  # a valuation must itself be stated, in the evidence or on the fetched page, and its basis recorded
            ev = (rec.get("evidence") or "") + " " + page
            if not states(ev, val_m):
                change = {k: v for k, v in change.items() if not k.startswith("valuation")}
                why.append("valuation not stated on the page or in the evidence: dropped")
            else:
                basis = "pre-money" if re.search(r"pre[- ]money", ev, re.I) else "post-money" if re.search(r"post[- ]money", ev, re.I) else "as reported"
                change["valuation_basis"] = basis
            if not change:
                continue
        props.append({"id": row["id"], "name": row["name"], "round_id": rec.get("id"), "certainty": rec.get("certainty"),
                      "accept": ok, "flags": why, "evidence": rec.get("evidence"), "sources": [s.get("url") for s in rec.get("sources") or []][:4],
                      "old": {k: row.get(k) for k in change}, "new": change})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rounds_proposals.json").write_text(json.dumps({"made": str(dt.date.today()), "records_read": len(recs), "proposals": props}, indent=1))
    L = [f"# Funding-round proposals ({dt.date.today()})", "", f"{len(recs)} provider records read; {len(props)} proposals for our 150 companies; "
         f"{sum(p['accept'] for p in props)} pass verification. Nothing is applied until `rounds.py apply`.", "",
         "| Company | Change | Certainty | Verified | Flags | Evidence |", "|---|---|---|---|---|---|"]
    for p in props:
        ch = "; ".join(f"{k}: {p['old'].get(k) or '—'} → {v}" for k, v in p["new"].items() if not k.endswith("_url"))
        L.append(f"| {p['name']} | {ch} | {p['certainty']} | {'yes' if p['accept'] else 'no'} | {'; '.join(p['flags']) or '—'} | {(p['evidence'] or '')[:140]} |")
    (OUT / "rounds_proposals.md").write_text("\n".join(L) + "\n")
    print(f"{len(recs)} records, {len(props)} proposals, {sum(p['accept'] for p in props)} verified -> lab/results/procure/rounds_proposals.md")


def apply(ids, basis="post-money"):
    """Apply accepted proposals. Valuations are kept only when their stated basis is in `basis` (owner's policy:
    record a valuation only when the source says post-money, unless told otherwise); round updates always apply."""
    fields, rows = load_rows()
    props = json.loads((OUT / "rounds_proposals.json").read_text())["proposals"]
    chosen = [p for p in props if p["accept"] and (not ids or p["id"] in ids)]
    allowed = set(basis.split(","))
    for p in chosen:
        if p["new"].get("valuation_basis") and p["new"]["valuation_basis"] not in allowed:
            held = {k: p["new"].pop(k) for k in list(p["new"]) if k.startswith("valuation")}
            p.setdefault("held", held)
    chosen = [p for p in chosen if p["new"]]
    for c in VAL_COLS:
        if c not in fields:
            fields.append(c)
    by_id = {r["id"]: r for r in rows}
    log = [f"\n## Refresh {dt.date.today()} (Firecrawl provider fireround, via lab/procure/rounds.py)\n"]
    for p in chosen:
        r = by_id[p["id"]]
        for k, v in p["new"].items():
            r[k] = v
        note = f"[{dt.date.today()}] {p['round_id']} ({p['certainty']}): {p['evidence']}"
        r["notes"] = (r.get("notes") or "") + (" | " if r.get("notes") else "") + note
        log.append(f"- **{p['name']}**: " + "; ".join(f"{k} {p['old'].get(k) or '—'} → {v}" for k, v in p["new"].items()) + f" (sources: {', '.join(p['sources'][:2])})")
    with CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    with LOG.open("a") as f:
        f.write("\n".join(log) + "\n")
    held = [p for p in json.loads((OUT / "rounds_proposals.json").read_text())["proposals"] if p["accept"]]
    print(f"applied {len(chosen)} proposals to {CSV.relative_to(ROOT)}; log appended; valuations held for the owner where the basis "
          f"was not {basis}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("propose"); p1.add_argument("--raw", default=str(ROOT / "data" / "raw" / "firecrawl" / str(dt.date.today())))
    p1.add_argument("--fetch", action="store_true", help="confirm each accepted proposal on its cited page (plain HTTP)")
    p2 = sub.add_parser("apply"); p2.add_argument("--ids", default="")
    p2.add_argument("--basis", default="post-money", help="valuation bases to record (comma list); others are held for the owner")
    a = ap.parse_args()
    if a.cmd == "propose":
        global FETCH
        FETCH = a.fetch
        propose(Path(a.raw))
    else:
        apply([i for i in a.ids.split(",") if i], a.basis)


if __name__ == "__main__":
    sys.exit(main())
