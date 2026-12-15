"""Revolved and prismatic generators (document 06 section 3, second group)."""

from __future__ import annotations

import math

from build123d import Box, Cylinder, Pos, Rot, Sphere, fillet

from scavenger.archetypes.base import Geometry, Params, Placed
from scavenger.archetypes.shapes import (
    BOTTOM,
    group,
    half_ellipsoid,
    open_tray,
    ring,
    rod,
    round_vertical_edges,
    tube,
)

UP, DOWN, X, Y = (0, 0, 1), (0, 0, -1), (1, 0, 0), (0, 1, 0)


def ball_bearing(p: Params) -> Geometry:
    bore, od, width = p.need("bore_d_mm", "outer_d_mm", "width_mm")
    if bore >= od:
        raise ValueError("the bore is larger than the bearing")
    p.only_drawn("ring sections and balls")
    gap = od - bore
    pitch, ball = (bore + od) / 2, 0.27 * gap
    inner = ring(bore + 0.34 * gap, bore, width, -width / 2)
    outer = ring(od, od - 0.34 * gap, width, -width / 2)
    count = max(5, int(0.6 * math.pi * pitch / ball))
    balls = [
        Pos(pitch / 2 * math.cos(t), pitch / 2 * math.sin(t), 0) * Sphere(ball / 2)
        for t in (2 * math.pi * i / count for i in range(count))
    ]
    half = width / 2
    return Geometry(
        solids={"inner_ring": inner, "outer_ring": outer, "balls": group(balls)},
        ports={
            "bore": Placed((0, 0, half), UP, X, ("width_mm",)),
            "outer_race": Placed((0, 0, -half), DOWN, X, ("width_mm",)),
        },
        explode={"inner_ring": (0, 0, 2 * width), "balls": (0, 0, width)},
        illustrative=p.illustrative,
    )


def dome(p: Params) -> Geometry:
    """Bowl turned upside down: rim at z = 0."""
    od, depth = p.need("outer_diameter_mm", "depth_mm")
    wall = p.draw("thickness_mm", 0.008 * od)
    p.only_drawn("wall curve")
    r = od / 2
    bowl = half_ellipsoid(r, r, depth) - half_ellipsoid(r - wall, r - wall, depth - wall)
    return Geometry(
        solids={"bowl": bowl},
        ports={"rim": Placed((r, 0, 0), DOWN, X, ("outer_diameter_mm",))},
        illustrative=p.illustrative,
    )


def _container(p: Params, name: str, wall_share: float, handles: bool) -> Geometry:
    length, width, height = p.need("length_mm", "width_mm", "height_mm")
    wall = p.draw("wall_mm", wall_share * width)
    body = open_tray(length, width, height, wall, wall, 0.05 * width)
    p.only_drawn("corner radius and ribs")
    if handles:
        p.only_drawn("handle openings")
        slot = Rot(0, 90, 0) * round_vertical_edges(
            Box(0.1 * height, 0.28 * width, 2 * length), 0.045 * height
        )
        body -= Pos(0, 0, 0.82 * height) * slot
    else:
        p.only_drawn("rim lip")
        lip = round_vertical_edges(Box(length, width, 3 * wall, align=BOTTOM), 0.05 * width)
        hole = Box(length - 2 * wall, width - 2 * wall, 3 * wall, align=BOTTOM)
        slim = open_tray(length - 6 * wall, width - 6 * wall, height, wall, wall, 0.05 * width)
        hole = Box(length - 8 * wall, width - 8 * wall, 3 * wall, align=BOTTOM)
        body = slim + Pos(0, 0, height - 3 * wall) * (lip - hole)
    ports = {
        "rim": Placed((0, -width / 2, height), (0, -1, 0), X, ("width_mm", "height_mm")),
        "wall_long": Placed((0, -width / 2, height / 2), (0, -1, 0), X, ("width_mm", "height_mm")),
        "wall_short": Placed((length / 2, 0, height / 2), X, Y, ("length_mm", "height_mm")),
        "floor": Placed((0, 0, 0), DOWN, X),
    }
    return Geometry(solids={name: body}, ports=ports, illustrative=p.illustrative)


def box(p: Params) -> Geometry:
    return _container(p, "box", 0.008, handles=False)


def crate(p: Params) -> Geometry:
    return _container(p, "crate", 0.012, handles=True)


def sheet(p: Params) -> Geometry:
    length, width, thick = p.need("length_mm", "width_mm", "thickness_mm")
    return Geometry(
        solids={"sheet": Box(length, width, thick, align=BOTTOM)},
        ports={
            "face_top": Placed((0, 0, thick), UP, X, ("thickness_mm",)),
            "face_bottom": Placed((0, 0, 0), DOWN, X),
        },
        illustrative=p.illustrative,
    )


def grid_plate(p: Params) -> Geometry:
    """Board standing in the xy plane, holes as upright slots."""
    width, height, thick = p.need("width_mm", "height_mm", "thickness_mm")
    pitch_x = p.draw("pitch_x_mm", width / 12)
    pitch_y = p.draw("pitch_y_mm", height / 12)
    hole_w = p.draw("hole_w_mm", 0.15 * pitch_x)
    hole_h = p.draw("hole_h_mm", hole_w)
    p.only_drawn("hole margin and corner radius")
    board = round_vertical_edges(Box(width, height, thick, align=BOTTOM), 0.015 * width)
    stagger = p.values.get("stagger_mm") or 0.0
    nx = int((width - pitch_x) / pitch_x)
    ny = int((height - pitch_y - stagger) / pitch_y)
    shift = (-stagger / 2, stagger / 2)
    cutter = Box(hole_w, hole_h, 3 * thick)
    holes = [
        Pos((i - (nx - 1) / 2) * pitch_x, (j - (ny - 1) / 2) * pitch_y + shift[i % 2], thick / 2)
        * cutter
        for i in range(nx)
        for j in range(ny)
    ]
    board -= holes
    return Geometry(
        solids={"board": board},
        ports={
            "grid": Placed((0, 0, thick), UP, X, ("thickness_mm",)),
            "edge": Placed((0, -height / 2, thick / 2), (0, -1, 0), X, ("height_mm",)),
        },
        illustrative=p.illustrative,
    )


def deck(p: Params) -> Geometry:
    length, width = p.need("length_mm", "width_mm")
    thick = p.draw("thickness_mm", 0.05 * width)
    base = p.draw("wheelbase_mm", 0.45 * length)
    pitch_x = p.draw("truck_pitch_x_mm", 0.07 * length)
    pitch_y = p.draw("truck_pitch_y_mm", 0.2 * width)
    hole = p.draw("truck_hole_d_mm", 0.025 * width)
    p.only_drawn("nose, tail and concave (drawn flat)")
    board = Box(length, width, thick, align=BOTTOM)
    board = fillet(board.edges().filter_by(lambda e: abs(e.tangent_at(0.5).Z) > 0.9), 0.49 * width)
    for sx in (-1, 1):
        centre = sx * (base / 2 + pitch_x / 2)
        for dx in (-pitch_x / 2, pitch_x / 2):
            for dy in (-pitch_y / 2, pitch_y / 2):
                board -= Pos(centre + dx, dy, 0) * Cylinder(hole / 2, 3 * thick)
    where = ("wheelbase_mm", "truck_pitch_x_mm")
    reach = base / 2 + pitch_x / 2
    return Geometry(
        solids={"deck": board},
        ports={
            "truck_front": Placed((reach, 0, 0), DOWN, X, where),
            "truck_rear": Placed((-reach, 0, 0), DOWN, X, where),
            "face_top": Placed((0, 0, thick), UP, X, ("thickness_mm",)),
        },
        illustrative=p.illustrative,
    )


def table(p: Params) -> Geometry:
    length, width, height, top_t, leg = p.need(
        "length_mm", "width_mm", "height_mm", "top_thickness_mm", "leg_section_mm"
    )
    if top_t >= height or 2 * leg >= min(length, width):
        raise ValueError("the legs do not fit under the top")
    top = Pos(0, 0, height - top_t) * Box(length, width, top_t, align=BOTTOM)
    x, y = (length - leg) / 2, (width - leg) / 2
    legs = [
        Pos(sx * x, sy * y, 0) * Box(leg, leg, height - top_t, align=BOTTOM)
        for sx in (-1, 1)
        for sy in (-1, 1)
    ]
    under = ("height_mm", "top_thickness_mm", "leg_section_mm")
    return Geometry(
        solids={"top": top, "legs": group(legs)},
        ports={
            "face_top": Placed((0, 0, height), UP, X, ("height_mm",)),
            "face_under": Placed((0, 0, height - top_t), DOWN, X, under),
            "leg_screw": Placed((x, y, height - top_t), DOWN, X, under),
        },
        explode={"top": (0, 0, 0.5 * height)},
        illustrative=p.illustrative,
    )


def pipe_set(p: Params) -> Geometry:
    """A pipe along z with a 90 degree elbow drawn above it."""
    od, wall, length, socket = p.need("od_mm", "wall_mm", "length_mm", "socket_depth_mm")
    if 2 * wall >= od:
        raise ValueError("the wall fills the pipe")
    bore = p.draw("socket_id_mm", od)
    outer = p.draw("fitting_od_mm", od + 2.6 * wall)
    p.only_drawn("elbow body")
    shown = 9 * od
    if length > shown:  # a sales length would be a thread on the page
        p.only_drawn("pipe cut short in the drawing")
        length = shown
    reach = socket + 0.55 * outer
    solid = rod((0, 0, 0), (0, 0, reach), outer) + rod((0, 0, reach), (reach, 0, reach), outer)
    solid += Pos(0, 0, reach) * Sphere(outer / 2)
    cut_a = Cylinder(bore / 2, socket, align=BOTTOM)
    cut_b = Pos(reach - socket, 0, reach) * Rot(0, 90, 0) * Cylinder(bore / 2, socket, align=BOTTOM)
    channel = od - 2 * wall
    solid -= cut_a
    solid -= cut_b
    solid -= rod((0, 0, 0), (0, 0, reach), channel)
    solid -= rod((0, 0, reach), (reach, 0, reach), channel)
    fitting = Pos(0, 0, length - socket) * solid
    top = length - socket
    return Geometry(
        solids={"pipe": tube(od, wall, length), "fitting": fitting},
        ports={
            "pipe_base": Placed((0, 0, 0), DOWN, X),
            "pipe_top": Placed((0, 0, length), UP, X, ("pipe cut short in the drawing",)),
            "socket_base": Placed((0, 0, top), DOWN, X, ("pipe cut short in the drawing",)),
            "socket_side": Placed((reach, 0, top + reach), X, UP, ("elbow body",)),
        },
        explode={"fitting": (0, 0, 2.5 * socket)},
        illustrative=p.illustrative,
    )


def hinge(p: Params) -> Geometry:
    """Opened flat in the xy plane, pin along x."""
    length, open_w, thick = p.need("length_mm", "open_width_mm", "thickness_mm")
    knuckle = p.draw("knuckle_d_mm", 3.2 * thick)
    hole = p.draw("hole_d_mm", 0.07 * open_w)
    holes = round(p.draw("holes_per_leaf", 3))
    p.only_drawn("hole positions")
    p.only_drawn("knuckle count")
    leaf_w = (open_w - knuckle) / 2
    if leaf_w <= hole:
        raise ValueError("the leaves are narrower than their holes")
    leaves = {}
    parts = 5
    for side, name in ((-1, "leaf_a"), (1, "leaf_b")):
        y = side * (knuckle / 2 + leaf_w / 2)
        leaf = Pos(0, y, 0) * Box(length, leaf_w + 0.2 * knuckle, thick, align=BOTTOM)
        for i in range(holes):
            x = (i + 0.5) * length / holes - length / 2
            leaf -= Pos(x, y, 0) * Cylinder(hole / 2, 4 * thick)
        for k in range(parts):
            if (k % 2 == 0) == (side < 0):
                x0 = -length / 2 + k * length / parts
                leaf += rod((x0, 0, knuckle / 2), (x0 + length / parts, 0, knuckle / 2), knuckle)
        leaf -= rod((-length, 0, knuckle / 2), (length, 0, knuckle / 2), 0.5 * knuckle)
        leaves[name] = leaf
    pin = rod((-length / 2, 0, knuckle / 2), (length / 2, 0, knuckle / 2), 0.48 * knuckle)
    centre = knuckle / 2 + leaf_w / 2
    where = ("open_width_mm", "knuckle_d_mm", "hole positions")
    return Geometry(
        solids={**leaves, "pin": pin},
        ports={
            "leaf_a_holes": Placed((0, -centre, thick), UP, X, where),
            "leaf_b_holes": Placed((0, centre, thick), UP, X, where),
        },
        explode={"leaf_a": (0, -0.4 * open_w, 0), "leaf_b": (0, 0.4 * open_w, 0)},
        illustrative=p.illustrative,
    )
