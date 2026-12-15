"""The /find page and the library give the same answer in the same order."""

import json
import shutil
import subprocess

import pytest

from scavenger.project import ROOT
from scavenger.query import Library

SCRIPT = """
import { readFileSync } from "node:fs";
import { find } from "%s";
const { rows, cases, derating } = JSON.parse(readFileSync(0, "utf8"));
const ids = (list) => list.map((r) => [r.id, r.component]);
console.log(JSON.stringify(cases.map(([role, want, cheap]) => {
  const { passing, pending } = find(rows, role, want, derating, cheap);
  return [ids(passing), ids(pending)];
})));
"""


def row(full, claim):
    load = (full["ratings"].get("load_total_kg") or {}).get("value")
    numbers = full["features"][claim["component"]]["numbers"]
    return {
        "id": full["id"],
        "component": claim["component"],
        "role": claim["role"],
        "status": claim["status"],
        "level": claim["allowed_use"],
        "band": full["price_band"],
        "load": load[0] if isinstance(load, list) else load,
        "numbers": {k: [v["low"], v["high"]] for k, v in numbers.items()},
        "unknowns": len(claim["unknowns"]),
        "missing": sorted({m for c in claim["checks"] if c["required"] for m in c["missing"]}),
    }


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_same_answers(dist):
    lib = Library(dist)
    wants = [
        {},
        {"payload_kg_min": 5},
        {"footprint_min_mm": [300, 400]},
        {"diameter_max_mm": 100},
        {"price_band_max": "under_10"},
        {"level_min": "light_structural"},
    ]
    roles = [r["id"] for r in lib.vocabulary["roles"]]
    cases = [[r, w, cheap] for r in roles for w in wants for cheap in (False, True)]
    rows = [row(o, c) for o in lib.objects.values() for c in o["roles"]]
    given = {
        "rows": rows,
        "cases": cases,
        "derating": lib.vocabulary["policy"]["dynamic_derating_factor"],
    }
    module = (ROOT / "web/src/scripts/find.js").as_uri()
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT % module],
        input=json.dumps(given),
        capture_output=True,
        text=True,
        check=True,
    )
    for (role, want, cheap), (passing, pending) in zip(cases, json.loads(done.stdout), strict=True):
        answer = lib.find_for_role(role, want, ["lowest_cost"] if cheap else [], 50)
        assert passing == [[r["id"], r["component"]] for r in answer["results"]], (role, want)
        assert pending[:20] == [[r["id"], r["component"]] for r in answer["not_evaluated"]]
