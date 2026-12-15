"""The feature tests behind every role.

A predicate takes the features of one component and returns pass, fail or
not_evaluated, with the inputs it used and the inputs it lacked. ``fail`` means
the record says no; ``not_evaluated`` means the record does not say. Nothing a
model wrote can set a status: these functions are the only place it is decided.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import wraps
from typing import Literal

from scavenger.features import RANK, ComponentFeatures, Feature, weakest
from scavenger.models import Port

Status = Literal["pass", "fail", "not_evaluated"]
Category = Literal["shape", "geometry", "interface", "material", "load", "hazard", "other"]

#: Port types something can be fixed to. A flat face counts only where a zone allows work on it.
MOUNT_TYPES = frozenset(
    [
        "bolt_pattern",
        "hole_grid",
        "plate_slotted",
        "tube_round",
        "tube_socket",
        "edge_lip",
        "wire_mesh",
        "thread",
        "shell_rim",
        "strap_slot",
        "strap",
        "prong_mount_3",
        "extrusion_2020_slot",
        "dropout_slot",
        "axle_through",
        "pin_bore",
        "flat_face",
    ]
)
HUB_TYPES = frozenset(["bearing_seat", "axle_through", "shaft_round", "shaft_d", "bolt_pattern"])


@dataclass(frozen=True)
class Result:
    status: Status
    inputs: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    category: Category = "other"
    basis: str | None = None


Predicate = Callable[[ComponentFeatures], Result]
PREDICATES: dict[str, Predicate] = {}


def predicate(fn: Predicate) -> Predicate:
    """Register a predicate. Without an archetype nobody has looked at the shape, the
    ports or the hazards yet, so their absence is a gap in the record, not a no."""

    @wraps(fn)
    def check(f: ComponentFeatures) -> Result:
        result = fn(f)
        assumed = result.status == "fail" or fn.__name__ == "hazard_check"
        if not f.shape_known and assumed and not (f.hazards and result.category == "hazard"):
            return Result("not_evaluated", (), ("archetype",), result.category)
        return result

    PREDICATES[fn.__name__] = check
    return check


def _trait(name: str, *traits: str) -> None:
    def check(f: ComponentFeatures) -> Result:
        ok = all(t in f.traits for t in traits)
        return Result("pass" if ok else "fail", ("archetype",), (), "shape")

    check.__name__ = name
    predicate(check)


def _known(name: str, *numbers: str) -> None:
    def check(f: ComponentFeatures) -> Result:
        return _numbers(f, *numbers)

    check.__name__ = name
    predicate(check)


def _numbers(f: ComponentFeatures, *names: str) -> Result:
    found: list[Feature] = [f.number(n) for n in names]
    missing = tuple(m for x in found for m in x.missing)
    if missing:
        return Result("not_evaluated", (), missing, "geometry")
    return Result(
        "pass",
        tuple(dict.fromkeys(i for x in found for i in x.inputs)),
        (),
        "geometry",
        weakest([x.basis for x in found if x.basis]),
    )


def _ports(ports: list[Port], at_least: int = 1) -> Result:
    count = sum(p.count or 1 for p in ports)
    if count < at_least:
        return Result("fail", (), (), "interface")
    return Result(
        "pass",
        tuple(f"ports.{p.name}" for p in ports),
        (),
        "interface",
        weakest([p.basis for p in ports]),
    )


def usable_mounts(f: ComponentFeatures, component: str | None = None) -> list[Port]:
    ports = f.ports if component is None else f.ports_by_part.get(component, [])
    worked = {c for c, _ in f.zones}
    return [
        p
        for p in ports
        if p.type in MOUNT_TYPES and (p.type != "flat_face" or p.component in worked)
    ]


def _material(f: ComponentFeatures, components: list[str]) -> Result:
    known = [(c, *f.materials[c]) for c in components if f.materials.get(c, (None,))[0]]
    if not known:
        return Result("not_evaluated", (), tuple(f"materials.{c}" for c in components), "material")
    return Result(
        "pass",
        tuple(f"materials.{c}" for c, _, _ in known),
        (),
        "material",
        weakest([b for _, _, b in known if b]),
    )


def _property(f: ComponentFeatures, name: str, category: Category = "other") -> Result:
    value = f.properties.get(name)
    if value is None or value.value is None:
        return Result("not_evaluated", (), (f"properties.{name}",), category)
    return Result("pass", (f"properties.{name}",), (), category, value.basis)


# Shape and mechanism: facts of the archetype.
_trait("rotational_symmetry", "rotational_symmetry")
_trait("rolling_tread", "tread")
_trait("inner_race_and_outer_race", "bearing_races")
_trait("two_coaxial_rings", "coaxial_rings")
_trait("sliding_axis", "sliding_axis")
_trait("single_rotation_axis", "revolute_axis")
_trait("pivot_axis", "revolute_axis")
_trait("clamp_present", "clamp")
_trait("closed_linkage", "closed_linkage")
_trait("spring_present", "spring")
_trait("chain_and_sprocket", "chain_and_sprocket")
_trait("sheathed_cable", "sheathed_cable")
_trait("motor_and_reduction", "motor", "reduction")
_trait("guide_drive_and_motor", "guide", "belt", "motor")
_trait("two_driven_wheels", "driven_wheels")
_trait("constant_section", "constant_section")
_trait("upright_member", "upright_member")
_trait("hole_grid_present", "hole_grid")
_trait("thin_walled", "thin_wall")
_trait("curved_shell", "curved_shell")
_trait("hollow_revolved", "hollow_revolved")
_trait("closed_box", "closed_box")
_trait("opening_identified", "opening")

# Dimensions.
_known("diameter_known", "diameter")
_known("depth_known", "depth")
_known("length_known", "length")
_known("thickness_known", "thickness")
_known("travel_known", "travel")
_known("stroke_known", "stroke")
_known("chain_pitch_known", "chain_pitch")
_known("sprocket_teeth_known", "teeth")
_known("cable_diameters_known", "cable_d", "housing_d")
_known("bearing_diameters_known", "bearing_bore", "bearing_od")
_known("footprint_known", "footprint_l", "footprint_w")
_known("hole_pitch_and_size_known", "hole_pitch_x", "hole_pitch_y", "hole_w")
_known("grid_extent_known", "face_l", "face_w")
_known("interior_dimensions_known", "interior_l", "interior_w", "interior_h")
_known("interior_volume_known", "interior_volume_l")


@predicate
def closed_frame_or_shell(f: ComponentFeatures) -> Result:
    ok = bool(f.traits & {"closed_frame", "closed_shell"})
    return Result("pass" if ok else "fail", ("archetype",), (), "shape")


@predicate
def flat_face_size_known(f: ComponentFeatures) -> Result:
    if "flat_face" not in f.traits:
        return Result("fail", ("archetype",), (), "shape")
    return _numbers(f, "face_l", "face_w")


@predicate
def contact_area_known(f: ComponentFeatures) -> Result:
    return _numbers(f, "face_area_cm2")


@predicate
def section_known(f: ComponentFeatures) -> Result:
    if "constant_section" not in f.traits:
        return Result("fail", ("archetype",), (), "shape")
    names = [n for n in ("section_od", "section_wall") if n in f.numbers]
    return _numbers(f, *(names or ["section_od"]))


@predicate
def swivel_axis_offset(f: ComponentFeatures) -> Result:
    if "swivel" not in f.traits:
        return Result("fail", ("archetype",), (), "shape")
    offset = f.number("swivel_offset")
    if offset.low is not None:
        status = "pass" if offset.low > 0 else "fail"
        return Result(status, offset.inputs, (), "geometry", offset.basis)
    # The maker calling it a swivel caster states the offset without giving its size.
    stated = _property(f, "swivel_stated", "geometry")
    return (
        stated if stated.status == "pass" else Result("not_evaluated", (), offset.missing, "shape")
    )


# Ports.
@predicate
def hub_port_present(f: ComponentFeatures) -> Result:
    return _ports([p for p in f.ports if p.type in HUB_TYPES])


@predicate
def bearing_or_bore_port_present(f: ComponentFeatures) -> Result:
    return _ports([p for p in f.ports if p.type in {"bearing_seat", "axle_through"}])


@predicate
def axle_port_present(f: ComponentFeatures) -> Result:
    return _ports([p for p in f.ports if p.type in {"shaft_round", "shaft_d", "axle_through"}])


@predicate
def output_port_present(f: ComponentFeatures) -> Result:
    wanted = {"shaft_round", "shaft_d", "thread"}
    outputs = [p for p in f.ports if p.type in wanted and p.name.startswith("output")]
    # One good output is enough, so the best documented one speaks for the part.
    return _ports(sorted(outputs, key=lambda p: RANK.index(p.basis))[:1])


@predicate
def mount_port_present(f: ComponentFeatures) -> Result:
    return _ports(usable_mounts(f))


@predicate
def three_mount_ports(f: ComponentFeatures) -> Result:
    return _ports(usable_mounts(f), at_least=3)


@predicate
def mount_ports_on_both_members(f: ComponentFeatures) -> Result:
    members = {
        side: [c for c, t in f.part_traits.items() if side in t]
        for side in ("member_a", "member_b")
    }
    if not all(members.values()):
        return Result("fail", ("archetype",), (), "interface")
    sides = [[p for c in cs for p in usable_mounts(f, c)] for cs in members.values()]
    if not all(sides):
        return Result("fail", (), (), "interface")
    return _ports([p for side in sides for p in side], at_least=2)


@predicate
def base_mount_port(f: ComponentFeatures) -> Result:
    return _ports([p for p in usable_mounts(f) if "base" in p.name])


@predicate
def top_mount_port(f: ComponentFeatures) -> Result:
    return _ports([p for p in usable_mounts(f) if "top" in p.name])


@predicate
def cable_ends_identified(f: ComponentFeatures) -> Result:
    ends = [p for p in f.ports if p.type == "cable_end"]
    if not ends:
        return Result("fail", (), (), "interface")
    if not any(p.params.get("nipple_type") and p.params["nipple_type"].value for p in ends):
        missing = tuple(f"ports.{p.name}.nipple_type" for p in ends)
        return Result("not_evaluated", (), missing, "interface")
    return _ports(ends)


# Materials.
@predicate
def material_known(f: ComponentFeatures) -> Result:
    own = [f.component] if f.materials[f.component][0] else list(f.materials)
    return _material(f, own)


@predicate
def tread_material_known(f: ComponentFeatures) -> Result:
    tread = [c for c, t in f.part_traits.items() if "tread_layer" in t]
    return _material(f, tread or [f.component])


@predicate
def compliant_material(f: ComponentFeatures) -> Result:
    own = _material(f, [f.component])
    if own.status != "pass":
        # Only a pad-like part can be a cushion; for the rest an unknown material is a no.
        return own if "flat_face" in f.traits else Result("fail", ("archetype",), (), "material")
    material = f.materials[f.component][0]
    soft = f.material_class.get(material or "", {}).get("compliant", False)
    return Result("pass" if soft else "fail", own.inputs, (), "material", own.basis)


@predicate
def rigid_material(f: ComponentFeatures) -> Result:
    own = material_known(f)
    if own.status != "pass":
        return own
    soft = any(
        f.material_class.get(f.materials[i.removeprefix("materials.")][0], {}).get("compliant")
        for i in own.inputs
    )
    return Result("fail" if soft else "pass", own.inputs, (), "material", own.basis)


# Ratings, motors, springs, interfaces, hazards.
@predicate
def rating_published(f: ComponentFeatures) -> Result:
    loads = {k: v for k, v in f.ratings.items() if k.startswith("load") and v.value is not None}
    if not loads:
        return Result("not_evaluated", (), ("ratings.load",), "load")
    basis = weakest([v.basis for v in loads.values() if v.basis])
    return Result("pass", tuple(f"ratings.{k}" for k in sorted(loads)), (), "load", basis)


@predicate
def impact_standard_or_material_known(f: ComponentFeatures) -> Result:
    standard = f.ratings.get("impact_standard")
    if standard and standard.value is not None:
        return Result("pass", ("ratings.impact_standard",), (), "other", standard.basis)
    return material_known(f)


@predicate
def motor_class_known(f: ComponentFeatures) -> Result:
    if "motor" not in f.traits:
        return Result("fail", ("archetype",), (), "shape")
    return _property(f, "motor_class")


@predicate
def spring_type_identified(f: ComponentFeatures) -> Result:
    if "spring" not in f.traits:
        return Result("fail", ("archetype",), (), "shape")
    return _property(f, "spring_type")


@predicate
def control_interface_documented(f: ComponentFeatures) -> Result:
    return _property(f, "control_interface")


@predicate
def hazard_check(f: ComponentFeatures) -> Result:
    """Nothing in this component may be a battery, mains or pressurised part."""
    blocked = {"battery_lithium", "mains_voltage", "pressurised"} & set(f.hazards)
    return Result("fail" if blocked else "pass", ("hazards",), (), "hazard")
