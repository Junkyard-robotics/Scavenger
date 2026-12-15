"""Cross-checks of doc 04 section 4, with the constants of config/policy.yaml."""

from __future__ import annotations

from typing import Any

import numpy as np

from scavenger.archetypes import Geometry
from scavenger.models import ObjectRecord, Value
from scavenger.project import Policy, Vocab


def _share(tolerance: float) -> str:
    return f"±{tolerance * 100:g} % (provisional)"


def mass_check(
    record: ObjectRecord, geometry: Geometry | None, policy: Policy, vocab: Vocab
) -> dict[str, Any]:
    """Volume times density against the published mass."""
    out: dict[str, Any] = {
        "check": "mass",
        "tolerance": _share(policy.mass_tolerance),
        "published_g": record.mass_g.value,
        "computed_g": None,
    }

    def skip(why: str) -> dict[str, Any]:
        return {**out, "status": "not_evaluated", "why": why}

    if geometry is None:
        return skip("No geometry yet.")
    if geometry.illustrative:
        return skip(
            "Part of the shape is drawn, not sourced: " + ", ".join(geometry.illustrative) + "."
        )
    materials = {m.component: m.material for m in record.materials}
    part_of = {c.part or c.id: c.id for c in record.components}
    low = high = 0.0
    lacking = []
    for part, shape in geometry.solids.items():
        material = vocab.materials.get(materials.get(part_of.get(part, part)) or "", {})
        density = material.get("density_kg_m3")
        if density is None:
            lacking.append(part)
            continue
        low += shape.volume * density[0] / 1e6
        high += shape.volume * density[1] / 1e6
    if lacking:
        return skip(f"No material or density for: {', '.join(lacking)}.")
    out["computed_g"] = [round(low, 1), round(high, 1)]
    if record.mass_g.low is None:
        return skip("No published mass to compare with.")
    if record.kind == "class":
        return skip("A class has no single mass.")
    band = policy.mass_tolerance
    agrees = low <= record.mass_g.high * (1 + band) and high >= record.mass_g.low * (1 - band)
    return {**out, "status": "match" if agrees else "mismatch", "why": None}


def envelope_check(
    record: ObjectRecord, geometry: Geometry | None, policy: Policy
) -> dict[str, Any]:
    out: dict[str, Any] = {"check": "envelope", "tolerance": _share(policy.envelope_tolerance)}
    if geometry is None:
        return {**out, "status": "not_evaluated", "why": "No geometry yet."}
    published = {axis: v for axis, v in record.envelope_mm.items() if v.low is not None}
    if len(published) < 3:
        return {**out, "status": "not_evaluated", "why": "The overall size is not fully published."}
    boxes = [s.bounding_box() for n, s in geometry.solids.items() if n != "straps"]
    size = np.max([[b.max.X, b.max.Y, b.max.Z] for b in boxes], axis=0) - np.min(
        [[b.min.X, b.min.Y, b.min.Z] for b in boxes], axis=0
    )
    out["computed_mm"] = [round(float(s), 1) for s in size]
    band = policy.envelope_tolerance
    drawn = geometry.drawn_axes
    if drawn == "xyz":
        return {**out, "status": "not_evaluated", "why": "The overall shape is drawn, not sourced."}
    off = [
        axis
        for axis, s in zip("xyz", size, strict=True)
        if axis not in drawn
        and not published[axis].low * (1 - band) <= s <= published[axis].high * (1 + band)
    ]
    if off:
        return {**out, "status": "mismatch", "why": f"Differs along {', '.join(off)}."}
    why = f"Not compared along {', '.join(drawn)}: only drawn there." if drawn else None
    return {**out, "status": "match", "why": why}


def walk_values(record: ObjectRecord) -> list[tuple[str, Value]]:
    """Every value of a record with its path."""
    out = [("price", record.price), ("mass_g", record.mass_g)]
    for name in ("archetype_params", "envelope_mm", "ratings", "properties"):
        out += [(f"{name}.{k}", v) for k, v in getattr(record, name).items()]
    out += [(f"components.{c.id}.mass_g", c.mass_g) for c in record.components]
    out += [(f"ports.{p.name}.{k}", v) for p in record.ports for k, v in p.params.items()]
    return out


def conflicts(record: ObjectRecord) -> list[dict[str, Any]]:
    return [
        {"value": path, "used": v.value, "others": [c.value for c in v.conflicts]}
        for path, v in walk_values(record)
        if v.conflicts
    ]


def confidence(record: ObjectRecord) -> dict[str, int]:
    """Count of values per basis. Materials count as values; unknown ones too."""
    counts = dict.fromkeys(
        ("manufacturer", "standard", "precedent", "computed", "inferred", "unknown"), 0
    )
    for path, v in walk_values(record):
        if path.startswith("components.") and v.value is None:
            continue  # component masses are optional detail
        counts[v.basis or "unknown"] += 1
    for m in record.materials:
        counts[m.basis or "unknown"] += 1
    return counts
