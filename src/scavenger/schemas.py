"""JSON schemas, generated from the models. CI fails if regeneration differs."""

from __future__ import annotations

import json
from pathlib import Path

from scavenger.models import ObjectRecord, RoleClaim, Transformation, Wanted
from scavenger.project import ROOT

SCHEMAS = {
    "object": ObjectRecord,
    "transformation": Transformation,
    "wanted": Wanted,
    "role_claim": RoleClaim,
}


def write(root: Path = ROOT, check: bool = False) -> list[str]:
    """Write the schemas, or with ``check`` return the names that are out of date."""
    stale = []
    folder = root / "schemas"
    folder.mkdir(exist_ok=True)
    for name, model in SCHEMAS.items():
        text = json.dumps(model.model_json_schema(), indent=2, sort_keys=True) + "\n"
        path = folder / f"{name}.schema.json"
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            stale.append(name)
            if not check:
                path.write_text(text, encoding="utf-8")
    return stale
