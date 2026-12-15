"""Role evaluation and gating (docs 02 and 04).

Imports nothing from ``ingest``, ``build``, the site or the MCP server (S16).
"""

from scavenger.roles.evaluate import LEVELS, evaluate_component, evaluate_object
from scavenger.roles.predicates import PREDICATES, Result

__all__ = ["LEVELS", "PREDICATES", "Result", "evaluate_component", "evaluate_object"]
