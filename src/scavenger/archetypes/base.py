"""What generators take and return."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from scavenger.models import ObjectRecord, Value

Vec = tuple[float, float, float]


class MissingParam(ValueError):
    def __init__(self, names: list[str]):
        super().__init__(f"missing: {', '.join(names)}")
        self.names = names


@dataclass(frozen=True)
class Placed:
    """Frame of a port. ``depends`` lists the parameters its origin relies on."""

    origin: Vec
    z: Vec
    x: Vec
    depends: tuple[str, ...] = ()


@dataclass
class Geometry:
    """Solids by archetype component, port frames, and how the parts move apart."""

    solids: dict[str, Any]
    ports: dict[str, Placed] = field(default_factory=dict)
    explode: dict[str, Vec] = field(default_factory=dict)
    illustrative: list[str] = field(default_factory=list)
    #: Axes whose overall size is only a drawing proportion.
    drawn_axes: str = ""


class Params:
    """Dimensions of one instance, remembering which ones were only drawn."""

    def __init__(self, values: dict[str, float | None]):
        self.values = values
        self.illustrative: list[str] = []

    def need(self, *names: str) -> list[float]:
        missing = [n for n in names if self.values.get(n) is None]
        if missing:
            raise MissingParam(missing)
        found = [float(self.values[n]) for n in names]
        if any(v <= 0 for v in found):
            raise ValueError(f"dimensions must be positive: {dict(zip(names, found, strict=True))}")
        return found

    def draw(self, name: str, proportion: float) -> float:
        value = self.values.get(name)
        if value is None:
            self.illustrative.append(name)
            return float(proportion)
        return float(value)

    def only_drawn(self, what: str) -> None:
        """Name a shape detail that no parameter covers."""
        self.illustrative.append(what)


def midpoint(value: Value | None) -> float | None:
    """The drawn instance of a range is its middle; the record keeps the range."""
    if value is None or value.low is None:
        return None
    return (value.low + value.high) / 2


def fit(record: ObjectRecord) -> Params:
    return Params({name: midpoint(v) for name, v in record.archetype_params.items()})
