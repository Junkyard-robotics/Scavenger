"""Parametric geometry, one generator per archetype (PRD 6.2, V10).

A generator asks :class:`Params` for its dimensions. ``need`` raises
:class:`MissingParam` when the record has no value: nothing is guessed. ``draw``
is for detail a source rarely gives (a tread profile, a basket mesh): it falls
back to a drawing proportion and the name is reported as *illustrative*. A port
whose place depends on an illustrative number says so, and the adapter
generator refuses it.
"""

from scavenger.archetypes.base import Geometry, MissingParam, Params, Placed, fit
from scavenger.archetypes.registry import GENERATORS, REFERENCE, generate

__all__ = [
    "GENERATORS",
    "REFERENCE",
    "Geometry",
    "MissingParam",
    "Params",
    "Placed",
    "fit",
    "generate",
]
