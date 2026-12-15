"""Records as authored in YAML. Blocks the build computes are added in ``dist/``
and have no place here, so a computed field can never be typed in by hand."""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Basis = Literal["manufacturer", "standard", "computed", "precedent", "inferred"]
BASES: tuple[str, ...] = ("manufacturer", "standard", "computed", "precedent", "inferred")
OBJECT_ID = r"^obj\.[a-z]+\.[a-z0-9_]+$"
ObjectId = Annotated[str, StringConstraints(pattern=OBJECT_ID)]
Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]+$")]
Family = Literal[
    "wheel",
    "bearing",
    "joint",
    "linkage",
    "transmission",
    "motor",
    "structure",
    "shell",
    "enclosure",
    "soft",
]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Source(Model):
    """Where a value was read. ``location`` may hold the original string."""

    url: Annotated[str, StringConstraints(pattern=r"^https?://")]
    title: str
    kind: Literal[
        "product_page", "manual", "datasheet", "standard", "paper", "repository", "contributor"
    ]
    retrieved: dt.date
    location: str | None = None


class AlternateValue(Model):
    """A disagreeing value kept beside the one the checks use (doc 04 section 4)."""

    value: float | list[float] | str
    unit: str | None = None
    basis: Basis
    source: Source


class Value(Model):
    """A measurable value with its evidence. Unknown is null, never 0 or ''."""

    value: float | Annotated[list[float], Field(min_length=2, max_length=2)] | str | None = None
    unit: str | None = None
    basis: Basis | None = None
    source: Source | None = None
    second_source: Source | None = None
    tolerance: float | None = None
    condition: str | None = None
    conflicts: list[AlternateValue] = Field(default_factory=list)
    note: str | None = None

    @model_validator(mode="after")
    def _evidence(self) -> Value:
        if self.value is None:
            if self.basis or self.source:
                raise ValueError("a null value has no basis and no source")
            return self
        if self.value == "":
            raise ValueError("unknown is null, not an empty string")
        if self.basis is None:
            raise ValueError("S1: a non-null value needs a basis")
        if self.basis != "computed" and self.source is None:
            raise ValueError(f"S1: basis '{self.basis}' needs a source")
        if isinstance(self.value, list) and self.value[0] > self.value[1]:
            raise ValueError("a range is [min, max]")
        return self

    @property
    def low(self) -> float | None:
        v = self.value
        return v[0] if isinstance(v, list) else v if isinstance(v, int | float) else None

    @property
    def high(self) -> float | None:
        v = self.value
        return v[1] if isinstance(v, list) else v if isinstance(v, int | float) else None


class Frame(Model):
    """Where a port sits: z points out of the object, x fixes the rotation.

    ``origin_mm`` stays null until the archetype is built; the build then fills it.
    """

    at: str = Field(description="The place in words, e.g. 'centre of the left bearing seat'.")
    origin_mm: Annotated[list[float], Field(min_length=3, max_length=3)] | None = None
    z_axis: Annotated[list[float], Field(min_length=3, max_length=3)]
    x_axis: Annotated[list[float], Field(min_length=3, max_length=3)]

    @model_validator(mode="after")
    def _axes(self) -> Frame:
        z, x = self.z_axis, self.x_axis
        if abs(sum(a * a for a in z) - 1) > 1e-6 or abs(sum(a * a for a in x) - 1) > 1e-6:
            raise ValueError("z_axis and x_axis are unit vectors")
        if abs(sum(a * b for a, b in zip(z, x, strict=True))) > 1e-6:
            raise ValueError("z_axis and x_axis are perpendicular")
        return self


class Port(Model):
    name: Slug
    component: Slug
    type: str
    gender: Literal["male", "female", "neutral"]
    params: dict[str, Value] = Field(default_factory=dict)
    frame: Frame
    count: int | None = Field(default=1, ge=1)
    basis: Basis
    source: Source | None = None
    access: Literal["open", "after_disassembly"] = "open"
    origin: Literal["native", "made"] = "native"
    requires_operation: Literal["drill", "cut", "clamp", "glue", "tap"] | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _evidence(self) -> Port:
        if self.basis != "computed" and self.source is None:
            raise ValueError(f"S1: port '{self.name}' has basis '{self.basis}' and no source")
        if (self.origin == "made") != (self.requires_operation is not None):
            raise ValueError("a made port, and only a made port, names its operation")
        return self


class Component(Model):
    id: Slug
    name: str
    part: Slug | None = Field(
        default=None, description="Component of the archetype this is; defaults to the id."
    )
    separable: Literal["yes", "with_tools", "destructive", "no"]
    count: int | None = Field(default=1, ge=1)
    mass_g: Value = Field(default_factory=Value)
    note: str | None = None


class MaterialUse(Model):
    component: Slug
    material: str | None = Field(description="Id from vocab/materials.yaml, null when unknown.")
    basis: Basis | None = None
    source: Source | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _evidence(self) -> MaterialUse:
        if self.material and not self.basis:
            raise ValueError("S1: a material needs a basis")
        if self.basis and self.basis != "computed" and not self.source:
            raise ValueError("S1: a material needs a source")
        return self


class Zone(Model):
    """A place where the object may, or must not, be modified."""

    component: Slug
    operation: Literal["drill", "cut", "clamp", "glue", "tap"]
    region: str
    allowed: Literal["yes", "no", "unknown"]
    basis: Basis
    source: Source | None = None
    note: str | None = None


class HazardTag(Model):
    id: str
    component: Slug
    note: str | None = None


class Link(Model):
    """Link to a record of the Junkyard library; null id means it does not resolve yet."""

    id: str
    note: str | None = None


class Availability(Model):
    status: Literal["current", "discontinued", "unknown"] = "unknown"
    checked: dt.date | None = None
    note: str | None = None


class ObjectRecord(Model):
    id: ObjectId
    schema_version: Literal["1.0.0"] = "1.0.0"
    kind: Literal["sku", "standard_part", "class"]
    name: str
    family: Family
    summary: str = Field(max_length=200)
    aliases: list[str] = Field(default_factory=list)
    former_ids: list[ObjectId] = Field(default_factory=list)
    brand: str | None = None
    sku: str | None = None
    gtin: str | None = None
    revision: str | None = None
    revision_cues: list[str] = Field(default_factory=list)
    revision_suspected: bool = False
    regions: list[str] = Field(default_factory=list)
    passport_id: None = None
    availability: Availability = Field(default_factory=Availability)
    price: Value = Field(default_factory=Value)
    price_band: Literal["under_10", "10_to_30", "30_to_100", "over_100"] | None = None
    updated_at: dt.date
    review_status: Literal["draft", "reviewed", "rejected"] = "draft"

    archetype: Slug | None = None
    archetype_params: dict[str, Value] = Field(default_factory=dict)
    envelope_mm: dict[Literal["x", "y", "z"], Value] = Field(default_factory=dict)
    mesh_ref: None = None

    mass_g: Value = Field(default_factory=Value)
    materials: list[MaterialUse] = Field(default_factory=list)
    ratings: dict[str, Value] = Field(default_factory=dict)
    properties: dict[str, Value] = Field(
        default_factory=dict, description="Other sourced facts a role check may need."
    )

    components: list[Component] = Field(min_length=1)
    ports: list[Port] = Field(default_factory=list)
    modifiable_zones: list[Zone] = Field(default_factory=list)
    hazards: list[HazardTag] = Field(default_factory=list)

    realizes: list[str] = Field(default_factory=list)
    same_as: str | None = None
    alternatives: list[ObjectId] = Field(default_factory=list)
    missing: list[str] = Field(
        default_factory=list, description="Values looked for and not found, in words."
    )

    @property
    def slug(self) -> str:
        return self.id.split(".")[2]

    def component(self, cid: str) -> Component | None:
        return next((c for c in self.components if c.id == cid), None)

    def port(self, name: str) -> Port | None:
        return next((p for p in self.ports if p.name == name), None)

    @model_validator(mode="after")
    def _structure(self) -> ObjectRecord:
        if self.id.split(".")[1] != self.family:
            raise ValueError("the id carries the family")
        ids = [c.id for c in self.components]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate component id")
        names = [p.name for p in self.ports]
        if len(set(names)) != len(names):
            raise ValueError("duplicate port name")
        for what, items in (
            ("port", self.ports),
            ("zone", self.modifiable_zones),
            ("hazard", self.hazards),
            ("material", self.materials),
        ):
            for item in items:
                if item.component not in ids:
                    raise ValueError(f"S4: {what} on unknown component '{item.component}'")
        if self.kind == "class":
            self._ranges_only()
        return self

    def _ranges_only(self) -> None:
        """S3 and V6: a class has no single instance, so no single-number geometry."""
        geometry = {f"archetype_params.{k}": v for k, v in self.archetype_params.items()}
        geometry |= {f"envelope_mm.{k}": v for k, v in self.envelope_mm.items()}
        for port in self.ports:
            if port.origin == "made":
                raise ValueError(f"V6: made port '{port.name}' on a class object")
            # An interface fixed by a standard is the same on every instance.
            geometry |= {
                f"ports.{port.name}.{k}": v
                for k, v in port.params.items()
                if v.basis != "standard" and v.unit == "mm"
            }
        for where, value in geometry.items():
            if isinstance(value.value, int | float) and value.unit != "count":
                raise ValueError(f"S3: {where} is a single number on a class object")


class Joint(Model):
    port_a: str
    port_b: str
    method: str


class Transformation(Model):
    """Evidence that someone built it. It is not a test result."""

    id: Annotated[str, StringConstraints(pattern=r"^tr\.[a-z0-9_]+$")]
    schema_version: Literal["1.0.0"] = "1.0.0"
    object: ObjectId
    component: Slug
    role: str
    robot: bool = Field(description="True when the build is a robot or a robot subsystem.")
    built_by: Literal["project", "community", "literature"]
    summary: str
    joints: list[Joint] = Field(default_factory=list)
    added_parts: list[str] = Field(default_factory=list)
    operations: list[str] = Field(default_factory=list)
    outcome: Literal["reported_working", "reported_failed", "unknown"]
    evidence: Literal["photo", "video", "paper", "repo", "none"]
    source: Source | None = None
    source_private: bool = Field(
        default=False,
        description="The build was found on a discovery site; its link is kept privately (S10).",
    )
    rights: str = "Link and own description only; no third-party media stored."

    @model_validator(mode="after")
    def _linked(self) -> Transformation:
        if (self.source is None) != self.source_private:
            raise ValueError("give a public source, or mark the source as private")
        return self


class Wanted(Model):
    id: Annotated[str, StringConstraints(pattern=r"^wanted\.[a-z0-9_]+$")]
    schema_version: Literal["1.0.0"] = "1.0.0"
    kind: Literal["archetype", "port_type", "adapter_pair", "library_link", "role", "query"]
    subject: str
    why: str
    objects: list[ObjectId] = Field(default_factory=list)
    logged: dt.date


class Check(Model):
    predicate: str
    status: Literal["pass", "fail", "not_evaluated"]
    required: bool = True
    inputs: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


class RoleClaim(Model):
    """Written by the build only."""

    role: str
    component: str
    status: Literal["pass", "fail", "not_evaluated"]
    checks: list[Check]
    allowed_use: Literal["envelope", "light_structural", "structural", "not_allowed"] | None
    level_reasons: list[str]
    conditions: list[str]
    derated_load: dict | None = None
    needs_adapter: list[dict]
    precedents: list[str]
    unknowns: list[str]
