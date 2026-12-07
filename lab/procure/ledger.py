"""Firecrawl ledger: every Firecrawl call of every data run, with its credits, against a cap stated up front.

    python3 lab/procure/ledger.py add --tool alexandria_library_read --what "fireround rounds/search p1" --credits 5
    python3 lab/procure/ledger.py check --cap-credits 20      # exit 1 once the cap is reached
    python3 lab/procure/ledger.py total

Owner's rule (memory: firecrawl-budget): a hard cap before the first call, no parallel workers, free sources first,
no searches naming one company (they can attach a billed provider record), and the count reported at the end.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

LEDGER = Path(__file__).resolve().parents[2] / "lab" / "results" / "firecrawl_ledger.jsonl"


def rows():
    return [json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()] if LEDGER.exists() else []


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("--tool", required=True); a.add_argument("--what", required=True)
    a.add_argument("--credits", type=float, required=True); a.add_argument("--run", default=time.strftime("%Y-%m-%d"))
    c = sub.add_parser("check"); c.add_argument("--cap-credits", type=float, required=True); c.add_argument("--run", default=time.strftime("%Y-%m-%d"))
    sub.add_parser("total")
    x = ap.parse_args()
    if x.cmd == "add":
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with LEDGER.open("a") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "run": x.run, "tool": x.tool, "what": x.what, "credits": x.credits}) + "\n")
    run = [r for r in rows() if r.get("run") == getattr(x, "run", None)] if x.cmd != "total" else rows()
    spent = sum(r["credits"] for r in run)
    print(json.dumps({"calls": len(run), "credits": spent}))
    if x.cmd == "check" and spent >= x.cap_credits:
        sys.exit(1)


if __name__ == "__main__":
    main()
