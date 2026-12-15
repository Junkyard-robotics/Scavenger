"""``scavenger build``: records in, ``dist/`` out.

Load and validate, generate geometry (cached by content), compute features and
cross-checks, evaluate roles, generate the hero adapters, render, emit.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
from build123d import Pos

from scavenger import DISCLAIMER, __version__
from scavenger.adapters import make_adapter, port_view, robot_side
from scavenger.archetypes import Geometry, MissingParam, Placed, fit, generate
from scavenger.archetypes.shapes import group
from scavenger.build import context, render
from scavenger.build.crosscheck import (
    confidence,
    conflicts,
    envelope_check,
    mass_check,
    walk_values,
)
from scavenger.features import compute_features
from scavenger.frames import as_list, frame_matrix, mate
from scavenger.models import ObjectRecord
from scavenger.project import ROOT, Policy, Vocab, load_policy, load_vocab, read_yaml
from scavenger.roles import LEVELS, evaluate_object
from scavenger.validate import Collection, load_all
from scavenger.wording import banned_words

REPOSITORY = "https://github.com/Junkyard-robotics/Scavenger"
CAPTION = "rendered from Scavenger geometry"
HARVESTABLE = {"yes", "with_tools"}


def canonical(data: Any) -> str:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(text: str | bytes) -> str:
    return hashlib.sha256(text.encode() if isinstance(text, str) else text).hexdigest()


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def catalog_hash(root: Path, found: Collection) -> str:
    """Hash of everything the answers depend on: records, texts, vocabularies, policy, version."""
    parts = [__version__, _code_key()]
    parts += [
        canonical(r.model_dump(mode="json")) for r in sorted(found.records, key=lambda r: r.id)
    ]
    parts += [canonical(t.model_dump(mode="json")) for t in found.transformations]
    parts += [canonical(w.model_dump(mode="json")) for w in found.wanted]
    for folder, pattern in (
        ("vocab", "*.yaml"),
        ("config", "*.yaml"),
        ("objects", "*/*/README.md"),
    ):
        parts += [
            digest(p.read_text(encoding="utf-8")) for p in sorted((root / folder).glob(pattern))
        ]
    return "sha256:" + digest("\n".join(parts))


def _code_key() -> str:
    """Hash of the code that decides an answer or draws a view."""
    package = Path(__file__).resolve().parent.parent
    folders = ("adapters", "archetypes", "build", "features", "roles")
    files = [f for folder in folders for f in sorted((package / folder).glob("*.py"))]
    return digest("".join(f.read_text(encoding="utf-8") for f in files))


class Cache:
    """Files of one geometry, kept under .cache/ by the hash of what made them."""

    def __init__(self, root: Path):
        self.folder = root / ".cache" / "geometry"
        self.code = _code_key()

    def get(self, key: str, make) -> Path:
        target = self.folder / digest(self.code + key)[:24]
        if not (target / "done").is_file():
            shutil.rmtree(target, ignore_errors=True)
            target.mkdir(parents=True)
            make(target)
            (target / "done").write_text("", encoding="utf-8")
        return target


def _colours(record: ObjectRecord, geometry: Geometry, reused: set[str]) -> dict[str, str]:
    part_of = {c.part or c.id: c.id for c in record.components}
    return {p: "reused" if part_of.get(p, p) in reused else "body" for p in geometry.solids}


def _reused(record: ObjectRecord, claims: list, vocab: Vocab) -> set[str]:
    """Components a passing role uses, with the pieces that belong to them."""
    parts = vocab.archetypes[record.archetype]["components"] if record.archetype else {}
    by_part = {c.part or c.id: c.id for c in record.components}
    out: set[str] = set()
    for claim in claims:
        if claim.status != "pass":
            continue
        component = record.component(claim.component)
        out.add(claim.component)
        included = parts.get(component.part or component.id, {}).get("includes", [])
        out |= {by_part[p] for p in included if p in by_part}
    return out


def _frame_basis(record: ObjectRecord, geometry: Geometry, placed: Placed) -> str:
    """How firmly the place of a port is known: sourced, estimated or illustrative."""
    for name in placed.depends:
        if name in geometry.illustrative or name not in record.archetype_params:
            return "illustrative"
    weak = any(record.archetype_params[n].basis == "inferred" for n in placed.depends)
    return "estimated" if weak else "sourced"


def _geometry(record: ObjectRecord) -> tuple[Geometry | None, dict[str, Any]]:
    if record.archetype is None:
        return None, {"status": "pending", "why": "No archetype fits this object yet."}
    try:
        geometry = generate(record.archetype, fit(record))
    except MissingParam as error:
        return None, {
            "status": "pending",
            "why": "No source gives: " + ", ".join(error.names) + ".",
            "missing": error.names,
        }
    except ValueError as error:
        return None, {"status": "pending", "why": f"The values do not give a shape: {error}."}
    if geometry is None:
        return None, {"status": "pending", "why": "The archetype has no generator yet."}
    estimated = [n for n, v in record.archetype_params.items() if v.basis == "inferred"]
    return geometry, {
        "status": "built",
        "instance": "middle of each range" if record.kind == "class" else "the recorded values",
        "illustrative": geometry.illustrative,
        "estimated": estimated,
    }


def _ports(record: ObjectRecord, geometry: Geometry | None) -> list[dict[str, Any]]:
    out = []
    for port in record.ports:
        view = port_view(port)
        placed = geometry.ports.get(port.name) if geometry else None
        if placed:
            view["frame"] |= {
                "origin_mm": [round(c, 3) + 0.0 for c in placed.origin],
                "z_axis": list(placed.z),
                "x_axis": list(placed.x),
            }
            view["frame_basis"] = _frame_basis(record, geometry, placed)
            view["gizmo"] = {
                "origin": render.gltf_vector(placed.origin),
                "z": [round(c * 1000, 6) for c in render.gltf_vector(placed.z)],
                "x": [round(c * 1000, 6) for c in render.gltf_vector(placed.x)],
            }
        else:
            view["frame_basis"] = "pending"
        out.append(view)
    return out


def _views(
    record: ObjectRecord, geometry: Geometry, reused: set[str], cache: Cache, dist: Path, short: str
) -> dict[str, Any]:
    """glTF, plate and thumbnail, with the exploded offsets and the caption (S11)."""
    colours = _colours(record, geometry, reused)
    params = {k: v.value for k, v in record.archetype_params.items()}
    caption = f"{record.id} · {short} · {CAPTION}"

    def make(folder: Path) -> None:
        box = group(geometry.solids.values()).bounding_box().size
        tolerance = max(box.X, box.Y, box.Z) / 900
        meshes = {n: render.to_mesh(s, tolerance) for n, s in geometry.solids.items()}
        (folder / "model.glb").write_bytes(render.glb(meshes, colours))
        (folder / "thumb.png").write_bytes(render.thumbnail(meshes, colours))
        (folder / "plate.svg").write_text(render.svg_plate(meshes, colours, "@CAPTION@"), "utf-8")

    made = cache.get(canonical([record.archetype, params, colours]), make)
    for kind, name in (("models", "model.glb"), ("thumbs", "thumb.png"), ("plates", "plate.svg")):
        (dist / kind).mkdir(parents=True, exist_ok=True)
        target = dist / kind / f"{record.id}{Path(name).suffix}"
        if name.endswith("svg"):
            text = (made / name).read_text(encoding="utf-8").replace("@CAPTION@", caption)
            target.write_text(text, encoding="utf-8")
        else:
            shutil.copyfile(made / name, target)
    part_of = {c.part or c.id: c for c in record.components}
    return {
        "model": f"models/{record.id}.glb",
        "plate": f"plates/{record.id}.svg",
        "thumbnail": f"thumbs/{record.id}.png",
        "caption": caption,
        "nodes": [
            {
                "node": part,
                "component": part_of[part].id if part in part_of else None,
                "name": part_of[part].name if part in part_of else part.replace("_", " "),
                "harvestable": part in part_of and part_of[part].separable in HARVESTABLE,
                "reused": colours[part] == "reused",
                "explode": render.gltf_vector(geometry.explode.get(part, (0, 0, 0))),
            }
            for part in geometry.solids
        ],
    }


def _transplants(
    heroes: list[dict],
    records: dict[str, ObjectRecord],
    geometries: dict[str, Geometry],
    vocab: Vocab,
    cache: Cache,
    dist: Path,
    short: str,
) -> list[dict[str, Any]]:
    out = []
    for hero in heroes:
        record, geometry = records.get(hero["object"]), geometries.get(hero["object"])
        if record is None or geometry is None:
            continue
        port, target = record.port(hero["port"]), robot_side(vocab, hero["robot_side"])
        answer, part = make_adapter(port_view(port), target)
        if part is None:
            out.append({**hero, "adapter": answer})
            continue
        key = f"{record.slug}__{hero['robot_side']}"
        placed = geometry.ports[hero["port"]]
        on_object = frame_matrix(placed.origin, placed.z, placed.x)
        a, b = part.ports["a"], part.ports["b"]
        pose = mate(on_object, frame_matrix(a.origin, a.z, a.x))
        robot_pose = pose @ frame_matrix(b.origin, b.z, b.x)
        poses = dict.fromkeys(part.solids, pose)
        if part.second:
            other = geometry.ports[hero["second_port"]]
            away = frame_matrix(other.origin, other.z, other.x)
            poses[part.second] = mate(away, frame_matrix(a.origin, a.z, a.x))
        size = max(*_box_size(geometry))
        scene = getattr(context, hero["context"])(size)

        def make(
            folder: Path, part=part, scene=scene, size=size, poses=poses, robot_pose=robot_pose
        ) -> None:
            meshes = {n: render.to_mesh(s, 0.08) for n, s in part.solids.items()}
            colours = dict.fromkeys(meshes, "adapter")
            placed_meshes = {n: render.moved(m, poses[n]) for n, m in meshes.items()}
            (folder / "placed.glb").write_bytes(render.glb(placed_meshes, colours))
            # Loose parts lie side by side in the file to download.
            side = 1.2 * max(float(np.ptp(m.vertices[:, 0])) for m in meshes.values())
            for i, (n, m) in enumerate(list(meshes.items())):
                shift = np.eye(4)
                shift[0, 3] = i * side
                meshes[n] = render.moved(m, shift)
            (folder / "adapter.glb").write_bytes(render.glb(meshes, colours))
            (folder / "adapter.png").write_bytes(render.thumbnail(meshes, colours))
            robot = {"robot": render.moved(render.to_mesh(scene, size / 500), robot_pose)}
            (folder / "context.glb").write_bytes(render.glb(robot, {"robot": "context"}))
            loose = [Pos(i * side, 0, 0) * s for i, s in enumerate(part.solids.values())]
            render.write_step(loose, folder / "adapter.step")

        made = cache.get(canonical([key, answer, size, hero, as_list(pose)]), make)
        folder = dist / "adapters" / key
        folder.mkdir(parents=True, exist_ok=True)
        for name in ("adapter.glb", "adapter.png", "adapter.step", "placed.glb", "context.glb"):
            shutil.copyfile(made / name, folder / name)
        adapter = {
            "id": f"ad.{key}",
            "object": record.id,
            "port": hero["port"],
            "robot_side": hero["robot_side"],
            "files": {n: f"adapters/{key}/adapter.{n}" for n in ("glb", "step", "png")},
            **answer,
        }
        write_json(folder / "adapter.json", adapter)
        out.append(
            {
                **hero,
                "adapter": adapter,
                "context_model": f"adapters/{key}/context.glb",
                "adapter_model": f"adapters/{key}/placed.glb",
                "mating_transform_mm": as_list(pose),
                "caption": f"{record.id} · {short} · {CAPTION}; robot side schematic",
            }
        )
    return out


def _box_size(geometry: Geometry) -> tuple[float, float, float]:
    size = group(geometry.solids.values()).bounding_box().size
    return size.X, size.Y, size.Z


def _summary(full: dict[str, Any]) -> dict[str, Any]:
    """The catalog line of an object."""
    passing = [c for c in full["roles"] if c["status"] == "pass"]
    best = max((c["allowed_use"] for c in passing), key=LEVELS.index, default=None)
    return {
        **{
            k: full[k] for k in ("id", "name", "family", "kind", "summary", "aliases", "former_ids")
        },
        **{k: full[k] for k in ("brand", "price_band", "review_status", "archetype")},
        "hazards": sorted({h["id"] for h in full["hazards"]}),
        "roles": [
            {"role": c["role"], "component": c["component"], "allowed_use": c["allowed_use"]}
            for c in passing
        ],
        "open_roles": sorted({c["role"] for c in full["roles"] if c["status"] == "not_evaluated"}),
        "best_level": best,
        "confidence": full["confidence_summary"],
        "geometry": full["geometry"]["status"],
        "thumbnail": (full["views"] or {}).get("thumbnail"),
    }


def _markdown(full: dict[str, Any], readme: str) -> str:
    """The page for agents that read text."""
    lines = [
        readme.strip(),
        "",
        f"Id: `{full['id']}` · kind: {full['kind']} · status: {full['review_status']}",
    ]
    lines += ["", "## Roles", ""]
    for c in full["roles"]:
        level = f", allowed use: {c['allowed_use']}" if c["allowed_use"] else ""
        lines.append(f"- **{c['role']}** on `{c['component']}`: {c['status']}{level}")
        lines += [f"  - {r}" for r in [*c["level_reasons"], *c["conditions"]]]
        missing = [m for k in c["checks"] if k["required"] for m in k["missing"]]
        if missing:
            lines.append(f"  - missing: {', '.join(missing)}")
    if not full["roles"]:
        lines.append("None found.")
    lines += ["", "## Values", "", "| Value | | Basis | Source |", "|---|---|---|---|"]
    for row in full["values"]:
        shown = (
            "unknown"
            if row["value"] is None
            else f"{_show(row['value'])} {row['unit'] or ''}".strip()
        )
        link = f"[{row['source']['title']}]({row['source']['url']})" if row["source"] else ""
        lines.append(f"| {row['path']} | {shown} | {row['basis'] or ''} | {link} |")
    lines += ["", "## Ports", ""]
    lines += [
        f"- `{p['name']}`: {p['type']} on {p['component']} ({p['access']})" for p in full["ports"]
    ]
    if full["hazards"]:
        lines += ["", "## Hazards", ""]
        lines += [f"- {h['id']} on {h['component']}: {h['note'] or ''}" for h in full["hazards"]]
    lines += [
        "",
        f"> {DISCLAIMER}",
        "",
        f"Scavenger {__version__}, catalog {full['catalog_hash']}",
        "",
    ]
    return "\n".join(lines)


def _show(value: Any) -> str:
    return (
        f"{value[0]:g} to {value[1]:g}"
        if isinstance(value, list)
        else f"{value:g}"
        if isinstance(value, int | float)
        else str(value)
    )


def _sqlite(path: Path, objects: list[dict[str, Any]]) -> None:
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    db.execute(
        "create table objects (id text primary key, name text, family text, kind text, best_level text, json text)"
    )
    db.execute(
        "create table roles (object text, role text, component text, status text, allowed_use text)"
    )
    db.execute(
        "create virtual table search using fts5(id unindexed, name, aliases, summary, roles)"
    )
    for o in objects:
        line = _summary(o)
        db.execute(
            "insert into objects values (?,?,?,?,?,?)",
            (o["id"], o["name"], o["family"], o["kind"], line["best_level"], canonical(o)),
        )
        rows = [
            (o["id"], c["role"], c["component"], c["status"], c["allowed_use"]) for c in o["roles"]
        ]
        db.executemany("insert into roles values (?,?,?,?,?)", rows)
        passing = " ".join(sorted({r["role"].replace("_", " ") for r in line["roles"]}))
        db.execute(
            "insert into search values (?,?,?,?,?)",
            (o["id"], o["name"], " ".join(o["aliases"]), o["summary"], passing),
        )
    db.commit()
    db.close()


def _llms(objects: list[dict[str, Any]], short: str) -> str:
    lines = [
        "# Scavenger",
        "",
        "> Everyday objects as robot parts: what they are, where they can be mounted, which robot roles their parts fill.",
        "",
        DISCLAIMER,
        "",
        f"Catalog {short}. Start with catalog.json; one object is api/v1/objects/<id>.json or md/<id>.md.",
        "Every value carries a basis and a source. Null means unknown: say so, do not fill it in.",
        "",
        "## Objects",
        "",
    ]
    for o in objects:
        roles = (
            ", ".join(f"{r['role']} ({r['allowed_use']})" for r in _summary(o)["roles"])
            or "no role passes"
        )
        lines.append(f"- [{o['name']}](md/{o['id']}.md): {roles}")
    return "\n".join(lines) + "\n"


def build(root: Path = ROOT, dist: Path | None = None) -> dict[str, Any]:
    """Write ``dist/`` and return the build report."""
    dist = dist or root / "dist"
    vocab, policy = load_vocab(root), load_policy(root)
    found = load_all(root)
    excluded = found.excluded
    rejected = {r.id for r in found.records if r.review_status == "rejected"}
    records = {
        r.id: r
        for r in sorted(found.records, key=lambda r: r.id)
        if r.id not in excluded and r.id not in rejected
    }
    transformations = [
        t for t in found.transformations if t.object in records and t.id not in excluded
    ]
    chash = catalog_hash(root, found)
    short = chash[:19]
    shutil.rmtree(dist, ignore_errors=True)
    dist.mkdir(parents=True)
    cache = Cache(root)
    geometries: dict[str, Geometry] = {}
    objects, report = [], []
    stamp = {"scavenger_version": __version__, "catalog_hash": chash, "disclaimer": DISCLAIMER}
    for record in records.values():
        geometry, state = _geometry(record)
        if geometry:
            geometries[record.id] = geometry
        checks = [
            mass_check(record, geometry, policy, vocab),
            envelope_check(record, geometry, policy),
        ]
        claims = evaluate_object(record, vocab, policy, transformations, checks[0]["status"])
        reused = _reused(record, claims, vocab)
        views = _views(record, geometry, reused, cache, dist, short) if geometry else None
        full = {
            **stamp,
            **record.model_dump(mode="json"),
            "ports": _ports(record, geometry),
            "roles": [c.model_dump(mode="json") for c in claims],
            "realizes": sorted(
                {*record.realizes}
                | {m for c in claims if c.status == "pass" for m in vocab.roles[c.role]["realizes"]}
            ),
            "precedents": [
                t.model_dump(mode="json") for t in transformations if t.object == record.id
            ],
            "features": _features(record, vocab),
            "values": [{"path": p, **v.model_dump(mode="json")} for p, v in walk_values(record)],
            "cross_checks": checks,
            "conflicts": conflicts(record),
            "confidence_summary": confidence(record),
            "geometry": state,
            "views": views,
        }
        readme_path = root / "objects" / record.family / record.slug / "README.md"
        readme = readme_path.read_text(encoding="utf-8")
        full["readme"] = readme
        objects.append(full)
        write_json(dist / "api/v1/objects" / f"{record.id}.json", full)
        (dist / "md").mkdir(exist_ok=True)
        (dist / "md" / f"{record.id}.md").write_text(_markdown(full, readme), encoding="utf-8")
        report.append(
            {
                "id": record.id,
                "geometry": state["status"],
                "mass": checks[0]["status"],
                "envelope": checks[1]["status"],
            }
        )

    heroes = read_yaml(root / "config" / "heroes.yaml")["heroes"]
    transplants = _transplants(heroes, records, geometries, vocab, cache, dist, short)
    write_json(dist / "transplants.json", {**stamp, "transplants": transplants})
    write_json(dist / "roles.json", {**stamp, "roles": _roles(vocab, objects)})
    write_json(
        dist / "transformations.json",
        {**stamp, "transformations": [t.model_dump(mode="json") for t in transformations]},
    )
    write_json(dist / "wanted.json", {**stamp, "wanted": _wanted(found, vocab, objects)})
    write_json(dist / "vocabulary.json", {**stamp, **_vocabulary(vocab, policy, root)})
    by_basis: dict[str, int] = {}
    for o in objects:
        for basis, n in o["confidence_summary"].items():
            by_basis[basis] = by_basis.get(basis, 0) + n
    write_json(
        dist / "catalog.json",
        {
            **stamp,
            "repository": REPOSITORY,
            "licence": {"code": "Apache-2.0", "data": "CC BY 4.0"},
            "counts": {"objects": len(objects), "values_by_basis": by_basis},
            "objects": [_summary(o) for o in objects],
        },
    )
    _sqlite(dist / "catalog.sqlite", objects)
    (dist / "llms.txt").write_text(_llms(objects, short), encoding="utf-8")
    flagged = _wording(dist)
    summary = {
        **stamp,
        "objects": report,
        "excluded": sorted(str(p) for p in found.problems),
        "rejected": sorted(rejected),
        "wording": flagged,
        "adapters": [
            {"object": t["object"], "status": t["adapter"]["status"]} for t in transplants
        ],
    }
    write_json(dist / "build-report.json", summary)
    return summary


def _features(record: ObjectRecord, vocab: Vocab) -> dict[str, Any]:
    out = {}
    for cid, f in compute_features(record, vocab).items():
        numbers = {
            n: {
                "low": round(x.low, 4),
                "high": round(x.high, 4),
                "weakest_basis": x.basis,
                "inputs": list(x.inputs),
            }
            for n, x in sorted(f.numbers.items())
            if x.low is not None
        }
        out[cid] = {"traits": sorted(f.traits), "numbers": numbers}
    return out


def _roles(vocab: Vocab, objects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for role in vocab.roles.values():
        claims = [(o["id"], c) for o in objects for c in o["roles"] if c["role"] == role["id"]]
        out.append(
            {
                **role,
                "filled_by": sorted({i for i, c in claims if c["status"] == "pass"}),
                "open": sorted({i for i, c in claims if c["status"] == "not_evaluated"}),
            }
        )
    return out


def _wanted(found: Collection, vocab: Vocab, objects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Authored gaps, plus the ones the build can see by itself."""
    out = [w.model_dump(mode="json") for w in found.wanted]
    pending: dict[str, list[str]] = {}
    for o in objects:
        spec = vocab.archetypes.get(o["archetype"] or "")
        if spec and spec["generator"] == "pending":
            pending.setdefault(o["archetype"], []).append(o["id"])
    for archetype, ids in sorted(pending.items()):
        out.append(
            {
                "id": f"wanted.archetype_{archetype}",
                "kind": "archetype",
                "subject": archetype,
                "why": "No geometry generator yet.",
                "objects": ids,
                "logged": None,
            }
        )
    filled = {c["role"] for o in objects for c in o["roles"] if c["status"] == "pass"}
    for role in vocab.roles:
        if role not in filled:
            out.append(
                {
                    "id": f"wanted.role_{role}",
                    "kind": "role",
                    "subject": role,
                    "why": "No object in the library passes this role.",
                    "objects": [],
                    "logged": None,
                }
            )
    return sorted(out, key=lambda w: w["id"])


def _vocabulary(vocab: Vocab, policy: Policy, root: Path) -> dict[str, Any]:
    return {
        "roles": list(vocab.roles.values()),
        "ports": list(vocab.ports.values()),
        "archetypes": list(vocab.archetypes.values()),
        "hazards": list(vocab.hazards.values()),
        "materials": json.loads(json.dumps(list(vocab.materials.values()), default=str)),
        "robot_side": json.loads(
            json.dumps(read_yaml(root / "vocab/robot_side.yaml")["robot_side"], default=str)
        ),
        "levels": list(LEVELS),
        "policy": {
            "dynamic_derating_factor": policy.derating,
            "mass_tolerance_fraction": policy.mass_tolerance,
            "envelope_tolerance_fraction": policy.envelope_tolerance,
            "status": "provisional",
        },
        "junkyard_library_commit": vocab.library["commit"],
    }


def _wording(dist: Path) -> list[str]:
    """S12: banned words anywhere in the text files of ``dist/``."""
    out = []
    for path in sorted(dist.rglob("*")):
        if path.suffix in {".json", ".md", ".txt", ".svg"}:
            text = path.read_text(encoding="utf-8").replace(json.dumps(DISCLAIMER)[1:-1], " ")
            if words := banned_words(text):
                out.append(f"{path.relative_to(dist)}: {', '.join(words)}")
    return out
