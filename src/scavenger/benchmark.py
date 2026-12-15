"""Score the 40 questions of ``tests/benchmark/questions.yaml`` against the catalog."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from scavenger.project import ROOT, read_yaml
from scavenger.query import Library


def _slug(object_id: str) -> str:
    return object_id.split(".")[2]


def run(library: Library, path: Path = ROOT / "tests/benchmark/questions.yaml") -> dict[str, Any]:
    questions = read_yaml(path)
    rows = []
    for q in questions["become"]:
        hits = [_slug(o["id"]) for o in library.search_objects(q["ask"], limit=3)["objects"]]
        record = library.get_object(q["object"])
        named = {c["role"] for c in record["roles"] if c["status"] != "fail"}
        lacking = sorted(set(q["roles"]) - named)
        ok = hits[:1] == [q["object"]] and not lacking
        note = (
            ""
            if ok
            else f"first answers {hits}" + (f"; roles not named {lacking}" if lacking else "")
        )
        rows.append({"half": "become", "ask": q["ask"], "ok": ok, "note": note})
    for q in questions["fill"]:
        answer = library.find_for_role(q["ask"], q.get("where"))
        passing = list(dict.fromkeys(_slug(r["id"]) for r in answer["results"]))[:3]
        pending = list(dict.fromkeys(_slug(r["id"]) for r in answer["not_evaluated"]))[:3]
        if q.get("none"):
            ok = not passing and "hint" in answer
        else:
            ok = bool(set(q["objects"]) & {*passing, *([] if passing else pending)})
        note = (
            ""
            if ok
            else f"roles {answer['interpretation']['roles']}, got {passing}, open {pending}"
        )
        rows.append({"half": "fill", "ask": q["ask"], "ok": ok, "note": note})
    score = {h: sum(r["ok"] for r in rows if r["half"] == h) for h in ("become", "fill")}
    return {"questions": len(rows), "right": sum(score.values()), "by_half": score, "rows": rows}
