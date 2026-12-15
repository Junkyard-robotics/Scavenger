"""Writes the marks of docs/review/human.csv into the records, then rebuilds dist/.

`reviewed` and `rejected` are the only marks. An empty mark leaves the record a draft.
A rejected object stays in the repository and leaves dist/. The site drops its preview
line once no draft is left.

Usage: uv run python scripts/apply_review.py [--no-build]
"""

from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

from scavenger.build.pipeline import build
from scavenger.project import ROOT

MARKS = {"": "draft", "reviewed": "reviewed", "rejected": "rejected"}


def apply(root: Path) -> Counter:
    rows = list(csv.DictReader((root / "docs/review/human.csv").open()))
    bad = [r["id"] for r in rows if r["mark"].strip() not in MARKS]
    if bad:
        raise SystemExit(f"mark must be reviewed, rejected or empty: {', '.join(bad)}")
    done = Counter()
    for row in rows:
        family, slug = row["id"].split(".")[1:]
        path = root / "objects" / family / slug / "object.yaml"
        status = MARKS[row["mark"].strip()]
        # A record without the line is a draft.
        text = re.sub(r"(?m)^review_status: .*\n", "", path.read_text()).rstrip("\n") + "\n"
        if status != "draft":
            text += f"review_status: {status}\n"
        path.write_text(text)
        done[status] += 1
    return done


if __name__ == "__main__":
    print(dict(apply(ROOT)))
    if "--no-build" not in sys.argv:
        build(ROOT, ROOT / "dist")
