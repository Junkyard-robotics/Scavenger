"""Where things are, and reading YAML."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property, lru_cache
from pathlib import Path
from typing import Any

import yaml

from scavenger.models import ObjectRecord, Transformation, Wanted

ROOT = Path(__file__).resolve().parents[2]


def read_yaml(path: Path) -> Any:
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return yaml.load(path.read_text(encoding="utf-8"), Loader=loader)


@dataclass(frozen=True)
class Policy:
    """Constants of config/policy.yaml. No default here: a missing file is an error (S14)."""

    derating: float
    mass_tolerance: float
    envelope_tolerance: float
    regions: tuple[str, ...]


@lru_cache(maxsize=8)
def load_policy(root: Path = ROOT) -> Policy:
    data = read_yaml(root / "config" / "policy.yaml")
    return Policy(
        derating=float(data["dynamic_derating_factor"]["value"]),
        mass_tolerance=float(data["mass_tolerance_fraction"]["value"]),
        envelope_tolerance=float(data["envelope_tolerance_fraction"]["value"]),
        regions=tuple(data["regions"]),
    )


class Vocab:
    """The vocabularies, indexed by id."""

    def __init__(self, root: Path = ROOT):
        self.root = root

    def _index(self, name: str, key: str = "id") -> dict[str, dict]:
        items = read_yaml(self.root / "vocab" / f"{name}.yaml")[name]
        out = {item[key]: item for item in items}
        if len(out) != len(items):
            raise ValueError(f"duplicate {key} in vocab/{name}.yaml")
        return out

    @cached_property
    def roles(self) -> dict[str, dict]:
        return self._index("roles")

    @cached_property
    def ports(self) -> dict[str, dict]:
        return self._index("ports", "type")

    @cached_property
    def archetypes(self) -> dict[str, dict]:
        return self._index("archetypes")

    @cached_property
    def materials(self) -> dict[str, dict]:
        return self._index("materials")

    @cached_property
    def hazards(self) -> dict[str, dict]:
        return self._index("hazards")

    @cached_property
    def library(self) -> dict:
        return read_yaml(self.root / "vocab" / "junkyard_library.yaml")


@lru_cache(maxsize=8)
def load_vocab(root: Path = ROOT) -> Vocab:
    return Vocab(root)


def object_files(root: Path = ROOT) -> list[Path]:
    return sorted((root / "objects").glob("*/*/object.yaml"))


def load_object(path: Path) -> ObjectRecord:
    return ObjectRecord.model_validate(read_yaml(path))


def load_transformations(root: Path = ROOT) -> list[Transformation]:
    files = sorted((root / "transformations").glob("*.yaml"))
    return [Transformation.model_validate(read_yaml(f)) for f in files]


def load_wanted(root: Path = ROOT) -> list[Wanted]:
    return [Wanted.model_validate(read_yaml(f)) for f in sorted((root / "wanted").glob("*.yaml"))]
