"""Small helpers over build123d used by several generators."""

from __future__ import annotations

import math

from build123d import Align, Axis, Box, Compound, Cylinder, Pos, Rot, Sphere, fillet, scale

BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def ring(outer_d: float, inner_d: float, height: float, z: float = 0.0):
    """Ring standing on z."""
    return Pos(0, 0, z) * (
        Cylinder(outer_d / 2, height, align=BOTTOM) - Cylinder(inner_d / 2, height, align=BOTTOM)
    )


def tube(outer_d: float, wall: float, length: float):
    inner = outer_d - 2 * wall
    body = Cylinder(outer_d / 2, length, align=BOTTOM)
    return body - Cylinder(inner / 2, length, align=BOTTOM) if inner > 0 else body


def half_ellipsoid(a: float, b: float, c: float):
    """Upper half of an ellipsoid with half axes a, b and height c, standing on z = 0."""
    whole = scale(Sphere(1), by=(a, b, c))
    big = 4 * max(a, b, c)
    return whole & Box(big, big, big, align=BOTTOM)


def round_vertical_edges(box, radius: float):
    return fillet(box.edges().filter_by(Axis.Z), radius) if radius > 0.05 else box


def open_tray(length: float, width: float, height: float, wall: float, floor: float, radius: float):
    """Box without a lid, standing on z = 0."""
    radius = min(radius, 0.45 * min(length, width))
    outer = round_vertical_edges(Box(length, width, height, align=BOTTOM), radius)
    inner = Box(length - 2 * wall, width - 2 * wall, height, align=BOTTOM)
    return outer - Pos(0, 0, floor) * round_vertical_edges(inner, max(0.0, radius - wall))


def rod(start, end, diameter: float):
    """Round rod between two points."""
    dx, dy, dz = (b - a for a, b in zip(start, end, strict=True))
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    tilt = math.degrees(math.acos(dz / length))
    turn = math.degrees(math.atan2(dy, dx))
    return (
        Pos(*start)
        * Rot(0, 0, turn)
        * Rot(0, tilt, 0)
        * Cylinder(diameter / 2, length, align=BOTTOM)
    )


def group(parts) -> Compound:
    return Compound(children=list(parts))
