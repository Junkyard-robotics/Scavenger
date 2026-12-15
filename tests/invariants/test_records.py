"""S1, S3, S4, S5, S7, S8, S10, S14, S15, S16 and V6: each must fail on a planted fault."""

import re

import pytest
from conftest import SOURCE, port, val
from pydantic import ValidationError

from scavenger import validate
from scavenger.models import ObjectRecord
from scavenger.project import ROOT


def build(data):
    return ObjectRecord.model_validate(data)


def rules(data, vocab):
    return {p.rule for p in validate.check_record(build(data), vocab)}


def test_fixture_is_clean(wheel, vocab):
    assert validate.check_record(wheel, vocab) == []


@pytest.mark.parametrize(
    "value",
    [
        {"value": 5, "unit": "mm"},
        {"value": 5, "unit": "mm", "basis": "manufacturer"},
        {"value": 5, "unit": "mm", "basis": "inferred"},
        {"value": None, "basis": "manufacturer", "source": SOURCE},
        {"value": "", "basis": "manufacturer", "source": SOURCE},
    ],
)
def test_s1_value_without_evidence(wheel_data, value):
    wheel_data["mass_g"] = value
    with pytest.raises(ValidationError):
        build(wheel_data)


def test_s1_material_and_port_without_source(wheel_data):
    wheel_data["materials"][0]["source"] = None
    with pytest.raises(ValidationError, match="S1"):
        build(wheel_data)
    wheel_data["materials"].pop(0)
    wheel_data["ports"][0]["source"] = None
    with pytest.raises(ValidationError, match="S1"):
        build(wheel_data)


def test_s3_class_has_ranges_only(wheel_data):
    wheel_data["kind"] = "class"
    with pytest.raises(ValidationError, match="S3"):
        build(wheel_data)


def test_v6_no_made_port_on_a_class(wheel_data):
    wheel_data["kind"] = "class"
    for value in wheel_data["archetype_params"].values():
        value["value"] = [value["value"], value["value"] + 1]
    wheel_data["ports"] = [
        port("plate", "core", "bolt_pattern", origin="made", requires_operation="drill")
    ]
    with pytest.raises(ValidationError, match="V6"):
        build(wheel_data)


def test_s4_port_needs_frame_and_component(wheel_data):
    wheel_data["ports"][0]["component"] = "nowhere"
    with pytest.raises(ValidationError, match="S4"):
        build(wheel_data)
    wheel_data["ports"][0]["component"] = "core"
    del wheel_data["ports"][0]["frame"]
    with pytest.raises(ValidationError, match="frame"):
        build(wheel_data)


def test_s5_port_behind_a_hazard(wheel_data, vocab):
    wheel_data["hazards"] = [{"id": "battery_lithium", "component": "core"}]
    wheel_data["ports"][0]["access"] = "after_disassembly"
    assert "S5" in rules(wheel_data, vocab)


def test_unknown_vocabulary(wheel_data, vocab):
    wheel_data["ports"].append(port("odd", "core", "magic_socket"))
    wheel_data["archetype_params"]["sparkle_mm"] = val(3)
    assert rules(wheel_data, vocab) == {"vocab"}


def test_v7_same_as_must_resolve(wheel_data, vocab):
    wheel_data["same_as"] = "part.bearing.nowhere"
    assert "V7" in rules(wheel_data, vocab)


def test_s8_banned_word(wheel_data, vocab):
    wheel_data["summary"] = "A proven wheel."
    assert "S8" in rules(wheel_data, vocab)


def test_s7_foreign_files(tmp_path):
    folder = tmp_path / "objects/wheel/x"
    (folder / "photos").mkdir(parents=True)
    (folder / "maker.step").write_text("x")
    (folder / "photos/a.jpg").write_text("x")
    assert [p.rule for p in validate.check_files(tmp_path)] == ["S7", "S7"]


def test_s10_private_path(tmp_path):
    (tmp_path / "notes.md").write_text("see research/scavenger/discovery/x.md")
    assert [p.rule for p in validate.check_leaks(tmp_path)] == ["S10"]


def test_s14_policy_constants_only_in_config():
    pattern = re.compile(r"(derat\w*|tolerance)\s*(:\s*float\s*)?=\s*[\d.]+", re.I)
    for path in (ROOT / "src").rglob("*.py"):
        assert not pattern.search(path.read_text()), path


def test_s16_roles_and_features_stay_independent():
    banned = re.compile(r"^\s*(from|import)\s+scavenger\.(ingest|build|web|mcp_server)", re.M)
    for folder in ("roles", "features"):
        for path in (ROOT / "src/scavenger" / folder).rglob("*.py"):
            assert not banned.search(path.read_text()), path


def test_repository_is_clean():
    assert [str(p) for p in validate.load_all().problems] == []
