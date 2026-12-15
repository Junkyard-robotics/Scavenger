"""Archetype id to generator, with reference parameters used only to exercise the code.

The numbers below are round test inputs. They describe no product and are never
written to a record or shown on the site.
"""

from __future__ import annotations

from collections.abc import Callable

from scavenger.archetypes import hero, simple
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
        "thickness_mm": (8, 10, 15),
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
}


def generate(archetype: str, params: Params) -> Geometry | None:
    """Geometry of an instance, or None when the archetype has no generator yet."""
    generator = GENERATORS.get(archetype)
    return generator(params) if generator else None
