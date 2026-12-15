"""The remaining generators (document 06 section 3, third group).

These objects publish few dimensions. The shape around the published ones is
drawn in proportion and reported as illustrative; no port relies on it.
"""

from __future__ import annotations

import math

from build123d import Box, Cylinder, Pos, Rot, Sphere

from scavenger.archetypes.base import Geometry, Params, Placed
from scavenger.archetypes.shapes import (
    BOTTOM,
    group,
    half_ellipsoid,
    ring,
    rod,
    round_vertical_edges,
    tube,
)

UP, DOWN, X, Y = (0, 0, 1), (0, 0, -1), (1, 0, 0), (0, 1, 0)
ACROSS = Rot(90, 0, 0)  # turns a z cylinder to lie along y


def _wheel(d: float, w: float, at=(0, 0, 0)):
    """Plain wheel with its axis along y."""
    return Pos(*at) * ACROSS * Cylinder(d / 2, w)


def truck(p: Params) -> Geometry:
    axle, wheel_d = p.need("axle_length_mm", "wheel_d_mm")
    wheel_w = p.draw("wheel_w_mm", 0.6 * wheel_d)
    height = p.draw("height_mm", wheel_d)
    axle_d = p.draw("axle_d_mm", 0.15 * wheel_d)
    hanger = p.draw("hanger_mm", axle - 2.6 * wheel_w)
    pitch_x, pitch_y = p.draw("base_pitch_x_mm", wheel_d), p.draw("base_pitch_y_mm", 0.8 * wheel_d)
    p.only_drawn("hanger and baseplate outline")
    top = height
    plate = Pos(0, 0, top - 6) * Box(pitch_x + 25, pitch_y + 15, 6, align=BOTTOM)
    plate -= [
        Pos(sx * pitch_x / 2, sy * pitch_y / 2, top - 10) * Cylinder(2.75, 20, align=BOTTOM)
        for sx in (-1, 1)
        for sy in (-1, 1)
    ]
    bar = _wheel(1.9 * axle_d, hanger)
    neck = rod((0, 0, 0), (0.12 * wheel_d, 0, top - 5), 0.4 * wheel_d)
    shaft = _wheel(axle_d, axle)
    y = (hanger + wheel_w) / 2 + 1
    wheels = [_wheel(wheel_d, wheel_w, (0, s * y, 0)) - _wheel(axle_d, axle) for s in (-1, 1)]
    return Geometry(
        solids={"baseplate": plate, "hanger": bar + neck + shaft, "wheels": group(wheels)},
        ports={
            "baseplate_holes": Placed((0, 0, top), UP, X, ("height_mm",)),
            "axle_left": Placed((0, axle / 2, 0), Y, X, ("axle_length_mm",)),
            "axle_right": Placed((0, -axle / 2, 0), (0, -1, 0), X, ("axle_length_mm",)),
        },
        explode={"baseplate": (0, 0, 0.8 * wheel_d), "wheels": (0, 0, -0.9 * wheel_d)},
        illustrative=p.illustrative,
    )


def caster(p: Params) -> Geometry:
    wheel_d, height = p.need("wheel_d_mm", "total_height_mm")
    wheel_w = p.draw("wheel_w_mm", 0.4 * wheel_d)
    offset = p.draw("swivel_offset_mm", 0.35 * wheel_d)
    length, width = p.draw("plate_l_mm", wheel_d), p.draw("plate_w_mm", wheel_d)
    if height <= wheel_d:
        raise ValueError("the caster is lower than its wheel")
    p.only_drawn("fork shape")
    plate = round_vertical_edges(Box(length, width, 3, align=BOTTOM), 3)
    axle = (-offset, 0, wheel_d / 2)
    cheek = 0.12 * wheel_w
    crown = height - 3
    fork = Pos(0, 0, crown - 3) * Cylinder(0.3 * width, 3, align=BOTTOM)
    for side in (-1, 1):
        y = side * (wheel_w / 2 + 1 + cheek / 2)
        arm = rod((-offset, 0, wheel_d / 2), (0, 0, crown - 1), 0.5 * wheel_d)
        fork += arm & Pos(0, y, crown / 2) * Box(4 * wheel_d, cheek, 2 * crown)
        fork += Pos(0, y, crown - 3) * Box(0.5 * width, cheek, 3, align=BOTTOM)
    fork += Pos(0, 0, crown - 3) * Box(0.4 * width, wheel_w + 2 + 2 * cheek, 3, align=BOTTOM)
    fork -= _wheel(1.04 * wheel_d, wheel_w + 1, axle)
    return Geometry(
        solids={
            "mount": Pos(0, 0, crown) * plate,
            "fork": fork,
            "wheel": _wheel(wheel_d, wheel_w, axle),
        },
        ports={"plate": Placed((0, 0, height), UP, X, ("total_height_mm",))},
        explode={"mount": (0, 0, 0.5 * wheel_d), "wheel": (0, 0, -0.8 * wheel_d)},
        illustrative=p.illustrative,
    )


def hub_motor(p: Params) -> Geometry:
    (d,) = p.need("wheel_d_mm")
    w = p.draw("wheel_w_mm", 0.3 * d)
    axle_d = p.draw("axle_d_mm", 0.09 * d)
    flat = p.draw("axle_flat_mm", 0.8 * axle_d)
    length = p.draw("axle_length_mm", 2 * w)
    p.only_drawn("tyre profile and motor covers")
    tire = ring(d, 0.74 * d, w, -w / 2)
    motor = Pos(0, 0, -0.42 * w) * Cylinder(0.37 * d, 0.84 * w, align=BOTTOM)
    motor += Pos(0, 0, 0.42 * w) * Cylinder(0.13 * d, 0.1 * w, align=BOTTOM)
    axle = Pos(0, 0, 0.52 * w) * (
        Cylinder(axle_d / 2, length - w, align=BOTTOM) & Box(2 * axle_d, flat, 4 * length)
    )
    return Geometry(
        solids={"tire": tire, "motor": motor, "axle": axle},
        ports={"axle": Placed((0, 0, 0.52 * w + length - w), UP, X, ("axle_length_mm",))},
        explode={"tire": (0, 0, -1.2 * w), "axle": (0, 0, 0.8 * w)},
        illustrative=p.illustrative,
    )


def spoked_wheel(p: Params) -> Geometry:
    (bsd,) = p.need("rim_bsd_mm")
    tyre = p.draw("tyre_w_mm", 0.05 * bsd)
    outer = p.draw("outer_diameter_mm", bsd + 2 * tyre)
    locknut = p.draw("over_locknut_mm", 0.16 * bsd)
    axle_d = p.draw("axle_d_mm", 0.015 * bsd)
    p.only_drawn("rim, hub and spoke pattern")
    height = (outer - bsd) / 2
    tire = ring(outer, bsd, 0.9 * tyre, -0.45 * tyre)
    rim = ring(bsd, bsd - 0.06 * bsd, 0.7 * tyre, -0.35 * tyre)
    flange = 0.3 * locknut
    hub = Pos(0, 0, -locknut / 2) * Cylinder(0.02 * bsd, locknut, align=BOTTOM)
    for s in (-1, 1):
        hub += Pos(0, 0, s * flange) * Cylinder(0.04 * bsd, 3)
    hub += Cylinder(axle_d / 2, locknut + 0.08 * bsd)
    spokes = []
    for i in range(32):
        s = 1 if i % 2 else -1
        a = 2 * math.pi * i / 32
        b = a + (0.9 if i % 4 < 2 else -0.9)
        r0, r1 = 0.036 * bsd, 0.472 * bsd
        start = (r0 * math.cos(b), r0 * math.sin(b), s * flange)
        spokes.append(rod(start, (r1 * math.cos(a), r1 * math.sin(a), 0), 0.004 * bsd))
    return Geometry(
        solids={"tire": tire, "rim": rim, "hub": hub, "spokes": group(spokes)},
        ports={"axle": Placed((0, 0, locknut / 2), UP, X, ("over_locknut_mm",))},
        explode={
            "tire": (0, 0, -0.3 * bsd),
            "hub": (0, 0, 0.35 * bsd),
            "spokes": (0, 0, 0.15 * bsd),
        },
        illustrative=[*p.illustrative] + ([] if height > 0 else ["tyre height"]),
    )


def disc_base(p: Params) -> Geometry:
    d, h = p.need("diameter_mm", "height_mm")
    p.only_drawn("wheels, bumper gap and top details")
    clear = 0.12 * h
    body = Pos(0, 0, clear) * Cylinder(d / 2, h - clear, align=BOTTOM)
    body -= Pos(0, 0, 0.45 * h) * ring(1.1 * d, 0.97 * d, 0.03 * h)
    body -= Pos(0, 0, 0.97 * h) * ring(0.62 * d, 0.6 * d, h)
    wheel = 0.2 * d
    for s in (-1, 1):
        body -= Pos(0, s * 0.33 * d, 0) * Box(1.15 * wheel, 0.09 * d, 1.5 * wheel)
    drive = group(_wheel(wheel, 0.06 * d, (0, s * 0.33 * d, wheel / 2)) for s in (-1, 1))
    return Geometry(
        solids={"body": body, "drive": drive},
        ports={"faceplate_grid": Placed((0, 0, h), UP, X, ("height_mm",))},
        explode={"body": (0, 0, 1.2 * h)},
        illustrative=p.illustrative,
    )


def turntable(p: Params) -> Geometry:
    (d,) = p.need("diameter_mm")
    h = p.draw("height_mm", 0.2 * d)
    p.only_drawn("plate thickness, foot and bearing")
    thick, foot = 0.35 * h, 0.4 * h
    top = Pos(0, 0, h - thick) * Cylinder(d / 2, thick, align=BOTTOM)
    base = Pos(0, 0, 0.08 * h) * Cylinder(0.2 * d, foot, align=BOTTOM)
    z = 0.08 * h + foot
    swivel = Pos(0, 0, z) * round_vertical_edges(
        Box(0.2 * d, 0.2 * d, h - thick - z, align=BOTTOM), 0.01 * d
    )
    feet = ring(0.38 * d, 0.32 * d, 0.08 * h)
    return Geometry(
        solids={"top": top, "swivel_plate": swivel, "base": base, "foot_ring": feet},
        ports={"top_face": Placed((0, 0, h), UP, X, ("height_mm",))},
        explode={
            "top": (0, 0, 0.3 * d),
            "swivel_plate": (0, 0, 0.12 * d),
            "foot_ring": (0, 0, -0.1 * d),
        },
        illustrative=p.illustrative,
    )


def slide(p: Params) -> Geometry:
    """Drawer slide drawn two thirds open along x."""
    length, height, thick = p.need("length_mm", "height_mm", "thickness_mm")
    travel = p.draw("travel_mm", length)
    p.only_drawn("rolled profiles, holes, and how far it stands open")
    open_by = 0.66 * travel

    def channel(h: float, depth: float, y: float, x: float):
        sheet = 0.09 * thick
        body = Pos(x, y, 0) * Box(length, depth, h)
        body -= Pos(x, y + sheet, 0) * Box(2 * length, depth, h - 2 * sheet)
        holes = [
            Pos(x + k * length, y, 0) * ACROSS * Cylinder(0.05 * height, 4 * thick)
            for k in (-0.42, -0.2, 0.2, 0.42)
        ]
        return body - holes

    return Geometry(
        solids={
            "outer_member": channel(height, thick, 0, 0),
            "middle_member": channel(0.74 * height, 0.7 * thick, 0.1 * thick, open_by / 2),
            "inner_member": channel(0.5 * height, 0.42 * thick, 0.2 * thick, open_by),
        },
        explode={"middle_member": (0, 3 * thick, 0), "inner_member": (0, 6 * thick, 0)},
        illustrative=p.illustrative,
    )


def prong_pivot(p: Params) -> Geometry:
    """Three prongs meeting two on one screw, axis along y."""
    pitch, prong = p.need("prong_pitch_mm", "prong_w_mm")
    if prong >= pitch:
        raise ValueError("the prongs do not fit their pitch")
    hole = p.draw("bolt_d_mm", 1.6 * prong)
    od = 3 * hole
    p.only_drawn("prong outline and length, bases and screw head")
    reach = 1.1 * od

    def finger(y: float, side: int):
        body = Pos(0, y, 0) * ACROSS * Cylinder(od / 2, prong)
        body += Pos(side * reach / 2, y, 0) * Box(reach, prong, od)
        return body - Pos(0, y, 0) * ACROSS * Cylinder(hole / 2, 4 * prong)

    three = Pos(-reach - od / 4, 0, 0) * Box(od / 2, 5.4 * pitch / 2, od)
    for k in (-1, 0, 1):
        three += finger(k * pitch, -1)
    two = Pos(reach + od / 4, 0, 0) * Box(od / 2, 4 * pitch / 2, od)
    for k in (-0.5, 0.5):
        two += finger(k * pitch, 1)
    screw = ACROSS * Cylinder(0.46 * hole, 4.6 * pitch)
    screw += Pos(0, -2.9 * pitch, 0) * ACROSS * Cylinder(0.5 * od, 1.2 * pitch)
    return Geometry(
        solids={"prongs": three, "base": two, "screw": screw},
        ports={
            "prongs": Placed((0, 0, 0), (0, -1, 0), X),
        },
        explode={"base": (1.5 * od, 0, 0), "screw": (0, -5 * pitch, 0)},
        illustrative=p.illustrative,
    )


def tripod(p: Params) -> Geometry:
    (height,) = p.need("max_height_mm")
    leg_od = p.draw("leg_od_mm", 0.016 * height)
    p.only_drawn("leg spread, column and head")
    crown, spread = 0.74 * height, 0.3 * height
    legs = []
    for i in range(3):
        a = math.radians(90 + 120 * i)
        foot = (spread * math.cos(a), spread * math.sin(a), 0)
        top = (0.03 * height * math.cos(a), 0.03 * height * math.sin(a), crown)
        mid = tuple(t + (f - t) * 0.55 for t, f in zip(top, foot, strict=True))
        legs += [rod(top, mid, leg_od), rod(mid, foot, 0.72 * leg_od)]
    column = Pos(0, 0, 0.55 * height) * Cylinder(0.5 * leg_od, 0.39 * height, align=BOTTOM)
    column += Pos(0, 0, crown - 0.02 * height) * Cylinder(
        0.04 * height, 0.035 * height, align=BOTTOM
    )
    z = 0.94 * height
    head = Pos(0, 0, z) * Cylinder(0.02 * height, 0.02 * height, align=BOTTOM)
    head += Pos(0, 0, z + 0.03 * height) * Sphere(0.018 * height)
    plate_z = z + 0.045 * height
    head += Pos(0, 0, plate_z) * Box(0.06 * height, 0.045 * height, height - plate_z, align=BOTTOM)
    head += rod((0, 0, z + 0.03 * height), (-0.14 * height, 0, z - 0.03 * height), 0.008 * height)
    return Geometry(
        solids={"legs": group(legs), "column": column, "head": head},
        ports={
            "top_camera_screw": Placed((0, 0, height), UP, X, ("max_height_mm",)),
        },
        explode={"column": (0, 0, 0.25 * height), "head": (0, 0, 0.4 * height)},
        illustrative=p.illustrative,
    )


def balanced_arm(p: Params) -> Geometry:
    (shade_d,) = p.need("shade_d_mm")
    arm = p.draw("arm_length_mm", 2.3 * shade_d)
    bar = p.draw("bar_section_mm", 0.06 * shade_d)
    p.only_drawn("linkage layout, springs, clamp and shade")
    gap = 0.2 * shade_d

    def point(start, angle: float, length: float):
        a = math.radians(angle)
        return (start[0] + length * math.cos(a), 0, start[2] + length * math.sin(a))

    base = (0, 0, 0.25 * shade_d)
    elbow = point(base, 110, arm)
    wrist = point(elbow, 25, arm)
    shift = lambda q, dx: (q[0] + dx, q[1], q[2])  # noqa: E731
    lower = rod(base, elbow, bar) + rod(shift(base, gap), shift(elbow, gap), bar)
    lower += rod(base, shift(base, gap), bar) + rod(elbow, shift(elbow, gap), bar)
    up = (gap, 0, 0)
    upper = rod(shift(elbow, up[0]), shift(wrist, up[0]), bar)
    raised = [(q[0] + gap, 0, q[2] + gap) for q in (elbow, wrist)]
    upper += rod(*raised, bar) + rod(shift(elbow, gap), raised[0], bar)
    upper += rod(shift(wrist, gap), raised[1], bar)
    mid = point(base, 110, 0.4 * arm)
    springs = [
        rod((gap / 2, s * 1.6 * bar, base[2]), (mid[0] + gap / 2, s * 1.6 * bar, mid[2]), 0.9 * bar)
        for s in (-1, 1)
    ]
    pin = Pos(0, 0, -0.1 * shade_d) * Cylinder(0.6 * bar, 0.36 * shade_d, align=BOTTOM)
    clamp = Pos(0, 0, -0.35 * shade_d) * Box(
        0.3 * shade_d, 0.2 * shade_d, 0.3 * shade_d, align=BOTTOM
    )
    clamp -= Pos(0.1 * shade_d, 0, -0.25 * shade_d) * Box(
        0.3 * shade_d, shade_d, 0.12 * shade_d, align=BOTTOM
    )
    r = shade_d / 2
    cup = half_ellipsoid(r, r, 1.2 * r) - half_ellipsoid(0.96 * r, 0.96 * r, 1.16 * r)
    neck = (wrist[0] + gap, 0, wrist[2] - 0.2 * r)
    shade = Pos(neck[0], 0, neck[2] - 1.15 * r) * cup
    return Geometry(
        solids={
            "lower_arm": lower,
            "upper_arm": upper,
            "springs": group(springs),
            "base_pin": pin,
            "clamp_base": clamp,
            "shade": shade,
        },
        explode={
            "clamp_base": (0, 0, -0.5 * shade_d),
            "shade": (0.5 * shade_d, 0, -0.6 * shade_d),
            "springs": (0, -0.6 * shade_d, 0),
            "upper_arm": (0.4 * shade_d, 0, 0.4 * shade_d),
        },
        illustrative=p.illustrative,
    )


def chain_set(p: Params) -> Geometry:
    """Sprocket in the xy plane with a length of chain over it."""
    pitch, teeth = p.need("pitch_mm", "teeth")
    width = p.draw("roller_width_mm", 0.25 * pitch)
    p.only_drawn("roller, plate and tooth outline, hub, chain length")
    n = round(teeth)
    if n < 6:
        raise ValueError("a sprocket has at least six teeth")
    radius = pitch / (2 * math.sin(math.pi / n))
    roller = 0.6 * pitch
    disc = Cylinder(radius + 0.3 * pitch, 0.8 * width) - Cylinder(0.45 * radius, 4 * width)
    # The wrap covers half the teeth; both ends run off along -x.
    half = n // 2
    angles = [math.pi / 2 - 2 * math.pi * k / n for k in range(half + 1)]
    pins = [(radius * math.cos(a), radius * math.sin(a)) for a in angles]
    start, end = pins[0], pins[-1]
    tangent = angles[-1] - math.pi / 2
    run = 5
    before = [(start[0] - k * pitch, start[1]) for k in range(run, 0, -1)]
    after = [
        (end[0] + k * pitch * math.cos(tangent), end[1] + k * pitch * math.sin(tangent))
        for k in range(1, run + 1)
    ]
    cuts = [
        Pos(radius * math.cos(a), radius * math.sin(a), 0) * Cylinder(0.52 * roller, 4 * width)
        for a in (math.pi / 2 - 2 * math.pi * k / n for k in range(n))
    ]
    path = before + pins + after
    parts = [Pos(x, y, 0) * Cylinder(roller / 2, width) for x, y in path]
    plate = 0.13 * pitch
    for i in range(len(path) - 1):
        (x0, y0), (x1, y1) = path[i], path[i + 1]
        turn = math.degrees(math.atan2(y1 - y0, x1 - x0))
        z = width / 2 + plate * (0.5 if i % 2 else 1.55)
        link = Box(pitch, 0.5 * pitch, plate)
        link += Pos(-pitch / 2, 0, 0) * Cylinder(0.34 * pitch, plate)
        link += Pos(pitch / 2, 0, 0) * Cylinder(0.34 * pitch, plate)
        place = Pos((x0 + x1) / 2, (y0 + y1) / 2, 0) * Rot(0, 0, turn)
        parts += [place * Pos(0, 0, s * z) * link for s in (-1, 1)]
    return Geometry(
        solids={"sprocket": disc - cuts, "chain": group(parts)},
        explode={"chain": (0, 0, 2 * pitch)},
        illustrative=p.illustrative,
    )


def bowden(p: Params) -> Geometry:
    """A short sample of the cable: the real length would be a thread on the page."""
    cable, housing = p.need("cable_d_mm", "housing_d_mm")
    if cable >= housing:
        raise ValueError("the cable is thicker than its housing")
    p.only_drawn("cable cut short in the drawing, end cap and barrel")
    length = 14 * housing
    outer = tube(housing, 0.28 * housing, length)
    cap = Pos(0, 0, length) * ring(1.2 * housing, 1.15 * cable, 1.2 * housing)
    wire = Pos(0, 0, -6 * housing) * Cylinder(cable / 2, length + 12 * housing, align=BOTTOM)
    wire += Pos(0, 0, length + 6 * housing) * ACROSS * Cylinder(0.6 * housing, 1.3 * housing)
    return Geometry(
        solids={"housing": outer + cap, "cable": wire},
        explode={"cable": (3 * housing, 0, 0)},
        illustrative=p.illustrative,
    )


def tape_spring(p: Params) -> Geometry:
    (width,) = p.need("blade_width_mm")
    p.only_drawn("case, hook, and how far the blade is out")
    size = 2.9 * width
    case = round_vertical_edges(Box(size, size, 1.35 * width), 0.3 * size)
    case = Rot(90, 0, 0) * case
    radius = 1.1 * width
    thick = 0.03 * width
    arc = (
        Pos(0, 0, radius)
        * Rot(0, 90, 0)
        * (
            Cylinder(radius, 4 * width, align=BOTTOM)
            - Cylinder(radius - thick, 4 * width, align=BOTTOM)
        )
    )
    strip = arc & Pos(2 * width, 0, 0) * Box(8 * width, width, 0.6 * width)
    blade = Pos(0.49 * size, 0, -0.42 * size) * strip
    blade += Pos(0.49 * size + 4 * width, 0, -0.42 * size) * Box(thick, 0.8 * width, 0.5 * width)
    return Geometry(
        solids={"case": case, "blade": blade},
        explode={"blade": (1.2 * width, 0, 0)},
        drawn_axes="xyz",
        illustrative=p.illustrative,
    )


def drill_gearmotor(p: Params) -> Geometry:
    """Pistol drill, output along x."""
    length, height = p.need("length_mm", "height_mm")
    p.only_drawn("housing, chuck, battery and gearbox outline")
    r = 0.15 * length
    axis = height - 1.15 * r
    along = Rot(0, 90, 0)
    body = Pos(-0.5 * length, 0, axis) * along * Cylinder(1.1 * r, 0.6 * length, align=BOTTOM)
    grip = Pos(-0.27 * length, 0, 0.2 * height) * round_vertical_edges(
        Box(0.23 * length, 0.17 * length, axis - 0.2 * height, align=BOTTOM), 0.05 * length
    )
    gear = Pos(0.1 * length, 0, axis) * along * Cylinder(r, 0.16 * length, align=BOTTOM)
    chuck = Pos(0.26 * length, 0, axis) * along * Cylinder(0.75 * r, 0.24 * length, align=BOTTOM)
    chuck -= Pos(0.4 * length, 0, axis) * along * Cylinder(0.2 * r, length, align=BOTTOM)
    battery = Pos(-0.22 * length, 0, 0) * round_vertical_edges(
        Box(0.55 * length, 0.38 * length, 0.2 * height, align=BOTTOM), 0.04 * length
    )
    return Geometry(
        solids={"body": body + grip, "gearmotor": gear, "chuck": chuck, "battery": battery},
        ports={
            "output_chuck": Placed((length / 2, 0, axis), X, Y, ("length_mm", "height of the axis"))
        },
        explode={
            "chuck": (0.7 * length, 0, 0),
            "gearmotor": (0.3 * length, 0, 0),
            "battery": (0, 0, -0.35 * height),
        },
        drawn_axes="y",
        illustrative=[*p.illustrative, "height of the axis"],
    )


def worm_gearmotor(p: Params) -> Geometry:
    """Can motor along x, worm box at its end, output along z."""
    shaft, length = p.need("shaft_d_mm", "length_mm")
    p.only_drawn("motor can, gear housing, shaft length and lugs")
    can = 0.3 * length
    body = Pos(-0.62 * length, 0, 0) * Rot(0, 90, 0) * Cylinder(can / 2, 0.6 * length, align=BOTTOM)
    house = 0.38 * length
    body += Pos(0.38 * length - house / 2, 0.25 * can, 0) * Cylinder(house / 2, 0.75 * can)
    centre = (0.38 * length - house / 2, 0.25 * can)
    for a in (30, 150, 270):
        x, y = (house * 0.56 * f(math.radians(a)) for f in (math.cos, math.sin))
        lug = Pos(centre[0] + x, centre[1] + y, 0) * Cylinder(0.05 * length, 0.3 * can)
        body += lug
        body -= Pos(centre[0] + x, centre[1] + y, 0) * Cylinder(0.02 * length, length)
    body += Pos(*centre, 0) * Cylinder(shaft, 0.62 * can, align=BOTTOM)
    body += Pos(*centre, 0) * Cylinder(shaft / 2, 0.95 * can, align=BOTTOM)
    return Geometry(solids={"motor": body}, drawn_axes="yz", illustrative=p.illustrative)


def tube_frame(p: Params) -> Geometry:
    """Diamond frame in the xz plane, bottom bracket at the origin."""
    seat, top, wheelbase = p.need("seat_tube_mm", "top_tube_mm", "wheelbase_mm")
    spacing = p.draw("rear_spacing_mm", 0.13 * wheelbase)
    down_od = p.draw("down_tube_od_mm", 0.035 * wheelbase)
    top_od = p.draw("top_tube_od_mm", 0.03 * wheelbase)
    p.only_drawn("tube angles, head tube and stays")
    lean = math.radians(73)
    seat_top = (-seat * math.cos(lean), 0, seat * math.sin(lean))
    joint = tuple(0.94 * c for c in seat_top)
    head = (joint[0] + top, 0, joint[2] + 0.03 * top)
    low = (head[0] + 0.08 * top * math.cos(lean), 0, head[2] - 0.2 * top)
    rear = 0.42 * wheelbase
    axle_z = 0.07 * wheelbase
    tubes = [rod(joint, head, top_od), rod((0, 0, 0), low, down_od)]
    ends = []
    for s in (-1, 1):
        end = (-rear, s * spacing / 2, axle_z)
        tubes.append(rod((0, s * 0.25 * spacing, 0), end, 0.45 * down_od))
        tubes.append(rod((joint[0], s * 0.15 * spacing, joint[2]), end, 0.4 * down_od))
        ends.append(
            Pos(*end) * ACROSS * (Cylinder(0.6 * down_od, 6) - Cylinder(0.15 * down_od, 20))
        )
    rise = (head[0] - 0.02 * top, 0, head[2] + 0.05 * top)
    return Geometry(
        solids={
            "tubes": group(tubes),
            "seat_tube": rod((0, 0, 0), seat_top, 0.9 * down_od),
            "head_tube": rod((low[0] + 0.01 * top, 0, low[2] - 0.05 * top), rise, 1.2 * down_od),
            "bottom_bracket": ACROSS * Cylinder(0.6 * down_od, 0.55 * spacing),
            "dropouts": group(ends),
        },
        illustrative=p.illustrative,
    )
