"""Printed parts with two ports (doc 03 section 5).

The evidence rule (doc 04 section 4): a dimension read off the object is used
only when a standard fixes it, when two independent sources agree, or when the
caller measured it. Otherwise the answer is ``needs_measurement`` with the list.
Where the object's size is unknown but a screw can take it up, the part is
adjustable and states its range instead.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from build123d import Box, Cylinder, Pos, Rot

from scavenger.adapters.fit import _param
from scavenger.archetypes.base import Placed
from scavenger.archetypes.shapes import BOTTOM, round_vertical_edges
from scavenger.project import Vocab, read_yaml

#: Clearances and wall sizes of the printed parts: design choices, stated in every record.
CHOICES = {
    "press_clearance_mm": 0.1,
    "slide_clearance_mm": 0.25,
    "wall_mm": 5.0,
    "plate_mm": 6.0,
    "m3_clearance_mm": 3.4,
    "m4_clearance_mm": 4.5,
    "m5_clearance_mm": 5.5,
}
HINTS = [
    "Print hints, not a strength statement:",
    "PETG or a similar tough plastic",
    "4 or more walls",
]


class NeedsMeasurement(ValueError):
    def __init__(self, names: list[str]):
        super().__init__(", ".join(names))
        self.names = names


@dataclass
class Adapter:
    """``solids`` by part name; ``ports`` are named a (object side) and b (robot side)."""

    solids: dict[str, Any]
    ports: dict[str, Placed]
    types: dict[str, dict]
    hardware: list[str]
    notes: list[str]
    second: str | None = None  # the part that mounts on a matching port on the other side
    chosen: dict[str, float] = field(default_factory=dict)
    used: dict[str, dict] = field(default_factory=dict)


class Side:
    """Reads the parameters of a port and keeps the evidence of each one used."""

    def __init__(self, port: dict, measured: dict[str, float], trusted: bool = False):
        self.port, self.measured, self.trusted = port, measured, trusted
        self.used: dict[str, dict] = {}

    def need(self, *names: str) -> list[float]:
        lacking, out = [], []
        for name in names:
            if name in self.measured:
                size = float(self.measured[name])
                if not (math.isfinite(size) and size > 0):
                    raise ValueError(f"{name} must be a positive number")
                out.append(size)
                self.used[name] = {"value": size, "basis": "measured by the caller"}
                continue
            value = _param(self.port, name)
            strong = value.basis == "standard" or (
                value.basis == "manufacturer" and value.second_source is not None
            )
            if value.low is None or not (strong or self.trusted):
                lacking.append(name)
                continue
            out.append(value.high)
            self.used[name] = {"value": value.value, "basis": value.basis}
        if lacking:
            raise NeedsMeasurement(lacking)
        return out


def robot_side(vocab: Vocab, name: str) -> dict:
    """A robot-side port from vocab/robot_side.yaml as a port dictionary."""
    items = {r["id"]: r for r in read_yaml(vocab.root / "vocab" / "robot_side.yaml")["robot_side"]}
    item = items[name]
    chosen = {k: {"value": v, "basis": "computed"} for k, v in item.get("chosen", {}).items()}
    return {
        "name": item["id"],
        "type": item["type"],
        "gender": item["gender"],
        "params": {**item.get("sourced", {}), **chosen},
    }


def _bolt_plate(b: Side, thickness: float):
    """Plate in the xy plane with its hole pattern; the port faces +z."""
    pitch_x, pitch_y = b.need("pitch_x_mm", "pitch_y_mm")
    size = (pitch_x + 16, pitch_y + 16)
    plate = round_vertical_edges(Box(*size, thickness, align=BOTTOM), 6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            at = Pos(sx * pitch_x / 2, sy * pitch_y / 2, 0)
            plate -= at * Cylinder(CHOICES["m4_clearance_mm"] / 2, 4 * thickness)
    return plate, size


def seat_to_d_shaft(a: Side, b: Side, offset: float) -> Adapter:
    """Two flanged plugs clamped through the wheel by screws; the long one grips the shaft."""
    seat_d, seat_depth = a.need("od_mm", "width_mm")
    shaft_d, flat, shaft_l = b.need("diameter_mm", "flat_depth_mm", "length_mm")
    press, slide = CHOICES["press_clearance_mm"], CHOICES["slide_clearance_mm"]
    screw = CHOICES["m3_clearance_mm"]
    circle = shaft_d / 2 + 1.6 + screw / 2
    if 2 * (circle + screw / 2) + 2 > seat_d:
        raise ValueError("the shaft is too large for a hub in this bearing seat")
    flange_d, flange_t = seat_d + 12, CHOICES["plate_mm"]
    plug = Cylinder(seat_d / 2 - press, seat_depth - 0.2, align=BOTTOM)
    # z = 0 is the outer face of the seat; the plug reaches into the wheel towards -z.
    base = Pos(0, 0, -(seat_depth - 0.2)) * plug + Cylinder(flange_d / 2, flange_t, align=BOTTOM)
    for i in range(3):
        angle = math.radians(60 + 120 * i)
        at = Pos(circle * math.cos(angle), circle * math.sin(angle), 0)
        base -= at * Cylinder(screw / 2, 10 * flange_d)
    neck_l = max(offset, shaft_l - 2)
    neck_d = shaft_d + 2 * CHOICES["wall_mm"] + 4
    bore = Cylinder(shaft_d / 2 + slide / 2, 10 * flange_d)
    cut = shaft_d / 2 - flat + slide / 2
    bore -= Pos(cut + shaft_d, 0, 0) * Box(2 * shaft_d, 4 * shaft_d, 20 * flange_d)
    neck = Cylinder(neck_d / 2, neck_l, align=BOTTOM)
    for i in range(3):  # room for the screw heads beside the neck
        angle = math.radians(60 + 120 * i)
        at = Pos(circle * math.cos(angle), circle * math.sin(angle), flange_t)
        neck -= at * Cylinder(3.2, neck_l, align=BOTTOM)
    hub = (base + neck) - bore
    grub = Pos(0, 0, flange_t + 0.6 * (neck_l - flange_t)) * Rot(0, 90, 0)
    hub -= grub * Cylinder(1.25, neck_d, align=BOTTOM)
    return Adapter(
        solids={"hub": hub, "retainer": base},
        ports={
            "a": Placed((0, 0, 0), (0, 0, -1), (1, 0, 0)),
            "b": Placed((0, 0, neck_l), (0, 0, 1), (1, 0, 0)),
        },
        types={
            "a": {"type": "bearing_seat", "gender": "male"},
            "b": {"type": "shaft_d", "gender": "female"},
        },
        hardware=["3 M3 screws through the wheel, with nuts", "1 M3 grub screw on the shaft flat"],
        notes=[
            f"Needs an open bore of {2 * circle + screw:.1f} mm through the core for the screws: check the wheel.",
            "The retainer is the same plug without a neck, for the seat on the other side.",
            "Take the bearings out: the plugs sit where they were.",
        ],
        second="retainer",
        chosen={"neck_length_mm": neck_l, "screw_circle_mm": 2 * circle},
    )


def lip_to_bolts(a: Side, b: Side, offset: float) -> Adapter:
    """Adjustable C-jaw over a rim with a bolt plate on top. Needs no size from the object."""
    jaw_open, jaw_depth, wall = 12.0, 22.0, 2 * CHOICES["wall_mm"]
    plate_t = CHOICES["plate_mm"]
    plate, (size_x, size_y) = _bolt_plate(b, plate_t)
    rise = max(offset, 10.0)
    # Port a: the rim edge enters from below, its top at the roof of the slot (z = 0).
    outer_y = jaw_open + 2 * wall
    jaw = Pos(0, 0, -jaw_depth) * Box(size_x, outer_y, jaw_depth + rise, align=BOTTOM)
    jaw -= Pos(0, 0, -2 * jaw_depth) * Box(2 * size_x, jaw_open, 2 * jaw_depth, align=BOTTOM)
    for sx in (-1, 1):
        at = Pos(sx * size_x / 4, 0, -0.55 * jaw_depth) * Rot(90, 0, 0)
        jaw -= at * Cylinder(CHOICES["m5_clearance_mm"] / 2, outer_y, align=BOTTOM)
        pocket = Box(8.3, 4.4, 20, align=BOTTOM)
        jaw -= Pos(sx * size_x / 4, -(jaw_open / 2 + 0.5 * wall), -0.55 * jaw_depth - 4.15) * pocket
    for sx in (-1, 1):
        for sy in (-1, 1):
            at = Pos(sx * (size_x - 16) / 2, sy * (size_y - 16) / 2, rise - 12)
            jaw -= at * Box(9, 9, 12, align=BOTTOM)
    body = jaw + Pos(0, 0, rise) * plate
    return Adapter(
        solids={"jaw": body},
        ports={
            "a": Placed((0, 0, 0), (0, 0, -1), (1, 0, 0)),
            "b": Placed((0, 0, rise + plate_t), (0, 0, 1), (1, 0, 0)),
        },
        types={
            "a": {"type": "edge_clamp", "gender": "neutral", "thickness_range_mm": [0.5, 10.0]},
            "b": {"type": "bolt_pattern", "gender": "female"},
        },
        hardware=[
            "2 M5 screws with nuts to close the jaw",
            "a steel or rubber pad under the screw tips",
        ],
        notes=[
            "Takes any rim up to 10 mm thick, so it uses no rim size from the record.",
            "Check that the rim is straight over the jaw length and clear for 22 mm below its edge.",
        ],
        chosen={"jaw_opening_mm": jaw_open, "jaw_depth_mm": jaw_depth, "rise_mm": rise},
    )


def tube_to_bolts(a: Side, b: Side, offset: float) -> Adapter:
    """Two halves around a tube, one carrying the bolt plate."""
    (od,) = a.need("od_mm")
    wall, plate_t = CHOICES["wall_mm"], CHOICES["plate_mm"]
    plate, (size_x, _) = _bolt_plate(b, plate_t)
    ear = 9.0
    width = od + 2 * wall + 4 * ear
    depth = od / 2 + wall
    reach = max(offset, depth)
    length = size_x
    # Tube along x; z = 0 on its axis; the plate faces +z.
    block = Box(length, width, reach, align=BOTTOM)
    cap = Pos(0, 0, -depth) * Box(length, width, depth, align=BOTTOM)
    slot = Rot(0, 90, 0) * Cylinder(od / 2 + CHOICES["slide_clearance_mm"] / 2, 2 * length)
    gap = Box(2 * length, 2 * width, 1.0)
    bolts = [
        Pos(sx * 0.3 * length, sy * (od / 2 + wall + ear), 0)
        * Cylinder(CHOICES["m4_clearance_mm"] / 2, 8 * depth)
        for sx in (-1, 1)
        for sy in (-1, 1)
    ]
    upper, lower = block - slot - gap, cap - slot - gap
    for bolt in bolts:
        upper -= bolt
        lower -= bolt
    upper += Pos(0, 0, reach) * plate
    return Adapter(
        solids={"upper_half": upper, "lower_half": lower},
        ports={
            "a": Placed((0, 0, 0), (0, 0, -1), (1, 0, 0)),
            "b": Placed((0, 0, reach + plate_t), (0, 0, 1), (1, 0, 0)),
        },
        types={
            "a": {"type": "tube_clamp", "gender": "neutral", "od_range_mm": [od - 0.5, od + 0.2]},
            "b": {"type": "bolt_pattern", "gender": "female"},
        },
        hardware=["4 M4 screws with nuts to close the clamp"],
        notes=["A strip of thin rubber stops the clamp from sliding on paint."],
        chosen={"reach_mm": reach},
    )


def strap_to_bolts(a: Side, b: Side, offset: float) -> Adapter:
    """Tab with two slots that a strap threads through, like a slide buckle."""
    (strap_w,) = a.need("width_mm")
    plate_t = CHOICES["plate_mm"]
    plate, (_, size_y) = _bolt_plate(b, plate_t)
    slot_w, slot_t, bar = strap_w + 1.5, 3.0, 6.0
    tab_w = slot_w + 2 * 6.0
    tab_l = max(offset, 2 * slot_t + 3 * bar)
    start = size_y / 2 - 4
    tab = Pos(0, start + tab_l / 2, 0) * Box(tab_w, tab_l + 8, plate_t, align=BOTTOM)
    for i in (0, 1):
        y = start + 4 + bar + slot_t / 2 + i * (slot_t + bar)
        tab -= Pos(0, y, 0) * Box(slot_w, slot_t, 4 * plate_t)
    centre = start + 4 + bar + slot_t + bar / 2
    return Adapter(
        solids={"tab": plate + tab},
        ports={
            "a": Placed((0, centre, 0), (0, 1, 0), (1, 0, 0)),
            "b": Placed((0, 0, plate_t), (0, 0, 1), (1, 0, 0)),
        },
        types={
            "a": {
                "type": "strap_slot",
                "gender": "neutral",
                "slot_w_mm": slot_t,
                "slot_l_mm": slot_w,
            },
            "b": {"type": "bolt_pattern", "gender": "female"},
        },
        hardware=[],
        notes=[
            f"Slots are {slot_w:.1f} x {slot_t:.1f} mm. Check that your webbing passes 3 mm, doubled if sewn.",
            "Use one tab per strap so the shell cannot rotate.",
        ],
        chosen={"slot_length_mm": slot_w, "slot_gap_mm": slot_t},
    )


PAIRS = {
    ("bearing_seat", "shaft_d"): seat_to_d_shaft,
    ("edge_lip", "bolt_pattern"): lip_to_bolts,
    ("tube_round", "bolt_pattern"): tube_to_bolts,
    ("strap", "bolt_pattern"): strap_to_bolts,
}


def make_adapter(
    port_a: dict, port_b: dict, offset_mm: float = 0.0, measured: dict[str, float] | None = None
) -> tuple[dict[str, Any], Adapter | None]:
    """Answer and part. ``status`` is ok, needs_measurement, no_adapter or invalid."""
    pair = (port_a["type"], port_b["type"])
    label = {"from": pair[0], "to": pair[1]}
    if pair not in PAIRS:
        return {"status": "no_adapter", "pair": label, "supported": sorted(map(list, PAIRS))}, None
    a, b = Side(port_a, measured or {}), Side(port_b, {}, trusted=True)
    try:
        if not (math.isfinite(offset_mm) and 0 <= offset_mm <= 300):
            raise ValueError("offset_mm must lie between 0 and 300")
        part = PAIRS[pair](a, b, offset_mm)
    except NeedsMeasurement as error:
        return {
            "status": "needs_measurement",
            "pair": label,
            "measure": error.names,
            "why": "The record has no size for this that a standard fixes or two sources agree on.",
        }, None
    except ValueError as error:
        return {"status": "invalid", "pair": label, "why": str(error)}, None
    if not all(
        s.is_valid and s.volume > 0 for shape in part.solids.values() for s in shape.solids()
    ):
        return {"status": "invalid", "pair": label, "why": "These sizes give no valid solid."}, None
    part.used = a.used
    record = {
        "status": "ok",
        "pair": label,
        "ports": {
            name: {
                **part.types[name],
                "frame": {"origin_mm": list(p.origin), "z_axis": list(p.z), "x_axis": list(p.x)},
            }
            for name, p in part.ports.items()
        },
        "object_values_used": a.used,
        "robot_side_values_used": b.used,
        "design_choices": {**CHOICES, **{k: round(v, 3) for k, v in part.chosen.items()}},
        "hardware": part.hardware,
        "notes": part.notes,
        "print_hints": HINTS,
        "claim": "Computed geometry. Not checked for strength.",
        "volume_cm3": round(sum(s.volume for s in part.solids.values()) / 1000, 2),
    }
    return record, part
