"""Writes what the person who reviews the library needs (PRD 12.2):
SEED_REPORT.md, docs/REVIEW_PACK.md, the contact sheets and docs/review/human.csv.

Run after `scavenger build`: uv run --with pillow python scripts/review_pack.py
Marks already in human.csv are kept.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import yaml
from PIL import Image, ImageDraw

from scavenger.benchmark import run as run_benchmark
from scavenger.build.crosscheck import walk_values
from scavenger.project import ROOT, load_object, object_files
from scavenger.query import Library

DIST = ROOT / "dist"
REVIEW = ROOT / "docs/review"
BASES = ("manufacturer", "standard", "precedent", "computed", "inferred", "unknown")
QUESTIONS = (
    ("identity_right", "Identity right: name, brand and number are this product"),
    ("values_match_sources", "Values match their sources"),
    ("ports_right", "Ports right: place, type and direction"),
    ("roles_sensible", "Roles sensible, with the right allowed use"),
    ("hazards_complete", "Hazards complete"),
    ("text_accurate", "Text accurate"),
)


def sheet(target: Path, cells: list[tuple[Path, str]], columns: int) -> None:
    rows = -(-len(cells) // columns)
    image = Image.new("RGB", (columns * 300, rows * 320), "white")
    draw = ImageDraw.Draw(image)
    for i, (path, label) in enumerate(cells):
        x, y = (i % columns) * 300, (i // columns) * 320
        if path.is_file():
            thumb = Image.open(path).convert("RGBA").resize((290, 290))
            image.paste(thumb, (x, y), thumb)
        else:
            draw.text((x + 90, y + 140), "geometry pending", fill="black")
        draw.text((x + 5, y + 298), label, fill="black")
    target.parent.mkdir(parents=True, exist_ok=True)
    image.quantize(64).save(target, optimize=True)


def sources(node) -> list[dict]:
    """Every source block in a raw record."""
    if isinstance(node, list):
        return [s for n in node for s in sources(n)]
    if not isinstance(node, dict):
        return []
    here = [node] if "url" in node and "kind" in node and "retrieved" in node else []
    return here + [s for n in node.values() for s in sources(n)]


def link(object_id: str) -> str:
    family, slug = object_id.split(".")[1:]
    return f"[`{object_id}`](../objects/{family}/{slug}/object.yaml)"


def main() -> None:
    records = {r.id: r for r in map(load_object, object_files())}
    report = json.loads((DIST / "build-report.json").read_text())
    built = {o["id"]: o for o in report["objects"]}
    full = {i: json.loads((DIST / f"api/v1/objects/{i}.json").read_text()) for i in sorted(built)}
    auto = {p.stem: json.loads(p.read_text()) for p in sorted((REVIEW / "auto").glob("*.json"))}

    # Contact sheets
    families: dict[str, list[str]] = {}
    for i in full:
        families.setdefault(i.split(".")[1], []).append(i)
    for family, ids in families.items():
        cells = [(DIST / f"thumbs/{i}.png", i) for i in ids]
        sheet(REVIEW / f"sheets/{family}.png", cells, min(4, len(cells)))

    # SEED_REPORT.md
    totals = Counter()
    seed = [
        "# Seed report",
        "",
        "Written by `scripts/review_pack.py`. Counts are per object, read from the build.",
        "",
        "## Values by basis",
        "",
        "| Object | " + " | ".join(BASES) + " |",
        "|---|" + "---:|" * len(BASES),
    ]
    for i, o in full.items():
        totals.update(o["confidence_summary"])
        seed.append(
            f"| `{i}` | " + " | ".join(str(o["confidence_summary"][b]) for b in BASES) + " |"
        )
    seed.append("| **Total** | " + " | ".join(f"**{totals[b]}**" for b in BASES) + " |")
    seed += [
        "",
        "## Role claims",
        "",
        "Passing claims are split by allowed use. A failed claim means a required check said no.",
        "",
        "| Object | structural | light structural | envelope | not allowed | not evaluated | failed |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for i, o in full.items():
        levels = Counter(c["allowed_use"] for c in o["roles"] if c["status"] == "pass")
        status = Counter(c["status"] for c in o["roles"])
        row = [levels[k] for k in ("structural", "light_structural", "envelope", "not_allowed")]
        row += [status["not_evaluated"], status["fail"]]
        seed.append(f"| `{i}` | " + " | ".join(map(str, row)) + " |")
    seed += ["", "## Unknowns, conflicts and blockers", ""]
    for i, o in full.items():
        missing = [
            p
            for p, v in walk_values(records[i])
            if v.value is None and not p.startswith("components.")
        ]
        missing += [f"materials.{m.component}" for m in records[i].materials if m.material is None]
        seed += [f"### `{i}`", ""]
        seed.append(f"- Unknown: {', '.join(missing) if missing else 'none'}.")
        for c in o["conflicts"]:
            seed.append(
                f"- Conflict: {c['value']} uses {c['used']}, another source says {c['others']}."
            )
        if built[i]["geometry"] != "built":
            seed.append(f"- Blocker: geometry {built[i]['geometry']}.")
        for name in ("mass", "envelope"):
            if built[i][name] not in ("match", "not_evaluated"):
                seed.append(f"- Cross-check of {name}: {built[i][name]}.")
        seed.append("")
    (ROOT / "SEED_REPORT.md").write_text("\n".join(seed).rstrip() + "\n")

    # human.csv keeps marks already made
    table = REVIEW / "human.csv"
    old = {r["id"]: r for r in csv.DictReader(table.open())} if table.is_file() else {}
    fields = ["id", *(k for k, _ in QUESTIONS), "mark", "comment"]
    with table.open("w", newline="") as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        for i in full:
            writer.writerow({k: old.get(i, {}).get(k, "") for k in fields} | {"id": i})

    # REVIEW_PACK.md
    marks = run_benchmark(Library(DIST))["rows"]
    right = sum(m["ok"] for m in marks)
    raw = [yaml.safe_load(p.read_text()) for p in sorted((ROOT / "objects").rglob("object.yaml"))]
    used = {(s["url"], s["kind"]) for r in raw for s in sources(r)}
    kinds = Counter(kind for _, kind in used)
    hosts = Counter((urlparse(url).hostname or "").removeprefix("www.") for url, _ in used)
    wanted = json.loads((DIST / "wanted.json").read_text())["wanted"]
    look = []
    for i, o in full.items():
        why = []
        if built[i]["geometry"] != "built":
            why.append("no geometry yet")
        if o["conflicts"]:
            why.append("sources disagree on " + ", ".join(c["value"] for c in o["conflicts"]))
        known = sum(o["confidence_summary"][b] for b in BASES[:-1])
        if o["confidence_summary"]["unknown"] >= known:
            why.append("at least as many unknown values as known ones")
        if o["confidence_summary"]["inferred"] * 2 > known:
            why.append("most values are inferred")
        if any(c["allowed_use"] == "structural" for c in o["roles"] if c["status"] == "pass"):
            why.append("has a claim with allowed use structural")
        if auto.get(i, {}).get("verdict") != "pass":
            why.append("independent check did not pass")
        if why:
            look.append(f"- {link(i)}: {'; '.join(why)}.")
    misses = [f"- {m['ask']}: {m['note']}" for m in marks if not m["ok"]]
    pack = [
        "# Review pack",
        "",
        f"> {report['disclaimer']}",
        "",
        f"{len(full)} objects, catalog `{report['catalog_hash'][:19]}`. Every record is a draft until you mark it.",
        "",
        "## How to review",
        "",
        "1. Run `uv run scavenger build && cd web && pnpm install && pnpm dev` and open the site, or read the records linked below.",
        "2. In [`docs/review/human.csv`](review/human.csv) answer `yes` or `no` per question and write `reviewed` or `rejected` under `mark`.",
        "3. Run `uv run python scripts/apply_review.py`. It writes the marks into the records and rebuilds `dist/` without rejected objects. When no draft is left, the site drops its preview line.",
        "",
        "## Contact sheets",
        "",
        "Green pieces fill at least one robot role. Grey pieces do not yet.",
        "",
        *[f"### {f.capitalize()}\n\n![{f} objects](review/sheets/{f}.png)\n" for f in families],
        "## Transplants",
        "",
        "Green is the reused object, amber the printed adapter, light grey the robot side as a schematic.",
        "",
        *[f"![{t}](review/sheets/transplant_{t}.png)\n" for t in ("wheel", "cart", "helmet")],
        "## Needs a human look",
        "",
        *(look or ["Nothing."]),
        "",
        "No mass could be compared with its geometry: each object lacks a published density, a published mass or a sourced wall. That check is `not_evaluated` everywhere.",
        "",
        "## One question for you",
        "",
        "The IKEA facts were read once per page although IKEA's terms do not allow automated access (A17). Decide whether to keep those values, or read the pages yourself and confirm them.",
        "",
        "## Numbers per object",
        "",
        f"[`SEED_REPORT.md`](../SEED_REPORT.md): {sum(totals[b] for b in BASES[:-2])} sourced values, {totals['inferred']} inferred, {totals['unknown']} unknown.",
        "",
        "## Independent check",
        "",
        f"A second agent compared each record with its sources: {sum(a['verdict'] == 'pass' for a in auto.values())} of {len(auto)} pass. Eleven failed at first, were corrected and were checked again. Results are in [`docs/review/auto/`](review/auto). An agent's check does not replace yours.",
        "",
        "## Choices made without you",
        "",
        "[`docs/decisions/auto.md`](decisions/auto.md), with how to undo each. Open blockers: [`docs/BLOCKED.md`](BLOCKED.md).",
        "",
        "## Wanted",
        "",
        *[f"- **{w['subject']}.** {w['why']}" for w in wanted],
        "",
        "## Agent benchmark",
        "",
        f"{right} of {len(marks)} questions right. Misses:",
        "",
        *(misses or ["None."]),
        "",
        "## Sources",
        "",
        f"{len(used)} distinct pages or documents: "
        + ", ".join(f"{n} {k.replace('_', ' ')}" for k, n in kinds.most_common())
        + ".",
        "",
        "Hosts used most: " + ", ".join(f"{h} ({n})" for h, n in hosts.most_common(12)) + ".",
        "",
        "## Checklist",
        "",
        *[f"- **{k}**: {q}" for k, q in QUESTIONS],
        "",
    ]
    for i in full:
        pack.append(f"- [ ] {link(i)} · [independent check](review/auto/{i}.json)")
    (ROOT / "docs/REVIEW_PACK.md").write_text("\n".join(pack).rstrip() + "\n")
    print(f"{len(full)} objects, {len(look)} need a look, benchmark {right}/{len(marks)}")


if __name__ == "__main__":
    main()
