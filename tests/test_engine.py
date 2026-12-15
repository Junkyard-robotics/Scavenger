"""Frames, fit rules, adapters, the build and its determinism."""

import hashlib
import json
import re

import numpy as np
import pytest
from build123d import import_step

from scavenger import DISCLAIMER
from scavenger.build.pipeline import build
from scavenger.frames import frame_matrix, mate
from scavenger.query import Library

HERO_PAIRS = [
    ("inline_84mm#seat_left", "motor_shaft_6mm_d"),
    ("ikea_raskog#rim_top_front", "plate_m4_40"),
    ("bicycle_helmet#strap_left", "plate_m4_40"),
]


@pytest.fixture(scope="module")
def lib(dist):
    return Library(dist)


def test_mated_frames_face_each_other():
    fixed = frame_matrix((10, 0, 5), (0, 0, 1), (1, 0, 0))
    moving = frame_matrix((0, 3, 0), (0, 1, 0), (0, 0, 1))
    moved = mate(fixed, moving) @ moving
    assert np.allclose(moved[:3, 3], fixed[:3, 3])
    assert np.allclose(moved[:3, 2], -fixed[:3, 2])


@pytest.mark.parametrize(("a", "b"), HERO_PAIRS)
def test_hero_adapters(lib, a, b, tmp_path):
    assert lib.check_fit(a, b)["result"] == "adapter_needed"
    made = lib.make_adapter(a, b, out=tmp_path)
    assert made["status"] == "ok"
    step = next(f for f in made["files"] if f.endswith(".step"))
    solids = import_step(step).solids()
    assert solids and all(s.is_valid and s.volume > 0 for s in solids)


def test_adapter_refuses_to_guess(lib):
    asked = lib.make_adapter("ikea_raskog#upright_left", "plate_m4_40")
    assert asked["status"] == "needs_measurement" and asked["measure"] == ["od_mm"]
    given = lib.make_adapter("ikea_raskog#upright_left", "plate_m4_40", measured={"od_mm": 30})
    assert given["status"] == "ok"
    none = lib.make_adapter("bicycle_helmet#rim", "plate_m4_40")
    assert none["status"] == "no_adapter" and none["hint"]["tool"] == "log_gap"
    assert "error" in lib.make_adapter("nothing#x", "plate_m4_40")


def snapshot(folder):
    return {
        str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(folder.rglob("*"))
        if p.is_file() and p.suffix != ".sqlite"
    }


def test_build_is_deterministic(dist, tmp_path):
    build(dist=tmp_path / "again")
    assert snapshot(tmp_path / "again") == snapshot(dist)


def test_geometry_is_deterministic_without_the_cache(dist, tmp_path, monkeypatch):
    from scavenger.build import pipeline

    real = pipeline.Cache.__init__

    def fresh(self, root):
        real(self, root)
        self.folder = tmp_path / "cache"

    monkeypatch.setattr(pipeline.Cache, "__init__", fresh)
    build(dist=tmp_path / "fresh")
    assert snapshot(tmp_path / "fresh") == snapshot(dist)


def test_outputs(dist):
    catalog = json.loads((dist / "catalog.json").read_text())
    report = json.loads((dist / "build-report.json").read_text())
    assert len(catalog["objects"]) == 30
    assert report["excluded"] == report["wording"] == []
    assert DISCLAIMER in (dist / "llms.txt").read_text()
    heroes = json.loads((dist / "transplants.json").read_text())["transplants"]
    assert [t["adapter"]["status"] for t in heroes] == ["ok"] * 3
    for line in catalog["objects"]:
        full = json.loads((dist / f"api/v1/objects/{line['id']}.json").read_text())
        assert full["catalog_hash"] == catalog["catalog_hash"]
        if full["views"]:
            assert "rendered from Scavenger geometry" in full["views"]["caption"]
            assert full["id"] in full["views"]["caption"]
            for key in ("model", "plate", "thumbnail"):
                assert (dist / full["views"][key]).stat().st_size > 500
        else:
            assert full["geometry"]["status"] == "pending" and full["geometry"]["why"]
        for p in full["ports"]:
            if p["frame_basis"] != "pending":
                assert len(p["frame"]["origin_mm"]) == 3


def test_drawn_proportions_never_reach_an_adapter(dist):
    for t in json.loads((dist / "transplants.json").read_text())["transplants"]:
        record = json.loads((dist / f"api/v1/objects/{t['object']}.json").read_text())
        drawn = " ".join(record["geometry"]["illustrative"])
        for used in re.findall(r"\w+_mm", json.dumps(t["adapter"].get("used", {}))):
            assert used not in drawn
