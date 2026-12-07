"""Refresh the funding and valuation fields of site/data/ai_companies.json from data/curated/ai_companies.csv.

    .venv/bin/python pipeline/refresh_ai_companies.py && .venv/bin/python pipeline/build_parquet.py

Uses the pipeline's own field mapping (build_site_data.funding), so the result equals a full rebuild for these fields,
without re-running the whole pipeline. Other fields (segment, map placement, office) are kept as built.
"""
from __future__ import annotations

import csv
import datetime as dt
import json

import pandas as pd

from build_site_data import CURATED, SITE_DATA, funding

KEYS = ("funding_usd", "funding_as_of", "funding_src", "funding_undated", "last_round", "last_round_usd", "last_round_date", "last_round_src",
        "investors", "valuation_usd", "valuation_date", "valuation_src", "valuation_basis")


def main():
    doc = json.loads((SITE_DATA / "ai_companies.json").read_text())
    rows = {r.id: r for r in pd.DataFrame(list(csv.DictReader(open(CURATED / "ai_companies.csv")))).itertuples()}
    changed = 0
    for c in doc["companies"]:
        r = rows.get(c["id"])
        if r is None:
            continue
        before = {k: c.get(k) for k in KEYS}
        for k in KEYS:
            c.pop(k, None)
        c.update({k: v for k, v in funding(r).items() if k in KEYS})
        changed += before != {k: c.get(k) for k in KEYS}
    doc["as_of"] = str(dt.date.today())
    doc["companies"].sort(key=lambda c: (-(c.get("funding_usd") or 0), c["name"].lower()))
    (SITE_DATA / "ai_companies.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"ai_companies.json: {changed} companies changed; {sum(1 for c in doc['companies'] if c.get('valuation_usd'))} with a valuation")


if __name__ == "__main__":
    main()
