"""The library as Python calls. The CLI and the MCP server are thin wrappers over this.

Everything is read from the compiled catalog, so an answer here equals the
static files of the site. Ordering is fixed and stated in each answer.
"""

from __future__ import annotations

import json
import math
import re
from functools import cached_property
from pathlib import Path
from typing import Any

from scavenger.project import ROOT, load_vocab

LEVELS = ("not_allowed", "envelope", "light_structural", "structural")
PRICE_BANDS = ("under_10", "10_to_30", "30_to_100", "over_100")
ORDER = "allowed-use level, then your preferences, then fewest unknowns, then id"
PREFERENCES = ("lowest_cost", "fewest_adapters")
CONSTRAINTS = {
    "footprint_min_mm": "two numbers: the object covers at least this rectangle",
    "footprint_max_mm": "two numbers: the object fits inside this rectangle",
    "diameter_min_mm": "number",
    "diameter_max_mm": "number",
    "length_min_mm": "number",
    "thickness_min_mm": "number",
    "interior_volume_min_l": "number",
    "payload_kg_min": "number, compared with the published load after derating",
    "mount": "port type the part must offer, or bolt_pattern through an adapter",
    "price_band_max": " | ".join(PRICE_BANDS),
    "level_min": " | ".join(LEVELS[1:]),
    "kind": "sku | standard_part | class",
    "exclude_hazards": "list of hazard ids",
}
STOP = frozenset(
    [
        "a",
        "an",
        "and",
        "as",
        "at",
        "be",
        "by",
        "can",
        "for",
        "from",
        "i",
        "in",
        "into",
        "is",
        "it",
        "me",
        "my",
        "of",
        "on",
        "or",
        "some",
        "something",
        "that",
        "the",
        "this",
        "to",
        "use",
        "used",
        "what",
        "which",
        "with",
    ]
)


class CatalogMissing(FileNotFoundError):
    pass


def _words(text: str) -> list[str]:
    words = re.findall(r"[a-zà-ÿ0-9]+", text.lower().replace("_", " "))
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words]


class Library:
    def __init__(self, dist: Path | None = None, root: Path = ROOT):
        self.root, self.dist = root, dist or root / "dist"
        if not (self.dist / "catalog.json").is_file():
            raise CatalogMissing(f"{self.dist}/catalog.json not found: run `scavenger build` first")

    def _read(self, name: str) -> dict[str, Any]:
        return json.loads((self.dist / name).read_text(encoding="utf-8"))

    @cached_property
    def catalog(self) -> dict[str, Any]:
        return self._read("catalog.json")

    @cached_property
    def vocabulary(self) -> dict[str, Any]:
        return self._read("vocabulary.json")

    @cached_property
    def objects(self) -> dict[str, dict[str, Any]]:
        return {
            o["id"]: self._read(f"api/v1/objects/{o['id']}.json") for o in self.catalog["objects"]
        }

    @property
    def stamp(self) -> dict[str, str]:
        return {k: self.catalog[k] for k in ("scavenger_version", "catalog_hash", "disclaimer")}

    def _answer(self, **body: Any) -> dict[str, Any]:
        return {**self.stamp, **body}

    def _gap(self, subject: str) -> dict[str, str]:
        return {"tool": "log_gap", "subject": subject, "why": "Nothing in the library passes."}

    # ------------------------------------------------------------------ words
    def resolve_id(self, object_id: str) -> str | None:
        """An id, a slug or a former id."""
        for o in self.catalog["objects"]:
            if object_id in (o["id"], o["id"].split(".")[2], *o["former_ids"]):
                return o["id"]
        return None

    def resolve_roles(self, text: str) -> dict[str, Any]:
        """Role ids meant by some words, with how each was found. Exact ids win."""
        roles = self.vocabulary["roles"]
        wanted = re.sub(r"\s+", "_", text.strip().lower())
        for role in roles:
            if wanted in (role["id"], role["label"].lower().replace(" ", "_")):
                return {"roles": [role["id"]], "how": "exact role"}
        query = " ".join(_words(text))
        phrases = [
            (len(alias.split()), role["id"], alias)
            for role in roles
            for alias in role["aliases"]
            if re.search(rf"\b{re.escape(' '.join(_words(alias)))}\b", query)
        ]
        if phrases:
            longest = max(n for n, _, _ in phrases)
            hits = [(r, a) for n, r, a in phrases if n == longest]
            ids = list(dict.fromkeys(r for r, _ in hits))
            return {"roles": ids, "how": "alias: " + ", ".join(sorted({a for _, a in hits}))}
        content = {w for w in _words(text) if w not in STOP}
        scored = []
        for role in roles:
            bag = set(_words(f"{role['label']} {role['definition']} {' '.join(role['aliases'])}"))
            if n := len(content & bag):
                scored.append((n, role["id"], sorted(content & bag)))
        best = max((n for n, _, _ in scored), default=0)
        ids = [r for n, r, _ in scored if n == best]
        shared = sorted({w for n, _, ws in scored if n == best for w in ws})
        return {
            "roles": ids,
            "how": f"shared words: {', '.join(shared)}" if ids else "nothing matched",
        }

    # ----------------------------------------------------------------- search
    def search_objects(
        self,
        query: str = "",
        family: str | None = None,
        role: str | None = None,
        level: str | None = None,
        kind: str | None = None,
        hazard: str | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Objects by words and filters. Every content word counts; names weigh most."""
        content = [w for w in dict.fromkeys(_words(query)) if w not in STOP]
        # Role words widen the search only when the words name no object.
        meant = self.resolve_roles(query) if content else {"roles": [], "how": "no query"}
        rows = []
        for o in self.catalog["objects"]:
            passing = {r["role"] for r in o["roles"]}
            if (
                (family and o["family"] != family)
                or (kind and o["kind"] != kind)
                or (hazard and hazard not in o["hazards"])
                or (role and role not in passing)
                or (
                    level
                    and (
                        o["best_level"] is None
                        or LEVELS.index(o["best_level"]) < LEVELS.index(level)
                    )
                )
            ):
                continue
            fields = (
                (6, _words(f"{o['name']} {o['id'].split('.')[2]} {o['brand'] or ''}")),
                (5, _words(" ".join(o["aliases"]))),
                (2, _words(o["summary"])),
                (1, _words(o["family"])),
            )
            score = sum(max((w for w, bag in fields if term in bag), default=0) for term in content)
            via = sorted(passing & set(meant["roles"]))
            if content and not score and not via:
                continue
            rows.append((-score, 0 if via else 1, o["id"], o, via))
        rows.sort(key=lambda r: r[:3])
        hits = [{**o, "matched_roles": via} for *_, o, via in rows[: max(1, min(limit, 50))]]
        body: dict[str, Any] = {
            "interpretation": {"words": content, "roles": meant["roles"], "how": meant["how"]},
            "order": "matching words (name, alias, summary), then role match, then id",
            "total": len(rows),
            "objects": hits,
        }
        if not rows:
            body["hint"] = self._gap(query)
        return self._answer(**body)

    def get_object(self, object_id: str) -> dict[str, Any]:
        found = self.resolve_id(object_id)
        if found is None:
            near = [o["id"] for o in self.search_objects(object_id, limit=3)["objects"]]
            return self._answer(error=f"no object '{object_id}'", similar=near)
        return self.objects[found]

    # ---------------------------------------------------------- reverse query
    def find_for_role(
        self,
        role: str,
        constraints: dict[str, Any] | None = None,
        prefer: list[str] | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Objects whose parts pass a role and every constraint; open questions listed apart."""
        constraints, prefer = dict(constraints or {}), list(prefer or [])
        unknown = sorted(set(constraints) - set(CONSTRAINTS)) + sorted(
            set(prefer) - set(PREFERENCES)
        )
        if unknown:
            return self._answer(
                error=f"unknown constraint or preference: {', '.join(unknown)}",
                constraints=CONSTRAINTS,
                preferences=list(PREFERENCES),
            )
        meant = self.resolve_roles(role)
        passing, pending = [], []
        try:
            for object_id, full in self.objects.items():
                for claim in full["roles"]:
                    if claim["role"] not in meant["roles"] or claim["status"] == "fail":
                        continue
                    row = self._candidate(object_id, full, claim, constraints)
                    if row["failed"]:
                        continue
                    row.pop("failed")
                    (pending if row["missing"] or claim["status"] != "pass" else passing).append(
                        row
                    )
        except (TypeError, ValueError, KeyError) as error:
            return self._answer(error=f"bad constraint value: {error}", constraints=CONSTRAINTS)
        passing.sort(key=lambda r: self._rank(r, prefer))
        pending.sort(key=lambda r: (len(r["missing"]), r["id"], r["component"], r["role"]))
        body: dict[str, Any] = {
            "interpretation": {"asked": role, "roles": meant["roles"], "how": meant["how"]},
            "constraints": constraints,
            "order": ORDER,
            "total": len(passing),
            "results": passing[: max(1, min(limit, 50))],
            "not_evaluated": pending[:20],
        }
        if not passing:
            body["message"] = "No object passes. Nothing weaker is offered in its place."
            body["hint"] = self._gap(role)
        return self._answer(**body)

    def _rank(self, row: dict[str, Any], prefer: list[str]) -> tuple:
        keys: list[Any] = [-LEVELS.index(row["allowed_use"])]
        for p in prefer:
            if p == "lowest_cost":
                band = row["price_band"]
                keys.append(PRICE_BANDS.index(band) if band in PRICE_BANDS else len(PRICE_BANDS))
            else:
                keys.append(0 if not row["adapters_needed"] else 1)
        return (*keys, len(row["unknowns"]), row["id"], row["component"], row["role"])

    def _candidate(
        self, object_id: str, full: dict, claim: dict, constraints: dict
    ) -> dict[str, Any]:
        numbers = full["features"][claim["component"]]["numbers"]
        checks, missing, failed = [], [], False
        for name in sorted(constraints):
            status, note = self._constraint(name, constraints[name], full, claim, numbers)
            checks.append({"constraint": name, "status": status, "note": note})
            failed |= status == "fail"
            if status == "not_evaluated":
                missing.append(note)
        missing += [m for c in claim["checks"] if c["required"] for m in c["missing"]]
        return {
            "id": object_id,
            "name": full["name"],
            "kind": full["kind"],
            "component": claim["component"],
            "role": claim["role"],
            "status": claim["status"],
            "allowed_use": claim["allowed_use"],
            "price_band": full["price_band"],
            "checks": checks,
            "conditions": claim["conditions"],
            "adapters_needed": claim["needs_adapter"],
            "precedents": claim["precedents"],
            "hazards": sorted({h["id"] for h in full["hazards"]}),
            "unknowns": claim["unknowns"],
            "missing": list(dict.fromkeys(missing)),
            "thumbnail": (full["views"] or {}).get("thumbnail"),
            "failed": failed,
        }

    def _constraint(
        self, name: str, wanted: Any, full: dict, claim: dict, numbers: dict
    ) -> tuple[str, str]:
        def outcome(ok: bool, note: str) -> tuple[str, str]:
            return ("pass" if ok else "fail"), note

        def number(value: Any) -> float:
            out = float(value)
            if isinstance(value, bool) or not math.isfinite(out):
                raise ValueError(f"{name} needs a finite number")
            return out

        if name == "kind":
            return outcome(full["kind"] == wanted, full["kind"])
        if name == "exclude_hazards":
            found = sorted({h["id"] for h in full["hazards"]} & set(wanted))
            return outcome(not found, ", ".join(found) or "none of them")
        if name == "price_band_max":
            limit, band = PRICE_BANDS.index(wanted), full["price_band"]
            if band is None:
                return "not_evaluated", "price"
            return outcome(PRICE_BANDS.index(band) <= limit, band)
        if name == "level_min":
            floor, level = LEVELS.index(wanted), claim["allowed_use"]
            if level is None:
                return "not_evaluated", "allowed-use level"
            return outcome(LEVELS.index(level) >= floor, level)
        if name == "mount":
            types = {p["type"] for p in full["ports"]}
            if wanted in types:
                return outcome(True, "native port")
            from scavenger.adapters import PAIRS  # needs the CAD kernel, so only when asked

            through = sorted(a for a, b in PAIRS if b == wanted and a in types)
            return outcome(
                bool(through),
                f"through an adapter from {', '.join(through)}" if through else f"no {wanted}",
            )
        if name == "payload_kg_min":
            rating = full["ratings"].get("load_total_kg")
            if not rating or rating["value"] is None:
                return "not_evaluated", "ratings.load_total_kg"
            factor = self.vocabulary["policy"]["dynamic_derating_factor"]
            low = rating["value"][0] if isinstance(rating["value"], list) else rating["value"]
            usable = low / factor
            note = f"{low:g} kg published, ÷ {factor:g} (provisional) = {usable:g} kg"
            return outcome(usable >= number(wanted), note)
        if name.startswith("footprint"):
            a, b = sorted(number(x) for x in wanted)
            sides = [numbers.get(n) for n in ("footprint_l", "footprint_w")]
            if None in sides:
                return "not_evaluated", "footprint"
            end = "low" if name == "footprint_min_mm" else "high"
            short, long = sorted(s[end] for s in sides)
            ok = (short >= a and long >= b) if end == "low" else (short <= a and long <= b)
            return outcome(ok, f"{long:g} x {short:g} mm")
        feature, bound = re.fullmatch(r"(.+)_(min|max)_(?:mm|l)", name).groups()
        key = "interior_volume_l" if feature == "interior_volume" else feature
        value = numbers.get(key)
        if value is None:
            return "not_evaluated", key
        # A range must satisfy the limit at its unfavourable end.
        ok = value["low"] >= number(wanted) if bound == "min" else value["high"] <= number(wanted)
        return outcome(
            ok,
            f"{value['low']:g} to {value['high']:g}"
            if value["low"] != value["high"]
            else f"{value['low']:g}",
        )

    # ------------------------------------------------------------------ ports
    def resolve_port(self, reference: str) -> dict[str, Any]:
        """``<object>#<port>``, or the id of a robot-side port."""
        if "#" in reference:
            object_id, _, name = reference.partition("#")
            found = self.resolve_id(object_id)
            for port in self.objects[found]["ports"] if found else []:
                if port["name"] == name:
                    return port
            raise KeyError(f"no port '{reference}'")
        from scavenger.adapters import robot_side

        try:
            return json.loads(json.dumps(robot_side(load_vocab(self.root), reference), default=str))
        except KeyError:
            known = [r["id"] for r in self.vocabulary["robot_side"]]
            raise KeyError(
                f"no port '{reference}'; use <object>#<port> or one of {known}"
            ) from None

    def check_fit(self, port_a: str, port_b: str) -> dict[str, Any]:
        from scavenger.adapters import PAIRS, check_fit
        from scavenger.frames import as_list, frame_matrix, mate

        try:
            a, b = self.resolve_port(port_a), self.resolve_port(port_b)
        except KeyError as error:
            return self._answer(error=error.args[0])
        ports = {p["type"]: p for p in self.vocabulary["ports"]}
        result = check_fit(a, b, ports, set(PAIRS))
        transform = None
        frames = [p.get("frame") or {} for p in (a, b)]
        if result["result"] == "fits" and all(f.get("origin_mm") for f in frames):
            fixed, moving = (frame_matrix(f["origin_mm"], f["z_axis"], f["x_axis"]) for f in frames)
            transform = as_list(mate(fixed, moving))
        return self._answer(port_a=port_a, port_b=port_b, **result, mating_transform_mm=transform)

    def make_adapter(
        self,
        port_a: str,
        port_b: str,
        offset_mm: float = 0.0,
        measured: dict[str, float] | None = None,
        out: Path | None = None,
    ) -> dict[str, Any]:
        """The adapter record; files are written only when ``out`` is given."""
        from scavenger.adapters import make_adapter

        try:
            a, b = self.resolve_port(port_a), self.resolve_port(port_b)
        except KeyError as error:
            return self._answer(error=error.args[0])
        record, part = make_adapter(a, b, offset_mm, measured)
        body = {"port_a": port_a, "port_b": port_b, **record, "files": []}
        if record["status"] == "no_adapter":
            body["hint"] = self._gap(f"adapter {a['type']} to {b['type']}")
        if part is not None and out is not None:
            from scavenger.build import render

            out.mkdir(parents=True, exist_ok=True)
            stem = re.sub(r"[^a-z0-9]+", "_", f"{port_a}__{port_b}".lower())
            meshes = {n: render.to_mesh(s, 0.08) for n, s in part.solids.items()}
            (out / f"{stem}.glb").write_bytes(render.glb(meshes, dict.fromkeys(meshes, "adapter")))
            render.write_step(part.solids.values(), out / f"{stem}.step")
            body["files"] = [str(out / f"{stem}.{ext}") for ext in ("step", "glb")]
            (out / f"{stem}.json").write_text(json.dumps(self._answer(**body), indent=1) + "\n")
        return self._answer(**body)

    # ------------------------------------------------------------------- gaps
    def log_gap(
        self, subject: str, why: str = "", kind: str = "query", folder: Path | None = None
    ) -> dict[str, Any]:
        """Write an unfilled role or query to ``wanted/``. The same subject is logged once."""
        import datetime as dt
        import hashlib

        import yaml

        from scavenger.models import Wanted
        from scavenger.wording import banned_words

        subject = " ".join(subject.split())[:200]
        slug = re.sub(r"[^a-z0-9]+", "_", subject.lower()).strip("_")[:40] or "gap"
        slug = f"{slug}_{hashlib.sha256(subject.lower().encode()).hexdigest()[:6]}"
        why = " ".join(why.split())[:500] or "Nothing in the library passes."
        if words := banned_words(f"{subject} {why}"):
            return self._answer(error=f"please rephrase without: {', '.join(words)}")
        entry = Wanted(
            id=f"wanted.{slug}", kind=kind, subject=subject, why=why, logged=dt.date.today()
        )
        folder = folder or self.root / "wanted"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{slug}.yaml"
        known = path.is_file()
        if not known:
            path.write_text(
                yaml.safe_dump(entry.model_dump(mode="json"), sort_keys=False, allow_unicode=True)
            )
        return self._answer(id=entry.id, logged=not known, already_known=known, file=path.name)

    def list_vocabulary(self, section: str | None = None) -> dict[str, Any]:
        sections = ("roles", "ports", "archetypes", "hazards", "materials", "robot_side", "levels")
        if section is None:
            brief = {
                s: [
                    i if isinstance(i, str) else i.get("id", i.get("type"))
                    for i in self.vocabulary[s]
                ]
                for s in sections
            }
            return self._answer(**brief, constraints=CONSTRAINTS, preferences=list(PREFERENCES))
        if section not in sections:
            return self._answer(error=f"no section '{section}'", sections=list(sections))
        return self._answer(section=section, items=self.vocabulary[section])
