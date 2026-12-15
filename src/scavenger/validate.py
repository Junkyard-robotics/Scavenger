"""Checks a record must pass before it may enter ``dist/``.

Shape and evidence rules (S1, S3, S4, V6) live in the models. This module adds
what needs the vocabularies, the rest of the repository or the file tree.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from scavenger.models import ObjectRecord, Transformation, Wanted
from scavenger.project import (
    ROOT,
    Vocab,
    load_object,
    load_transformations,
    load_vocab,
    load_wanted,
    object_files,
)
from scavenger.wording import banned_words

README_WORDS = (100, 200)
OBJECT_FILES = {"object.yaml", "README.md"}
PRIVATE_PATH = re.compile(r"\bresearch/(scavenger|inventory|drafts)\b")
#: The specification names the private repository's paths; these files define the check itself.
LEAK_EXEMPT = ("docs/spec/", "src/scavenger/validate.py", "tests/")
TEXT_SUFFIXES = {".py", ".md", ".yaml", ".yml", ".json", ".toml", ".astro", ".js", ".mjs", ".css"}


@dataclass(frozen=True)
class Problem:
    where: str
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.where}: [{self.rule}] {self.message}"


def check_record(record: ObjectRecord, vocab: Vocab) -> list[Problem]:
    out: list[Problem] = []

    def bad(rule: str, message: str) -> None:
        out.append(Problem(record.id, rule, message))

    archetype = vocab.archetypes.get(record.archetype or "")
    if record.archetype and archetype is None:
        bad("vocab", f"unknown archetype '{record.archetype}'")
    if archetype:
        for name in record.archetype_params.keys() - archetype["params"].keys():
            bad("vocab", f"'{name}' is not a parameter of archetype {record.archetype}")
        for component in record.components:
            if component.part and component.part not in archetype["components"]:
                bad("vocab", f"'{component.part}' is not a part of archetype {record.archetype}")
        for component in record.components:
            traits = (
                archetype["components"].get(component.part or component.id, {}).get("traits", [])
            )
            for zone in record.modifiable_zones:
                if (
                    zone.component == component.id
                    and "impact_shell" in traits
                    and zone.operation in {"drill", "cut"}
                    and zone.allowed != "no"
                ):
                    bad("doc04.5", f"drilling or cutting impact shell '{component.id}'")
    for use in record.materials:
        if use.material and use.material not in vocab.materials:
            bad("vocab", f"unknown material '{use.material}'")
    blocked = {
        h.component
        for h in record.hazards
        if vocab.hazards.get(h.id, {}).get("blocks_opening", False)
    }
    for hazard in record.hazards:
        if hazard.id not in vocab.hazards:
            bad("vocab", f"unknown hazard '{hazard.id}'")
    for port in record.ports:
        spec = vocab.ports.get(port.type)
        if spec is None:
            bad("vocab", f"port '{port.name}': unknown type '{port.type}' (log it in wanted/)")
            continue
        for name in port.params.keys() - (spec["params"] or {}).keys():
            bad("vocab", f"port '{port.name}': '{name}' is not a parameter of {port.type}")
        if port.component in blocked and port.access == "after_disassembly":
            bad("S5", f"port '{port.name}' needs hazard-tagged '{port.component}' opened")
    for zone in record.modifiable_zones:
        if (
            zone.component in blocked
            and zone.allowed == "yes"
            and zone.operation in {"drill", "cut"}
        ):
            bad("S5", f"zone opens hazard-tagged '{zone.component}'")
    for link in record.realizes:
        if link not in vocab.library["mechanisms"]:
            bad("link", f"'{link}' does not resolve in the pinned Junkyard library")
    if record.same_as and record.same_as not in vocab.library["parts"]:
        bad("V7", f"same_as '{record.same_as}' does not resolve: leave it null and log it")
    if words := banned_words(record.model_dump_json()):
        bad("S8", f"banned words: {', '.join(words)}")
    return out


def check_readme(path: Path, object_id: str) -> list[Problem]:
    if not path.is_file():
        return [Problem(object_id, "readme", "README.md is missing")]
    text = path.read_text(encoding="utf-8")
    body = re.sub(r"^#.*$", "", text, flags=re.M)
    count = len(re.findall(r"\b[\w'’-]+\b", body))
    out = []
    if not README_WORDS[0] <= count <= README_WORDS[1]:
        out.append(
            Problem(
                object_id, "readme", f"{count} words; write {README_WORDS[0]} to {README_WORDS[1]}"
            )
        )
    if words := banned_words(text):
        out.append(Problem(object_id, "S8", f"README: banned words: {', '.join(words)}"))
    return out


def check_files(root: Path) -> list[Problem]:
    """S7: an object folder holds our own two text files and contributor photos only."""
    out = []
    for path in sorted((root / "objects").rglob("*")):
        if not path.is_file() or path.name == ".DS_Store":
            continue
        rel = path.relative_to(root).as_posix()
        if "photos" in path.parts:
            credit = path.parent / "CREDITS.yaml"
            if not credit.is_file() or "CC BY" not in credit.read_text(encoding="utf-8"):
                out.append(Problem(rel, "S7", "photo without a contributor and a CC BY statement"))
        elif path.name not in OBJECT_FILES and rel != "objects/ids.txt":
            out.append(Problem(rel, "S7", "only object.yaml, README.md and photos/ belong here"))
    return out


def check_leaks(root: Path) -> list[Problem]:
    """S10: no file of this repository refers to the private discovery folders."""
    out = []
    skip = {".git", ".venv", "node_modules", "dist", ".cache", ".ruff_cache", ".pytest_cache"}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if skip & set(rel.parts) or not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if rel.as_posix().startswith(LEAK_EXEMPT):
            continue
        if PRIVATE_PATH.search(path.read_text(encoding="utf-8", errors="ignore")):
            out.append(Problem(rel.as_posix(), "S10", "refers to a path of the private repository"))
    return out


@dataclass
class Collection:
    """Everything that loaded, and everything that is wrong."""

    records: list[ObjectRecord]
    transformations: list[Transformation]
    wanted: list[Wanted]
    problems: list[Problem]

    @property
    def excluded(self) -> set[str]:
        return {p.where for p in self.problems}


def load_all(root: Path = ROOT) -> Collection:
    vocab = load_vocab(root)
    problems: list[Problem] = []
    records: list[ObjectRecord] = []
    for path in object_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            record = load_object(path)
        except (ValidationError, ValueError) as error:
            problems.append(Problem(rel, "schema", str(error)))
            continue
        if path.parent.parent.name != record.family or path.parent.name != record.slug:
            problems.append(Problem(record.id, "layout", f"folder does not match the id: {rel}"))
        found = check_record(record, vocab) + check_readme(path.with_name("README.md"), record.id)
        problems += found
        records.append(record)
    ids = [i for r in records for i in (r.id, *r.former_ids)]
    for duplicate in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(Problem(duplicate, "S15", "id used twice"))
    registry = root / "objects" / "ids.txt"
    if registry.is_file():
        for known in registry.read_text(encoding="utf-8").split():
            if known not in ids:
                problems.append(
                    Problem(known, "S15", "a published id disappeared; keep it in former_ids")
                )
    transformations, wanted = [], []
    try:
        transformations = load_transformations(root)
        wanted = load_wanted(root)
    except (ValidationError, ValueError) as error:
        problems.append(Problem("transformations/ or wanted/", "schema", str(error)))
    by_id = {r.id: r for r in records}
    for t in transformations:
        target = by_id.get(t.object)
        if target is None:
            problems.append(Problem(t.id, "link", f"unknown object {t.object}"))
        elif target.component(t.component) is None:
            problems.append(Problem(t.id, "link", f"unknown component {t.component}"))
        if t.role not in vocab.roles:
            problems.append(Problem(t.id, "vocab", f"unknown role {t.role}"))
        if words := banned_words(t.model_dump_json()):
            problems.append(Problem(t.id, "S8", f"banned words: {', '.join(words)}"))
    problems += check_files(root) + check_leaks(root)
    return Collection(records, transformations, wanted, problems)
