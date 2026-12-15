"""Predicates in every state they can take, and the gating of doc 04."""

import re

import pytest
from conftest import port, val

from scavenger.features import ComponentFeatures, Feature
from scavenger.models import ObjectRecord, Port, Transformation, Value
from scavenger.project import load_object, load_transformations, load_vocab, object_files
from scavenger.roles import LEVELS, PREDICATES, evaluate_object
from scavenger.roles.evaluate import gate

TRAITS = {
    "rotational_symmetry": ["rotational_symmetry"],
    "rolling_tread": ["tread"],
    "inner_race_and_outer_race": ["bearing_races"],
    "two_coaxial_rings": ["coaxial_rings"],
    "sliding_axis": ["sliding_axis"],
    "single_rotation_axis": ["revolute_axis"],
    "pivot_axis": ["revolute_axis"],
    "clamp_present": ["clamp"],
    "closed_linkage": ["closed_linkage"],
    "spring_present": ["spring"],
    "chain_and_sprocket": ["chain_and_sprocket"],
    "sheathed_cable": ["sheathed_cable"],
    "motor_and_reduction": ["motor", "reduction"],
    "guide_drive_and_motor": ["guide", "belt", "motor"],
    "two_driven_wheels": ["driven_wheels"],
    "constant_section": ["constant_section"],
    "upright_member": ["upright_member"],
    "hole_grid_present": ["hole_grid"],
    "thin_walled": ["thin_wall"],
    "curved_shell": ["curved_shell"],
    "hollow_revolved": ["hollow_revolved"],
    "closed_box": ["closed_box"],
    "opening_identified": ["opening"],
    "closed_frame_or_shell": ["closed_frame"],
}
NUMBERS = {
    "diameter_known": ["diameter"],
    "depth_known": ["depth"],
    "length_known": ["length"],
    "thickness_known": ["thickness"],
    "travel_known": ["travel"],
    "stroke_known": ["stroke"],
    "chain_pitch_known": ["chain_pitch"],
    "sprocket_teeth_known": ["teeth"],
    "cable_diameters_known": ["cable_d", "housing_d"],
    "bearing_diameters_known": ["bearing_bore", "bearing_od"],
    "footprint_known": ["footprint_l", "footprint_w"],
    "hole_pitch_and_size_known": ["hole_pitch_x", "hole_pitch_y", "hole_w"],
    "grid_extent_known": ["face_l", "face_w"],
    "interior_dimensions_known": ["interior_l", "interior_w", "interior_h"],
    "interior_volume_known": ["interior_volume_l"],
    "contact_area_known": ["face_area_cm2"],
}


def features(traits=(), numbers=(), ports=(), material="nylon", shape_known=True, **more):
    made = [Port.model_validate(p) for p in ports]
    side = more.pop("sides", {})
    return ComponentFeatures(
        object_id="obj.wheel.fixture",
        component="part",
        kind=more.pop("kind", "sku"),
        traits=frozenset(traits),
        numbers={n: Feature(5, 5, "manufacturer", (n,)) for n in numbers},
        ports=made,
        ports_by_part={c: [p for p in made if p.component == c] for c in ("part", *side)},
        part_traits={"part": frozenset(traits), **{c: frozenset(t) for c, t in side.items()}},
        materials={"part": (material, "manufacturer" if material else None)},
        material_class=load_vocab().materials,
        ratings={k: Value.model_validate(v) for k, v in more.pop("ratings", {}).items()},
        properties={k: Value.model_validate(v) for k, v in more.pop("properties", {}).items()},
        hazards=more.pop("hazards", []),
        shape_known=shape_known,
    )


def p(type_, name="any", component="part", params=None):
    return port(name, component, type_, params)


NO_SHAPE = {"shape_known": False, "material": None}
MOTOR, SPRING = {"motor_class": val("dc", None)}, {"spring_type": val("coil", None)}
BOTH = {"a": ["member_a"], "b": ["member_b"]}
NIPPLE = {"nipple_type": val("barrel", None)}
#: predicate -> (pass, fail, not_evaluated)
CASES = {
    **{n: ({"traits": t}, {}, NO_SHAPE) for n, t in TRAITS.items()},
    **{n: ({"numbers": d}, None, {}) for n, d in NUMBERS.items()},
    "flat_face_size_known": (
        {"traits": ["flat_face"], "numbers": ["face_l", "face_w"]},
        {},
        {"traits": ["flat_face"]},
    ),
    "section_known": (
        {"traits": ["constant_section"], "numbers": ["section_od"]},
        {},
        {"traits": ["constant_section"]},
    ),
    "swivel_axis_offset": (
        {"traits": ["swivel"], "numbers": ["swivel_offset"]},
        {},
        {"traits": ["swivel"]},
    ),
    "hub_port_present": ({"ports": [p("bearing_seat")]}, {}, NO_SHAPE),
    "bearing_or_bore_port_present": ({"ports": [p("axle_through")]}, {}, NO_SHAPE),
    "axle_port_present": ({"ports": [p("shaft_round")]}, {}, NO_SHAPE),
    "output_port_present": (
        {"ports": [p("shaft_d", "output")]},
        {"ports": [p("shaft_d")]},
        NO_SHAPE,
    ),
    "mount_port_present": ({"ports": [p("bolt_pattern")]}, {"ports": [p("flat_face")]}, NO_SHAPE),
    "three_mount_ports": (
        {"ports": [p("thread", f"t{i}") for i in range(3)]},
        {"ports": [p("thread")]},
        NO_SHAPE,
    ),
    "mount_ports_on_both_members": (
        {"sides": BOTH, "ports": [p("thread", "x", "a"), p("thread", "y", "b")]},
        {"sides": BOTH, "ports": [p("thread", "x", "a")]},
        NO_SHAPE,
    ),
    "base_mount_port": ({"ports": [p("thread", "base")]}, {"ports": [p("thread")]}, NO_SHAPE),
    "top_mount_port": ({"ports": [p("thread", "top")]}, {"ports": [p("thread")]}, NO_SHAPE),
    "cable_ends_identified": (
        {"ports": [p("cable_end", params=NIPPLE)]},
        {},
        {"ports": [p("cable_end")]},
    ),
    "material_known": ({}, None, {"material": None}),
    "tread_material_known": ({}, None, {"material": None}),
    "compliant_material": (
        {"material": "eva_foam"},
        {"material": "steel"},
        {"traits": ["flat_face"], "material": None},
    ),
    "rigid_material": ({"material": "steel"}, {"material": "eva_foam"}, {"material": None}),
    "rating_published": ({"ratings": {"load_total_kg": val(5, "kg")}}, None, {}),
    "impact_standard_or_material_known": (
        {"material": None, "ratings": {"impact_standard": val("EN 1078", None)}},
        None,
        {"material": None},
    ),
    "motor_class_known": ({"traits": ["motor"], "properties": MOTOR}, {}, {"traits": ["motor"]}),
    "spring_type_identified": (
        {"traits": ["spring"], "properties": SPRING},
        {},
        {"traits": ["spring"]},
    ),
    "control_interface_documented": (
        {"properties": {"control_interface": val("uart", None)}},
        None,
        {},
    ),
    "hazard_check": ({}, {"hazards": ["mains_voltage"]}, NO_SHAPE),
}


def test_every_predicate_has_a_case():
    assert set(CASES) == set(PREDICATES)
    # Where a value is merely unpublished the answer is "not evaluated": these can never say no.
    never_fail = {n for n, (_, fail, _) in CASES.items() if fail is None}
    assert never_fail == set(NUMBERS) | {
        "material_known",
        "tread_material_known",
        "rating_published",
        "impact_standard_or_material_known",
        "control_interface_documented",
    }


@pytest.mark.parametrize("name", sorted(CASES))
def test_predicate_states(name):
    for state, given in zip(("pass", "fail", "not_evaluated"), CASES[name], strict=True):
        if given is None:
            continue
        result = PREDICATES[name](features(**given))
        assert result.status == state, (name, state, result)
        assert bool(result.missing) == (state == "not_evaluated")


def claims(data, vocab, policy, transformations=(), mass="not_evaluated"):
    record = ObjectRecord.model_validate(data)
    found = evaluate_object(record, vocab, policy, list(transformations), mass)
    return {(c.role, c.component): c for c in found}


def test_unknown_dimension_is_not_a_pass(wheel_data, vocab, policy):
    assert claims(wheel_data, vocab, policy)["drive_wheel", "wheel"].status == "pass"
    wheel_data["archetype_params"]["outer_diameter_mm"] = {"value": None}
    claim = claims(wheel_data, vocab, policy)["drive_wheel", "wheel"]
    assert (claim.status, claim.allowed_use) == ("not_evaluated", None)


@pytest.mark.parametrize("what", ["dimension", "material", "port"])
def test_inferred_never_rises_above_envelope(wheel_data, vocab, policy, what):
    if what == "dimension":
        wheel_data["archetype_params"]["outer_diameter_mm"]["basis"] = "inferred"
    elif what == "material":
        wheel_data["materials"][0]["basis"] = "inferred"
    else:
        for seat in wheel_data["ports"]:
            seat["basis"] = "inferred"
    claim = claims(wheel_data, vocab, policy)["drive_wheel", "wheel"]
    assert (claim.status, claim.allowed_use) == ("pass", "envelope")


def build_of(wheel_data):
    return Transformation(
        id="tr.fixture",
        object=wheel_data["id"],
        component="wheel",
        role="drive_wheel",
        robot=True,
        built_by="community",
        summary="Fixture.",
        outcome="reported_working",
        evidence="photo",
        source_private=True,
    )


def test_structural_needs_load_and_robot_precedent(wheel_data, vocab, policy):
    key = ("drive_wheel", "wheel")
    wheel_data["ratings"] = {"load_total_kg": val(30, "kg")}
    assert claims(wheel_data, vocab, policy)[key].allowed_use == "light_structural"
    top = claims(wheel_data, vocab, policy, [build_of(wheel_data)])[key]
    assert top.allowed_use == "structural"
    assert top.derated_load["usable_kg"] == 30 / policy.derating
    assert top.derated_load["factor_status"] == "provisional"
    low = claims(wheel_data, vocab, policy, [build_of(wheel_data)], mass="mismatch")[key]
    assert low.allowed_use == "light_structural"
    wheel_data["revision_suspected"] = True
    changed = claims(wheel_data, vocab, policy, [build_of(wheel_data)])[key]
    assert changed.allowed_use == "envelope"


def test_battery_inside_rules_a_component_out(wheel_data, vocab, policy):
    wheel_data["hazards"] = [{"id": "battery_lithium", "component": "core"}]
    found = claims(wheel_data, vocab, policy)
    assert all(c.status != "pass" for (_, part), c in found.items() if part == "wheel")


def test_role_without_port_stays_at_envelope(policy):
    level, reasons, _, _ = gate(features(traits=["driven_wheels"]), {}, [], policy, "match", False)
    assert level == "envelope" and "no mounting port" in reasons[0]


def test_recall_of_known_hacks_is_not_hard_coded(vocab, policy):
    """Doc 06 section 5: the two known answers come out of the predicates alone."""
    records = {r.slug: r for r in map(load_object, object_files())}
    for slug, role in (("ikea_raskog", "chassis_frame"), ("ikea_tertial", "balanced_arm")):
        found = evaluate_object(records[slug], vocab, policy, [])
        assert role in {c.role for c in found if c.status == "pass"}
    for path in (load_vocab().root / "src").rglob("*.py"):
        assert not re.search(r"raskog|tertial", path.read_text(), re.I), path


def test_no_claim_breaks_the_rules_of_levels(vocab, policy):
    builds = load_transformations()
    for path in object_files():
        record = load_object(path)
        for claim in evaluate_object(record, vocab, policy, builds):
            required = [c for c in claim.checks if c.required]
            if claim.status == "pass":
                assert all(c.status == "pass" for c in required)
                assert claim.allowed_use in LEVELS[1:]
                assert claim.level_reasons
            else:
                assert claim.allowed_use is None
