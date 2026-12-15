"""A hand-written fixture object. Its numbers are made up and never leave the tests."""

from __future__ import annotations

import copy

import pytest

from scavenger.models import ObjectRecord
from scavenger.project import load_policy, load_vocab

SOURCE = {
    "url": "https://example.org/wheel",
    "title": "Fixture page",
    "kind": "product_page",
    "retrieved": "2026-12-15",
}


def val(value, unit="mm", basis="manufacturer", **extra):
    return {"value": value, "unit": unit, "basis": basis, "source": SOURCE, **extra}


def port(name, component, type_, params=None, **extra):
    return {
        "name": name,
        "component": component,
        "type": type_,
        "gender": "female",
        "params": params or {},
        "frame": {"at": name, "z_axis": [0, 0, 1], "x_axis": [1, 0, 0]},
        "basis": "manufacturer",
        "source": SOURCE,
        **extra,
    }


WHEEL = {
    "id": "obj.wheel.fixture",
    "kind": "standard_part",
    "name": "Fixture wheel",
    "family": "wheel",
    "summary": "A wheel that exists only in the tests.",
    "updated_at": "2026-12-15",
    "archetype": "wheel",
    "archetype_params": {
        "outer_diameter_mm": val(100),
        "width_mm": val(30),
        "seat_d_mm": val(20),
        "seat_depth_mm": val(6),
    },
    "materials": [
        {
            "component": "tire",
            "material": "polyurethane",
            "basis": "manufacturer",
            "source": SOURCE,
        },
        {"component": "core", "material": "nylon", "basis": "manufacturer", "source": SOURCE},
    ],
    "components": [
        {"id": "wheel", "name": "Wheel", "separable": "yes"},
        {"id": "tire", "name": "Tread", "separable": "destructive"},
        {"id": "core", "name": "Core", "separable": "destructive"},
    ],
    "ports": [
        port("seat_left", "core", "bearing_seat", {"od_mm": val(20), "width_mm": val(6)}),
        port("seat_right", "core", "bearing_seat", {"od_mm": val(20), "width_mm": val(6)}),
    ],
}


@pytest.fixture
def wheel_data():
    return copy.deepcopy(WHEEL)


@pytest.fixture
def wheel(wheel_data):
    return ObjectRecord.model_validate(wheel_data)


@pytest.fixture
def vocab():
    return load_vocab()


@pytest.fixture
def policy():
    return load_policy()


def pytest_addoption(parser):
    parser.addoption("--update-golden", action="store_true", help="Rewrite tests/golden.")


@pytest.fixture(scope="session")
def dist(tmp_path_factory):
    """One full build, shared by the tests that read the outputs."""
    from scavenger.build.pipeline import build

    folder = tmp_path_factory.mktemp("out") / "dist"
    build(dist=folder)
    return folder
