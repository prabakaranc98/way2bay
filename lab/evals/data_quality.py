"""Data quality of the world model: freshness, completeness, provenance, consistency. Deterministic, no network.

    .venv/bin/python lab/evals/data_quality.py      # -> lab/results/DATA_QUALITY.md, lab/results/data_quality.json

Layers scored now: AI companies (funding, rounds, valuations, offices), and provenance coverage of every published field
(meta.json). Each problem is listed per record, so the gis-steward can fix records in order and re-score.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
DATA = ROOT / "site" / "data"
TODAY = dt.date(2026, 12, 7)


def age_days(s):
    try:
        return (TODAY - dt.date.fromisoformat(str(s)[:10])).days
    except (TypeError, ValueError):
        return None


def companies():
    d = json.loads((DATA / "ai_companies.json").read_text())
    cos = d["companies"]
    rows, issues = [], []
    for c in cos:
        p = []
        fa, lr = age_days(c.get("funding_as_of")), age_days(c.get("last_round_date"))
        if c.get("funding_usd") is None:
            p.append("no funding total")
        elif not c.get("funding_src"):
            p.append("funding total without a source")
        if c.get("funding_usd") is not None and fa is None:
            p.append("funding total undated")
        if fa is not None and fa > 180:
            p.append(f"funding total {fa} days old")
        if c.get("last_round_date") and c.get("funding_as_of") and str(c["funding_as_of"]) < str(c["last_round_date"]):
            p.append("total dated before the last round (out of date)")
        if not c.get("last_round"):
            p.append("no last round")
        elif not c.get("last_round_src"):
            p.append("last round without a source")
        if lr is not None and lr > 365 and c.get("stage") not in ("public", "acquired"):
            p.append(f"last round {lr} days ago: check for a newer one")
        if c.get("funding_usd") and c.get("last_round_usd") and c["last_round_usd"] > c["funding_usd"] * 1.01:
            p.append("last round larger than the total")
        if not any(k.startswith("valuation") for k in c):
            p.append("no valuation")
        if c.get("precision") != "street":
            p.append("office known only to the city")
        if not c.get("figures_verified"):
            p.append("figures not verified")
        rows.append({"name": c["name"], "stage": c.get("stage"), "funding_usd": c.get("funding_usd"), "funding_as_of": c.get("funding_as_of"),
                     "last_round_date": c.get("last_round_date"), "problems": p})
        issues += p
    n = len(cos)
    fresh = sum(1 for c in cos if (age_days(c.get("funding_as_of")) or 10**6) <= 90)
    score = {
        "n": n,
        "fresh_total_90d": round(fresh / n, 3),
        "dated_total": round(sum(1 for c in cos if c.get("funding_as_of")) / n, 3),
        "sourced_total": round(sum(1 for c in cos if c.get("funding_usd") is not None and c.get("funding_src")) / n, 3),
        "has_last_round": round(sum(1 for c in cos if c.get("last_round")) / n, 3),
        "has_valuation": round(sum(1 for c in cos if any(k.startswith("valuation") and c.get(k) for k in c)) / n, 3),
        "verified": round(sum(1 for c in cos if c.get("figures_verified")) / n, 3),
        "street_address": round(sum(1 for c in cos if c.get("precision") == "street") / n, 3),
        "total_older_than_last_round": sum(1 for r in rows if "total dated before the last round (out of date)" in r["problems"]),
    }
    # the fix order: biggest and most-cited first, then stalest
    rank = sorted(rows, key=lambda r: (-(r["funding_usd"] or 0) > -1e8, -len(r["problems"]), -(r["funding_usd"] or 0)))
    return score, rank


def provenance():
    meta = json.loads((DATA / "meta.json").read_text())
    fields = meta.get("fields", {})
    with_src = sum(1 for f in fields.values() if isinstance(f, dict) and f.get("src"))
    return {"fields": len(fields), "fields_with_source": with_src, "share": round(with_src / max(1, len(fields)), 3),
            "build_date": meta.get("build_date"), "build_age_days": age_days(meta.get("build_date"))}


def main():
    score, rank = companies()
    prov = provenance()
    out = {"as_of": str(TODAY), "ai_companies": score, "provenance": prov, "ai_company_fix_order": rank}
    (LAB / "results" / "data_quality.json").write_text(json.dumps(out, indent=1))
    L = [f"# Data quality (generated {TODAY})", "", "Deterministic checks over the published data: freshness, completeness, provenance, consistency. "
         "The gis-steward fixes records in the order below and re-scores.", "",
         "## AI companies", "", "| Measure | Value |", "|---|---|"]
    L += [f"| {k.replace('_', ' ')} | {v:.0%} |" if isinstance(v, float) else f"| {k.replace('_', ' ')} | {v} |" for k, v in score.items()]
    L += ["", "## Field provenance (meta.json)", "", f"{prov['fields_with_source']} of {prov['fields']} published fields name a source "
          f"({prov['share']:.0%}); data built {prov['build_date']} ({prov['build_age_days']} days ago).", "",
          "## Fix order (first 30)", "", "| Company | Stage | Total (USD) | Total as of | Problems |", "|---|---|---|---|---|"]
    for r in rank[:30]:
        L.append(f"| {r['name']} | {r['stage']} | {r['funding_usd'] or '—'} | {r['funding_as_of'] or '—'} | {'; '.join(r['problems'])} |")
    (LAB / "results" / "DATA_QUALITY.md").write_text("\n".join(L) + "\n")
    print(json.dumps(score), "| provenance", prov["share"])


if __name__ == "__main__":
    sys.exit(main())
