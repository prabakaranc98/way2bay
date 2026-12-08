"""Back-links on every document: one navigation line under the title, pointing to the project page and the Lab.

    .venv/bin/python lab/evals/nav.py      # idempotent; the report generators and `make` targets call it too

Covers the hand-written docs (root *.md, lab/*.md) and every generated report (lab/results/*.md, lab/data/*.md).
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MARK = "<!-- nav -->"


def line_for(p: Path) -> str:
    rel = lambda target: os.path.relpath(ROOT / target, p.parent).replace(os.sep, "/")  # noqa: E731
    return (f"[← way2bay]({rel('README.md')}) · [Lab]({rel('lab/README.md')}) · [All results]({rel('lab/RESULTS.md')}) · "
            f"[Discovery study]({rel('lab/DISCOVERY.md')}) {MARK}")


def stamp():
    files = [p for p in ROOT.glob("*.md") if p.name != "README.md"] + list((ROOT / "lab").glob("*.md")) + \
        list((ROOT / "lab" / "results").glob("*.md")) + list((ROOT / "lab" / "data").rglob("*.md"))
    n = 0
    for p in files:
        lines = p.read_text().split("\n")
        nav = line_for(p)
        lines = [l for l in lines if MARK not in l]
        i = next((k for k, l in enumerate(lines) if l.startswith("# ")), None)
        if i is None:
            while lines and not lines[0].strip():
                lines.pop(0)
            lines = [nav, ""] + lines
        else:
            rest = lines[i + 1:]
            while rest and not rest[0].strip():  # one blank line, the nav line, one blank line: idempotent
                rest.pop(0)
            lines = lines[: i + 1] + ["", nav, ""] + rest
        p.write_text("\n".join(lines))
        n += 1
    return n


if __name__ == "__main__":
    print(f"navigation line on {stamp()} documents")
