"""Archetype id to generator, with reference parameters used only to exercise the code.

The numbers below are round test inputs. They describe no product and are never
written to a record or shown on the site.
"""

from __future__ import annotations

from collections.abc import Callable

from scavenger.archetypes import hero, rest, simple
from scavenger.archetypes.base import Geometry, Params

GENERATORS: dict[str, Callable[[Params], Geometry]] = {
    "wheel": hero.wheel,
    "tube_cart": hero.tube_cart,
    "shell_mesh": hero.shell_mesh,
    "ball_bearing": simple.ball_bearing,
    "dome": simple.dome,
    "box": simple.box,
    "crate": simple.crate,
    "sheet": simple.sheet,
    "grid_plate": simple.grid_plate,
    "deck": simple.deck,
    "table": simple.table,
    "pipe_set": simple.pipe_set,
    "hinge": simple.hinge,
    "truck": rest.truck,
    "caster": rest.caster,
    "hub_motor": rest.hub_motor,
    "spoked_wheel": rest.spoked_wheel,
    "disc_base": rest.disc_base,
    "turntable": rest.turntable,
    "slide": rest.slide,
    "prong_pivot": rest.prong_pivot,
    "tripod": rest.tripod,
    "balanced_arm": rest.balanced_arm,
    "chain_set": rest.chain_set,
    "bowden": rest.bowden,
    "tape_spring": rest.tape_spring,
    "drill_gearmotor": rest.drill_gearmotor,
    "worm_gearmotor": rest.worm_gearmotor,
    "tube_frame": rest.tube_frame,
}

#: (low, reference, high) for each required parameter.
REFERENCE: dict[str, dict[str, tuple[float, float, float]]] = {
    "wheel": {
        "outer_diameter_mm": (50, 100, 200),
        "width_mm": (20, 30, 60),
        "seat_d_mm": (15, 20, 30),
        "seat_depth_mm": (4, 6, 10),
    },
    "tube_cart": {
        "length_mm": (300, 400, 700),
        "width_mm": (250, 300, 500),
        "height_mm": (500, 700, 1000),
        "basket_count": (2, 3, 4),
    },
    "shell_mesh": {
        "length_mm": (200, 250, 320),
        "width_mm": (150, 200, 260),
        "height_mm": (100, 150, 200),
        "thickness_mm": (10, 20, 35),
    },
    "ball_bearing": {
        "bore_d_mm": (5, 10, 40),
        "outer_d_mm": (15, 30, 80),
        "width_mm": (4, 10, 18),
    },
    "dome": {"outer_diameter_mm": (100, 200, 400), "depth_mm": (50, 100, 200)},
    "box": {
        "length_mm": (200, 400, 800),
        "width_mm": (150, 300, 600),
        "height_mm": (100, 200, 450),
    },
    "crate": {
        "length_mm": (200, 400, 800),
        "width_mm": (150, 300, 600),
        "height_mm": (100, 200, 450),
    },
    "sheet": {
        "length_mm": (100, 500, 1000),
        "width_mm": (100, 500, 1000),
        "thickness_mm": (2, 10, 30),
    },
    "grid_plate": {
        "width_mm": (200, 400, 800),
        "height_mm": (200, 400, 600),
        "thickness_mm": (3, 5, 10),
    },
    "deck": {
        "length_mm": (600, 800, 1000),
        "width_mm": (150, 200, 260),
    },
    "table": {
        "length_mm": (300, 500, 1200),
        "width_mm": (300, 500, 800),
        "height_mm": (300, 400, 750),
        "top_thickness_mm": (15, 30, 60),
        "leg_section_mm": (30, 50, 80),
    },
    "pipe_set": {
        "od_mm": (16, 30, 110),
        "wall_mm": (1, 2, 5),
        "length_mm": (150, 300, 1000),
        "socket_depth_mm": (12, 20, 60),
    },
    "hinge": {
        "length_mm": (40, 80, 200),
        "open_width_mm": (30, 60, 100),
        "thickness_mm": (1, 2, 3),
    },
    "truck": {
        "axle_length_mm": (150, 200, 300),
        "wheel_d_mm": (40, 50, 80),
    },
    "caster": {
        "wheel_d_mm": (30, 60, 120),
        "total_height_mm": (45, 85, 160),
    },
    "hub_motor": {
        "wheel_d_mm": (100, 200, 350),
    },
    "spoked_wheel": {
        "rim_bsd_mm": (300, 500, 700),
    },
    "disc_base": {
        "diameter_mm": (200, 300, 500),
        "height_mm": (60, 90, 120),
    },
    "turntable": {
        "diameter_mm": (150, 300, 600),
    },
    "slide": {
        "length_mm": (200, 500, 900),
        "height_mm": (27, 40, 60),
        "thickness_mm": (8, 12, 20),
    },
    "prong_pivot": {
        "prong_pitch_mm": (4, 8, 12),
        "prong_w_mm": (2, 4, 7),
    },
    "tripod": {
        "max_height_mm": (300, 1500, 2200),
    },
    "balanced_arm": {
        "shade_d_mm": (80, 150, 300),
    },
    "chain_set": {
        "pitch_mm": (6, 10, 20),
        "teeth": (9, 20, 48),
    },
    "bowden": {
        "cable_d_mm": (1, 2, 3),
        "housing_d_mm": (3, 6, 9),
    },
    "tape_spring": {
        "blade_width_mm": (10, 20, 35),
    },
    "drill_gearmotor": {
        "length_mm": (140, 200, 280),
        "height_mm": (160, 220, 300),
    },
    "worm_gearmotor": {
        "shaft_d_mm": (6, 10, 18),
        "length_mm": (120, 200, 300),
    },
    "tube_frame": {
        "seat_tube_mm": (350, 500, 650),
        "top_tube_mm": (450, 550, 650),
        "wheelbase_mm": (900, 1000, 1150),
    },
}


def generate(archetype: str, params: Params) -> Geometry | None:
    """Geometry of an instance, or None when the archetype has no generator yet."""
    generator = GENERATORS.get(archetype)
    return generator(params) if generator else None
