"""From predicates to a role claim, and from its evidence to an allowed-use level."""

from __future__ import annotations

from scavenger.features import RANK, ComponentFeatures, compute_features, weakest
from scavenger.models import ObjectRecord, RoleClaim, Transformation
from scavenger.models.record import Check
from scavenger.project import Policy, Vocab
from scavenger.roles.predicates import PREDICATES, Result, usable_mounts

#: Weakest first.
LEVELS = ("not_allowed", "envelope", "light_structural", "structural")
EXCLUDED_HAZARDS = frozenset({"battery_lithium", "mains_voltage", "pressurised"})


def _at_least(basis: str | None, floor: str) -> bool:
    return basis is not None and RANK.index(basis) <= RANK.index(floor)


def _lower(level: str, steps: int = 1) -> str:
    return LEVELS[max(1, LEVELS.index(level) - steps)]


def status_of(results: dict[str, Result]) -> str:
    states = [r.status for r in results.values()]
    if "fail" in states:
        return "fail"
    return "not_evaluated" if "not_evaluated" in states else "pass"


def gate(
    features: ComponentFeatures,
    results: dict[str, Result],
    precedents: list[Transformation],
    policy: Policy,
    mass_check: str,
    revision_suspected: bool,
) -> tuple[str, list[str], list[str], dict | None]:
    """Allowed-use level of a passing claim: (level, reasons, conditions, derated load)."""
    reasons: list[str] = []
    dims = [r for r in results.values() if r.category in {"geometry", "interface"} and r.basis]
    geometry = weakest([r.basis for r in dims if r.basis])
    if geometry is None:
        # The role rests on the mechanism alone: judge the ports it would be mounted by.
        geometry = weakest([p.basis for p in usable_mounts(features)])
    material_result = next((r for r in results.values() if r.category == "material"), None)
    if material_result is None:
        material_result = PREDICATES["material_known"](features)
    material = material_result.basis
    used_ports = {i.removeprefix("ports.") for r in results.values() for i in r.inputs}
    open_dims = sorted(
        p.name
        for p in features.ports
        if p.name in used_ports and p.params and any(v.value is None for v in p.params.values())
    )

    level = "structural"
    if geometry is None:
        level = "envelope"
        reasons.append("The record has no mounting port to judge the role by.")
    elif not _at_least(geometry, "precedent"):
        level = "envelope"
        reasons.append("A dimension or interface it relies on is estimated or has no source.")
    if not _at_least(material, "standard"):
        level = "envelope"
        reasons.append("The material is not stated by the maker or a standard.")
    if level == "structural":
        load = PREDICATES["rating_published"](features)
        blockers = []
        if not _at_least(geometry, "standard"):
            blockers.append("a dimension or interface comes from a precedent only")
        if load.status != "pass" or not _at_least(load.basis, "standard"):
            blockers.append("no load rating is published")
        if not any(t.robot and t.outcome == "reported_working" for t in precedents):
            blockers.append("no robot build using it this way is recorded")
        if open_dims:
            blockers.append("mounting dimensions are unknown: " + ", ".join(open_dims))
        if features.kind == "class":
            blockers.append("the record describes a class, not your unit")
        if blockers:
            level = "light_structural"
            reasons.append("Not structural: " + "; ".join(blockers) + ".")
    if mass_check == "mismatch" and level != "envelope":
        level = _lower(level)
        reasons.append("The computed mass does not match the published mass: one level lower.")
    if revision_suspected:
        level = "envelope"
        reasons.append("The product page changed since it was read: envelope until reviewed.")
    if not reasons:
        reasons.append("Dimensions, material and load rating are published; robot builds exist.")

    conditions: list[str] = []
    if level == "light_structural":
        conditions.append("State the mass it will carry; keep to low speed.")
    if features.kind == "class" and level != "envelope":
        conditions.append("Measure your own unit first: the values are ranges for the class.")
    derated = None
    if level == "structural":
        rated = min(
            (k for k, v in features.ratings.items() if k.startswith("load_") and v.low is not None),
            key=lambda k: (k != "load_total_kg", features.ratings[k].low),
        )
        value = features.ratings[rated]
        derated = {
            "rating": rated,
            "published_kg": value.low,
            "condition": value.condition,
            "factor": policy.derating,
            "factor_status": "provisional",
            "usable_kg": round(value.low / policy.derating, 3),
        }
        conditions.append("Stay under the derated load, with its factor shown.")
    return level, reasons, conditions, derated


def evaluate_component(
    role: dict,
    record: ObjectRecord,
    features: ComponentFeatures,
    precedents: list[Transformation],
    policy: Policy,
    mass_check: str = "not_evaluated",
) -> RoleClaim:
    required = {p: PREDICATES[p](features) for p in role["required"]}
    supporting = {p: PREDICATES[p](features) for p in role["supporting"]}
    status = status_of(required)
    if status == "pass" and EXCLUDED_HAZARDS & set(features.hazards):
        status = "fail"  # doc 04 section 5: never proposed, whatever the evidence
    mine = [
        t
        for t in precedents
        if t.object == record.id and t.role == role["id"] and t.component in features.part_traits
    ]
    level, reasons, conditions, derated = None, [], [], None
    if status == "pass":
        level, reasons, conditions, derated = gate(
            features, required, mine, policy, mass_check, record.revision_suspected
        )
    unknowns = [m for r in supporting.values() if r.status == "not_evaluated" for m in r.missing]
    unknowns += [f"{p}: missing {', '.join(r.missing)}" for p, r in required.items() if r.missing]
    unknowns += role["unknowns"]
    target = role["robot_port"]
    ports = usable_mounts(features) or features.ports
    names = {i.removeprefix("ports.") for r in required.values() for i in r.inputs}
    chosen = [p for p in features.ports if p.name in names] or ports
    adapters = [
        {"from": p.name, "from_type": p.type, "to_type": target}
        for p in chosen
        if p.type != target and p.access == "open"
    ]
    if status == "pass":
        types = {p.type for p in chosen}
        conditions += [t for kind, t in role.get("port_conditions", {}).items() if types == {kind}]
    checks = [
        Check(
            predicate=name,
            status=r.status,
            required=is_required,
            inputs=list(r.inputs),
            missing=list(r.missing),
        )
        for group, is_required in ((required, True), (supporting, False))
        for name, r in group.items()
    ]
    return RoleClaim(
        role=role["id"],
        component=features.component,
        status=status,
        checks=checks,
        allowed_use=level,
        level_reasons=reasons,
        conditions=conditions,
        derated_load=derated,
        needs_adapter=adapters,
        precedents=[t.id for t in mine],
        unknowns=list(dict.fromkeys(unknowns)),
    )


def _worth_keeping(claim: RoleClaim, features: ComponentFeatures) -> bool:
    """Keep passes, open questions and near misses; drop roles the shape rules out."""
    if claim.status == "pass":
        return True
    shape_failed = any(
        c.required and c.status == "fail" and PREDICATES[c.predicate](features).category == "shape"
        for c in claim.checks
    )
    if shape_failed:
        return False
    # At least one shape fact must speak for the role, or every unknown would be a candidate.
    # (A swivel whose offset is unpublished is still a swivel: its open question is a shape fact.)
    return any(
        c.required
        and PREDICATES[c.predicate](features).category in {"shape", "material"}
        and (c.status == "pass" or c.predicate == "swivel_axis_offset")
        for c in claim.checks
    )


def evaluate_object(
    record: ObjectRecord,
    vocab: Vocab,
    policy: Policy,
    transformations: list[Transformation],
    mass_check: str = "not_evaluated",
) -> list[RoleClaim]:
    """Every role against every component; nothing about the object is special-cased."""
    claims = []
    for features in compute_features(record, vocab).values():
        for role in vocab.roles.values():
            claim = evaluate_component(role, record, features, transformations, policy, mass_check)
            if _worth_keeping(claim, features):
                claims.append(claim)
    order = {"pass": 0, "not_evaluated": 1, "fail": 2}
    claims.sort(
        key=lambda c: (
            order[c.status],
            -LEVELS.index(c.allowed_use or "not_allowed"),
            c.role,
            c.component,
        )
    )
    return claims
