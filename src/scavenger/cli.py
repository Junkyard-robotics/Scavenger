"""Command line: ``scavenger --help``."""

from __future__ import annotations

from typing import Annotated

import typer

app = typer.Typer(
    no_args_is_help=True, add_completion=False, help="Everyday objects as robot parts."
)


@app.command()
def validate() -> None:
    """Check every record, vocabulary link, README and file against the rules."""
    from scavenger.validate import load_all

    found = load_all()
    for problem in found.problems:
        typer.echo(str(problem))
    typer.echo(
        f"{len(found.records)} objects, {len(found.transformations)} transformations, "
        f"{len(found.wanted)} wanted, {len(found.problems)} problem(s)"
    )
    raise typer.Exit(1 if found.problems else 0)


@app.command()
def schemas(
    check: Annotated[bool, typer.Option(help="Fail if they are out of date.")] = False,
) -> None:
    """Generate the JSON schemas from the models."""
    from scavenger.schemas import write

    stale = write(check=check)
    typer.echo(f"{'out of date' if check else 'written'}: {', '.join(stale) or 'none'}")
    raise typer.Exit(1 if check and stale else 0)


@app.command()
def show(object_id: str) -> None:
    """Show the roles a record supports, and why."""
    from scavenger.project import (
        load_object,
        load_policy,
        load_transformations,
        load_vocab,
        object_files,
    )
    from scavenger.roles import evaluate_object

    for path in object_files():
        record = load_object(path)
        if object_id not in (record.id, record.slug):
            continue
        for claim in evaluate_object(record, load_vocab(), load_policy(), load_transformations()):
            typer.echo(
                f"{claim.status:14} {claim.role:18} {claim.component:14} {claim.allowed_use or ''}"
            )
            for check in claim.checks:
                if check.required and check.status != "pass":
                    typer.echo(f"    {check.status}: {check.predicate} {', '.join(check.missing)}")
            for reason in claim.level_reasons:
                typer.echo(f"    {reason}")
        return
    typer.echo(f"no object {object_id}")
    raise typer.Exit(1)


@app.command()
def build(
    strict: Annotated[
        bool, typer.Option(help="Fail if a record is excluded or a word is banned.")
    ] = False,
) -> None:
    """Compile dist/ from the records."""
    from scavenger.build.pipeline import build as run

    report = run()
    for line in [*report["excluded"], *report["wording"]]:
        typer.echo(line)
    built = sum(o["geometry"] == "built" for o in report["objects"])
    typer.echo(
        f"{len(report['objects'])} objects ({built} with geometry), catalog {report['catalog_hash'][:19]}"
    )
    raise typer.Exit(1 if strict and (report["excluded"] or report["wording"]) else 0)


def _print(data: dict, as_json: bool, lines: list[str]) -> None:
    import json

    if as_json or "error" in data:
        typer.echo(json.dumps(data, indent=1, ensure_ascii=False))
    else:
        for line in [*lines, "", data.get("disclaimer", "")]:
            typer.echo(line)
    if "error" in data:
        raise typer.Exit(1)


def _library():
    from scavenger.query import CatalogMissing, Library

    try:
        return Library()
    except CatalogMissing as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(2) from None


Json = Annotated[bool, typer.Option("--json", help="The full answer as JSON.")]


@app.command()
def search(
    query: Annotated[str, typer.Argument()] = "",
    family: str | None = None,
    role: str | None = None,
    level: str | None = None,
    kind: str | None = None,
    hazard: str | None = None,
    limit: int = 10,
    json: Json = False,
) -> None:
    """Find objects by words and filters."""
    data = _library().search_objects(query, family, role, level, kind, hazard, limit)
    lines = [
        f"{o['id']:42} " + (", ".join(sorted({r["role"] for r in o["roles"]})) or "no role passes")
        for o in data["objects"]
    ]
    _print(data, json, lines or ["Nothing found. Log it: scavenger log-gap '<what you need>'"])


@app.command("get")
def get_object(object_id: str) -> None:
    """The full record of an object, as JSON."""
    _print(_library().get_object(object_id), True, [])


@app.command("find-for-role")
def find_for_role(
    role: str,
    where: Annotated[
        list[str] | None, typer.Option(help="Constraint, e.g. payload_kg_min=5 (repeatable).")
    ] = None,
    prefer: Annotated[list[str] | None, typer.Option(help="lowest_cost, fewest_adapters")] = None,
    limit: int = 10,
    json: Json = False,
) -> None:
    """What can fill a robot role: an id, or words such as 'spring arm'."""
    import yaml

    constraints = {}
    for item in where or []:
        name, _, value = item.partition("=")
        constraints[name] = yaml.safe_load(value)
    data = _library().find_for_role(role, constraints, prefer, limit)
    lines = []
    for r in data.get("results", []):
        lines.append(f"{r['id']:42} {r['component']:14} {r['role']:18} {r['allowed_use']}")
        lines += [f"    {c['constraint']}: {c['note']}" for c in r["checks"]]
    if not lines:
        lines = [data.get("message", ""), "Log it: scavenger log-gap '<what you need>'"]
    lines += [
        f"not evaluated: {r['id']} ({r['role']}), missing {', '.join(r['missing'])}"
        for r in data.get("not_evaluated", [])
    ]
    _print(data, json, lines)


@app.command("check-fit")
def check_fit(port_a: str, port_b: str, json: Json = False) -> None:
    """Do two ports fit? A port is <object>#<port>, or a robot-side id."""
    data = _library().check_fit(port_a, port_b)
    _print(data, json, [f"{k}: {v}" for k, v in data.items() if k in {"result", "why", "missing"}])


@app.command("make-adapter")
def make_adapter(
    port_a: str,
    port_b: str,
    offset_mm: float = 0.0,
    measured: Annotated[
        list[str] | None, typer.Option(help="Measured on your unit, e.g. od_mm=30.")
    ] = None,
    out: Annotated[str, typer.Option(help="Folder for STEP and glTF.")] = "adapters",
    json: Json = False,
) -> None:
    """Generate the printed part between two ports."""
    from pathlib import Path

    sizes = {k: float(v) for k, _, v in (m.partition("=") for m in measured or [])}
    data = _library().make_adapter(port_a, port_b, offset_mm, sizes, Path(out))
    keys = ("status", "why", "measure", "files")
    _print(data, json, [f"{k}: {data[k]}" for k in keys if data.get(k)])


@app.command("log-gap")
def log_gap(subject: str, why: str = "", json: Json = False) -> None:
    """Record a need nothing in the library fills."""
    data = _library().log_gap(subject, why)
    _print(data, json, [f"wanted/{data.get('file')}"])


@app.command()
def vocabulary(section: Annotated[str | None, typer.Argument()] = None) -> None:
    """Roles, ports, archetypes, hazards, materials, as JSON."""
    _print(_library().list_vocabulary(section), True, [])


@app.command()
def ingest(
    url: str,
    saved: Annotated[str | None, typer.Option(help="HTML file you saved from that page.")] = None,
    family: str | None = None,
    pr: Annotated[bool, typer.Option("--pr", help="Open a pull request with the draft.")] = False,
    json: Json = False,
) -> None:
    """Read one product page into a draft record."""
    from pathlib import Path

    from scavenger import DISCLAIMER
    from scavenger.ingest import ingest as run
    from scavenger.ingest.fetch import Refused
    from scavenger.ingest.run import open_pull_request

    try:
        data = run(url, saved=Path(saved) if saved else None, family=family)
    except (Refused, ValueError) as error:
        typer.echo(f"not read: {error}", err=True)
        raise typer.Exit(1) from None
    data["disclaimer"] = DISCLAIMER
    if pr:
        data["pull_request"] = open_pull_request(data)
    stage = data["model_stage"]
    lines = [
        f"draft: {data['file']}",
        f"read: {', '.join(data['values']) or 'nothing'}",
        *(f"conflict: {c}" for c in data["conflicts"]),
        *(f"missing: {m}" for m in data["missing"]),
        f"model stage: {stage['status']} {stage.get('why', '')}",
    ]
    _print(data, json, lines)


@app.command()
def identify(photos: list[str], json: Json = False) -> None:
    """Candidate products for an object in photos. Creates nothing."""
    from pathlib import Path

    from scavenger import DISCLAIMER
    from scavenger.ingest import identify as run

    data = {**run([Path(p) for p in photos]), "disclaimer": DISCLAIMER}
    lines = [f"{c['name']}: {c['cues']}" for c in data.get("candidates", [])]
    lines.append(f"{data['status']}: {data.get('why') or data.get('next')}")
    _print(data, json, lines)


@app.command()
def mcp() -> None:
    """Serve the library to agents over stdio."""
    from scavenger.mcp_server import main as serve

    serve()


@app.command()
def benchmark(json: Json = False) -> None:
    """Score the 40 benchmark questions against dist/."""
    from scavenger.benchmark import run

    data = run(_library())
    lines = [
        f"{'ok  ' if r['ok'] else 'MISS'} {r['half']:6} {r['ask']}  {r['note']}"
        for r in data["rows"]
    ]
    _print(data, json, [*lines, f"{data['right']} of {data['questions']} right: {data['by_half']}"])
