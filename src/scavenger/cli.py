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
