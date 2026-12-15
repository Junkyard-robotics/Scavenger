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
