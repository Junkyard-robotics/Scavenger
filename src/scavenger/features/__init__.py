"""Features of a component, computed from its record (doc 02 section 3).

Every feature keeps the path of the values it came from and the weakest basis
among them, so the gating policy can judge the evidence behind a claim.
Imports nothing from ``ingest``, ``build``, the site or the MCP server (S16).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from scavenger.models import ObjectRecord, Port, Value
from scavenger.project import Vocab

#: Strongest first. ``computed`` never appears: a computed value takes the basis of its inputs.
RANK = ("manufacturer", "standard", "precedent", "inferred")


def weakest(bases: list[str]) -> str | None:
    known = [b for b in bases if b in RANK]
    return max(known, key=RANK.index) if known else None


@dataclass(frozen=True)
class Feature:
    """``low``/``high`` are equal for a single number. ``basis`` is the weakest input basis."""

    low: float | None
    high: float | None
    basis: str | None
    inputs: tuple[str, ...]
    missing: tuple[str, ...] = ()
    text: str | None = None

    @property
    def known(self) -> bool:
        return self.low is not None or self.text is not None


@dataclass
class ComponentFeatures:
    object_id: str
    component: str
    kind: str
    traits: frozenset[str]
    numbers: dict[str, Feature]
    ports: list[Port]
    ports_by_part: dict[str, list[Port]]
    part_traits: dict[str, frozenset[str]]
    materials: dict[str, tuple[str | None, str | None]]  # component -> (material id, basis)
    material_class: dict[str, dict]
    ratings: dict[str, Value]
    properties: dict[str, Value]
    hazards: list[str]
    shape_known: bool = True  # False while no archetype is assigned
    zones: set[tuple[str, str]] = field(default_factory=set)  # (component, operation) allowed

    def number(self, name: str) -> Feature:
        return self.numbers.get(name) or Feature(None, None, None, (), (name,))


def _from_value(value: Value | None, path: str) -> Feature:
    if value is None or value.low is None:
        return Feature(None, None, None, (), (path,))
    return Feature(value.low, value.high, value.basis, (path,))


def combine(name_fn, *parts: Feature) -> Feature:
    """Apply a formula that grows with each input to the low and high ends."""
    missing = tuple(m for p in parts for m in p.missing)
    if any(p.low is None for p in parts):
        return Feature(None, None, None, (), missing)
    return Feature(
        name_fn(*(p.low for p in parts)),
        name_fn(*(p.high for p in parts)),
        weakest([p.basis for p in parts if p.basis]),
        tuple(i for p in parts for i in p.inputs),
    )


def _derived(numbers: dict[str, Feature], traits: frozenset[str]) -> dict[str, Feature]:
    """Features that are formulas of the dimensions."""
    out: dict[str, Feature] = {}

    def has(*names: str) -> bool:
        return all(n in numbers for n in names)

    if has("interior_l", "interior_w", "interior_h"):
        out["interior_volume_l"] = combine(
            lambda a, b, c: a * b * c / 1e6,
            *(numbers[n] for n in ("interior_l", "interior_w", "interior_h")),
        )
    elif "curved_shell" in traits and has("length", "width", "depth", "thickness"):
        # Half ellipsoid inside the shell. Thickness counts against the volume,
        # so the low end uses the thickest wall and the high end the thinnest.
        length, width, depth, wall = (numbers[n] for n in ("length", "width", "depth", "thickness"))
        parts = (length, width, depth, wall)
        missing = tuple(m for p in parts for m in p.missing)
        if any(p.low is None for p in parts):
            out["interior_volume_l"] = Feature(None, None, None, (), missing)
        else:

            def volume(a: float, b: float, c: float, t: float) -> float:
                inner = (a / 2 - t, b / 2 - t, c - t)
                return 2 / 3 * math.pi * math.prod(max(0.0, i) for i in inner) / 1e6

            out["interior_volume_l"] = Feature(
                volume(length.low, width.low, depth.low, wall.high),
                volume(length.high, width.high, depth.high, wall.low),
                weakest([p.basis for p in parts if p.basis]),
                tuple(i for p in parts for i in p.inputs),
            )
    if has("face_l", "face_w"):
        out["face_area_cm2"] = combine(
            lambda a, b: a * b / 100, numbers["face_l"], numbers["face_w"]
        )
    return out


def compute_features(record: ObjectRecord, vocab: Vocab) -> dict[str, ComponentFeatures]:
    """Features per component id. A component the archetype does not know has no traits."""
    archetype = vocab.archetypes.get(record.archetype or "", {"components": {}})
    parts = archetype["components"]
    part_of = {c.id: c.part or c.id for c in record.components}
    by_part = {part: cid for cid, part in part_of.items()}
    out: dict[str, ComponentFeatures] = {}
    for component in record.components:
        part = parts.get(part_of[component.id], {})
        included = [by_part[p] for p in part.get("includes", []) if p in by_part]
        family = [component.id, *included]
        traits = frozenset(part.get("traits", []))
        numbers = {
            name: _from_value(record.archetype_params.get(param), f"archetype_params.{param}")
            for name, param in part.get("dims", {}).items()
        }
        numbers |= _derived(numbers, traits)
        materials = {
            m.component: (m.material, m.basis) for m in record.materials if m.component in family
        }
        ports_by_part = {cid: [p for p in record.ports if p.component == cid] for cid in family}
        out[component.id] = ComponentFeatures(
            object_id=record.id,
            component=component.id,
            kind=record.kind,
            traits=traits,
            numbers=numbers,
            ports=[p for cid in family for p in ports_by_part[cid]],
            ports_by_part=ports_by_part,
            part_traits={
                cid: frozenset(parts.get(part_of[cid], {}).get("traits", [])) for cid in family
            },
            materials={cid: materials.get(cid, (None, None)) for cid in family},
            material_class=vocab.materials,
            ratings=record.ratings,
            properties=record.properties,
            shape_known=record.archetype in vocab.archetypes,
            hazards=[h.id for h in record.hazards if h.component in family],
            zones={
                (z.component, z.operation)
                for z in record.modifiable_zones
                if z.component in family and z.allowed == "yes"
            },
        )
    return out
