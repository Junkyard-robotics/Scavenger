"""The robot side of the three transplant views: simple shapes drawn for context.

They describe no product. The site labels them "schematic". Each builder returns
solids in the frame of the adapter's robot-side port: the robot lies towards +z.
"""

from __future__ import annotations

from build123d import Box, Cylinder, Pos, Rot, Sphere

from scavenger.archetypes.shapes import BOTTOM, group, rod


def motor(size: float):
    """Gearmotor whose shaft reaches into the hub."""
    shaft = Pos(0, 0, -0.15 * size) * Cylinder(0.036 * size, 0.3 * size, align=BOTTOM)
    boss = Pos(0, 0, 0.06 * size) * Cylinder(0.08 * size, 0.05 * size, align=BOTTOM)
    gearbox = Pos(0, 0, 0.11 * size) * Cylinder(0.22 * size, 0.28 * size, align=BOTTOM)
    can = Pos(0, 0, 0.39 * size) * Cylinder(0.2 * size, 0.36 * size, align=BOTTOM)
    return group([shaft, boss, gearbox, can])


def arm(size: float):
    """Two-link arm on a turret."""
    s = size
    base = Box(0.15 * s, 0.15 * s, 0.015 * s, align=BOTTOM)
    turret = Pos(0, 0, 0.015 * s) * Cylinder(0.055 * s, 0.07 * s, align=BOTTOM)
    shoulder, elbow, wrist = (0, 0, 0.1 * s), (-0.12 * s, 0, 0.4 * s), (0.2 * s, 0, 0.55 * s)
    parts = [base, turret, rod(shoulder, elbow, 0.05 * s), rod(elbow, wrist, 0.042 * s)]
    parts += [Pos(*at) * Sphere(0.036 * s) for at in (shoulder, elbow, wrist)]
    for side in (-1, 1):
        parts.append(Pos(0.25 * s, side * 0.022 * s, 0.55 * s) * Box(0.09 * s, 0.012 * s, 0.03 * s))
    return group(parts)


def sensor_head(size: float):
    """Neck plate with a camera, seen under the shell."""
    s = size
    plate = Box(0.55 * s, 0.35 * s, 0.02 * s, align=BOTTOM)
    neck = Pos(0, 0, 0.02 * s) * Cylinder(0.07 * s, 0.3 * s, align=BOTTOM)
    body = Pos(0, 0, -0.16 * s) * Box(0.3 * s, 0.2 * s, 0.14 * s, align=BOTTOM)
    lens = Pos(0.15 * s, 0, -0.09 * s) * Rot(0, 90, 0) * Cylinder(0.05 * s, 0.05 * s, align=BOTTOM)
    return group([plate, neck, body, lens])
