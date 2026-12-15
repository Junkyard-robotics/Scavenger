"""Generators of the three hero objects: wheel, tube_cart, shell_mesh."""

from __future__ import annotations

import math

from build123d import Box, Cylinder, Pos, Rot, fillet

from scavenger.archetypes.base import Geometry, Params, Placed
from scavenger.archetypes.shapes import BOTTOM, group, half_ellipsoid, open_tray, rod, tube


def wheel(p: Params) -> Geometry:
    """Axis along z, centred on the origin."""
    od, width, seat_d, seat_depth = p.need(
        "outer_diameter_mm", "width_mm", "seat_d_mm", "seat_depth_mm"
    )
    if seat_d >= od or 2 * seat_depth >= width:
        raise ValueError("the bearing seats do not fit in the wheel")
    core_d = p.draw("core_d_mm", seat_d + 0.35 * (od - seat_d))
    bore_d = p.draw("bore_d_mm", 0.75 * seat_d)
    p.only_drawn("tread profile")
    half = width / 2
    tread = Cylinder(od / 2, width)
    tread = fillet(tread.edges(), 0.8 * min(half, (od - core_d) / 4))
    tire = tread - Cylinder(core_d / 2, width)
    core = Cylinder(core_d / 2, width) - Cylinder(bore_d / 2, width)
    for z in (half - seat_depth, -half):
        core -= Pos(0, 0, z) * Cylinder(seat_d / 2, seat_depth, align=BOTTOM)
    seat = ("width_mm",)
    return Geometry(
        solids={"tire": tire, "core": core},
        ports={
            "seat_left": Placed((0, 0, half), (0, 0, 1), (1, 0, 0), seat),
            "seat_right": Placed((0, 0, -half), (0, 0, -1), (1, 0, 0), seat),
            "axle": Placed((0, 0, 0), (0, 0, 1), (1, 0, 0)),
        },
        explode={"core": (0, 0, 1.6 * width)},
        illustrative=p.illustrative,
    )


def tube_cart(p: Params) -> Geometry:
    """Long side along x, height along z, floor at z = 0."""
    length, width, height, count = p.need("length_mm", "width_mm", "height_mm", "basket_count")
    count = round(count)
    od = p.draw("upright_od_mm", 0.035 * height)
    spacing = p.draw("upright_spacing_mm", 2.2 * od)
    depth = p.draw("basket_depth_mm", 0.11 * height)
    caster_d = p.draw("caster_d_mm", 0.08 * height)
    wall = p.draw("upright_wall_mm", 0.08 * od)
    rim = p.draw("rim_thickness_mm", 0.012 * width)
    p.only_drawn("basket levels")
    p.only_drawn("basket mesh")
    p.only_drawn("base frame")
    foot = 1.35 * caster_d
    x_tube = length / 2 - od / 2
    uprights = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            at = (sx * x_tube, sy * spacing / 2)
            uprights.append(Pos(*at, foot) * tube(od, wall, height - foot))
        # Base tube of this end, carrying two casters.
        y = width / 2 - od / 2
        uprights.append(rod((sx * x_tube, -y, foot + od / 2), (sx * x_tube, y, foot + od / 2), od))
    inner_l = p.draw("basket_length_mm", length - 2 * od)
    basket_w = p.draw("basket_width_mm", width)
    bottom, top = foot + 1.6 * od, height - depth - 0.02 * height
    levels = [bottom + i * (top - bottom) / max(1, count - 1) for i in range(count)]
    baskets = [Pos(0, 0, z) * _basket(inner_l, basket_w, depth, rim) for z in levels]
    casters = [
        Pos(sx * (x_tube - 0.12 * caster_d), sy * (width / 2 - 0.35 * caster_d), 0)
        * Rot(0, 0, 90 + 90 * sx)  # trailing inwards, so the casters stay under the cart
        * _caster(caster_d, foot)
        for sx in (-1, 1)
        for sy in (-1, 1)
    ]
    rim_z = levels[-1] + depth
    drawn = ("basket_depth_mm", "basket_width_mm")
    ports = {
        "rim_top_front": Placed((0, -basket_w / 2, rim_z), (0, -1, 0), (1, 0, 0), drawn),
        "rim_top_back": Placed((0, basket_w / 2, rim_z), (0, 1, 0), (1, 0, 0), drawn),
        "mesh_top": Placed((0, 0, levels[-1]), (0, 0, 1), (1, 0, 0), drawn),
        "mesh_bottom": Placed((0, 0, levels[0]), (0, 0, 1), (1, 0, 0), drawn),
        "upright_left": Placed((-x_tube, 0, height / 2), (-1, 0, 0), (0, 0, 1), ("upright_od_mm",)),
        "upright_right": Placed((x_tube, 0, height / 2), (1, 0, 0), (0, 0, 1), ("upright_od_mm",)),
        "caster_thread": Placed(
            (x_tube - 0.12 * caster_d, width / 2 - 0.35 * caster_d, foot),
            (0, 0, -1),
            (1, 0, 0),
            ("caster_d_mm",),
        ),
    }
    return Geometry(
        solids={"uprights": group(uprights), "baskets": group(baskets), "casters": group(casters)},
        ports=ports,
        explode={"baskets": (0, -1.4 * width, 0), "casters": (0, 0, -0.25 * height)},
        illustrative=p.illustrative,
    )


def _basket(length: float, width: float, depth: float, rim: float):
    tray = open_tray(length, width, depth, rim, 2 * rim, 0.12 * width)
    window = Box(length - 8 * rim, width - 8 * rim, 6 * rim)
    tray -= window
    wire, parts = 0.5 * rim, [tray]
    nx, ny = 9, 7
    for i in range(1, nx):
        x = -length / 2 + i * length / nx
        parts.append(rod((x, -width / 2 + 2 * rim, rim), (x, width / 2 - 2 * rim, rim), wire))
    for j in range(1, ny):
        y = -width / 2 + j * width / ny
        parts.append(rod((-length / 2 + 2 * rim, y, rim), (length / 2 - 2 * rim, y, rim), wire))
    return group(parts)


def _caster(diameter: float, height: float):
    trail, thick = 0.28 * diameter, 0.3 * diameter
    roller = Pos(trail, 0, diameter / 2) * Rot(90, 0, 0) * Cylinder(diameter / 2, thick)
    roller = fillet(roller.edges(), 0.15 * thick)
    cheek = Box(0.5 * diameter, 0.1 * diameter, 0.75 * diameter, align=BOTTOM)
    parts = [roller]
    for side in (-1, 1):
        parts.append(Pos(trail / 2, side * 0.23 * diameter, height - 0.85 * diameter) * cheek)
    parts.append(
        Pos(0, 0, height - 0.12 * diameter)
        * Cylinder(0.32 * diameter, 0.12 * diameter, align=BOTTOM)
    )
    return group(parts)


def shell_mesh(p: Params) -> Geometry:
    """Front along +x, crown along +z, rim plane at z = 0. Vents are drawn, not sourced."""
    length, width, height, thick = p.need("length_mm", "width_mm", "height_mm", "thickness_mm")
    skin = p.draw("shell_thickness_mm", 0.03 * thick)
    strap = p.draw("strap_w_mm", 0.07 * width)
    p.only_drawn("dome outline")
    p.only_drawn("vents")
    p.only_drawn("strap path")
    a, b, c = length / 2, width / 2, height
    if thick >= 0.8 * min(a, b, c) or skin >= thick:
        raise ValueError("the wall is too thick for the shell")
    outer = half_ellipsoid(a, b, c)
    middle = half_ellipsoid(a - skin, b - skin, c - skin)
    inner = half_ellipsoid(a - thick, b - thick, c - thick)
    vents = [
        Pos(x, y, 0.45 * c) * Rot(0, 0, turn) * Box(0.42 * a, 0.15 * b, 3 * c, align=BOTTOM)
        for x, y, turn in (
            (0.42 * a, 0.0, 0),
            (0.36 * a, 0.36 * b, -12),
            (0.36 * a, -0.36 * b, 12),
            (-0.3 * a, 0.0, 0),
            (-0.28 * a, 0.38 * b, 10),
            (-0.28 * a, -0.38 * b, -10),
        )
    ]
    shell, liner = outer - middle, middle - inner
    for vent in vents:
        shell -= vent
        liner -= vent
    drop = 0.75 * height
    straps = []
    for side in (-1, 1):
        y = side * (b - 0.6 * thick)
        for x in (0.35 * a, -0.35 * a):
            straps.append(_ribbon((x, y, 0.02 * c), (0, side * 0.35 * b, -drop), strap))
    anchors = ("length_mm", "width_mm", "strap path")
    return Geometry(
        solids={"shell": shell, "liner": liner, "straps": group(straps)},
        ports={
            "rim": Placed((a, 0, 0), (0, 0, -1), (1, 0, 0), ("length_mm",)),
            "strap_left": Placed((0.35 * a, b - 0.6 * thick, 0), (0, 0, -1), (1, 0, 0), anchors),
            "strap_right": Placed(
                (0.35 * a, -(b - 0.6 * thick), 0), (0, 0, -1), (1, 0, 0), anchors
            ),
        },
        explode={"shell": (0, 0, 0.8 * height), "straps": (0, 0, -0.5 * height)},
        illustrative=p.illustrative,
    )


def _ribbon(start, end, width: float):
    """Flat strap: a thin box laid from one point to the other."""
    dx, dy, dz = (e - s for s, e in zip(start, end, strict=True))
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    tilt = math.degrees(math.acos(dz / length))
    turn = math.degrees(math.atan2(dy, dx))
    return (
        Pos(*start)
        * Rot(0, 0, turn)
        * Rot(0, tilt, 0)
        * Box(0.1 * width, width, length, align=BOTTOM)
    )
