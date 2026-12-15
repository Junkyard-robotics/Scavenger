"""The library as a Model Context Protocol server: ``scavenger mcp`` (stdio).

Each tool is a thin wrapper over :class:`scavenger.query.Library`, so an MCP
answer, a command-line answer with ``--json`` and the static files agree.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from scavenger import DISCLAIMER, __version__
from scavenger.project import ROOT
from scavenger.query import Library

INSTRUCTIONS = (
    "Scavenger lists everyday objects as robot parts. Ask find_for_role when you know what the "
    "robot needs ('chassis_frame', 'something that rolls'); ask search_objects, then get_object, "
    "when you hold an object. check_fit and make_adapter join two ports. A null value is unknown: "
    "say so, never fill it in. not_evaluated means the record lacks a fact, not that the part is "
    "fine. Always pass on allowed_use and its reasons. When nothing passes, offer log_gap. "
    f"{DISCLAIMER} Repeat that sentence when you pass results on."
)
READ = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)
PORT = "'<object>#<port>', e.g. 'inline_84mm#seat_left', or a robot-side id from list_vocabulary."


def create_server(library: Library | None = None, root: Path = ROOT) -> MCPServer:
    held = {} if library is None else {"lib": library}

    def lib() -> Library:
        if "lib" not in held:
            held["lib"] = Library(root=root)
        return held["lib"]

    server = MCPServer("scavenger", instructions=INSTRUCTIONS, version=__version__)

    @server.tool(annotations=READ)
    def search_objects(
        query: Annotated[str, Field(description="Object or need in plain words.")] = "",
        family: str | None = None,
        role: Annotated[str | None, Field(description="Role id the object must pass.")] = None,
        level: Annotated[str | None, Field(description="Lowest allowed-use level.")] = None,
        kind: Annotated[str | None, Field(description="sku, standard_part or class.")] = None,
        hazard: Annotated[str | None, Field(description="Hazard id it must carry.")] = None,
        limit: Annotated[int, Field(ge=1, le=50)] = 10,
    ) -> dict[str, Any]:
        """Find objects by words and filters, with the roles each one passes."""
        return lib().search_objects(query, family, role, level, kind, hazard, limit)

    @server.tool(annotations=READ)
    def find_for_role(
        role: Annotated[str, Field(description="Role id or plain words: 'spring arm'.")],
        constraints: Annotated[
            dict[str, Any] | None,
            Field(description="E.g. {'payload_kg_min': 5}. list_vocabulary names them all."),
        ] = None,
        prefer: Annotated[
            list[str] | None, Field(description="lowest_cost, fewest_adapters, in order.")
        ] = None,
        limit: Annotated[int, Field(ge=1, le=50)] = 10,
    ) -> dict[str, Any]:
        """What in the library can fill this robot role, under these constraints, and on what evidence. Objects with an open question are listed apart under not_evaluated."""
        return lib().find_for_role(role, constraints, prefer, limit)

    @server.tool(annotations=READ)
    def get_object(id: Annotated[str, Field(description="Object id or slug.")]) -> dict[str, Any]:
        """The full record: values with basis and source, components, ports, zones, hazards, roles."""
        return lib().get_object(id)

    @server.tool(annotations=READ)
    def check_fit(
        port_a: Annotated[str, Field(description=PORT)],
        port_b: Annotated[str, Field(description=PORT)],
    ) -> dict[str, Any]:
        """Do two ports fit: fits, no_fit, not_evaluated or adapter_needed, with the missing dimensions."""
        return lib().check_fit(port_a, port_b)

    @server.tool(annotations=READ)
    def make_adapter(
        port_a: Annotated[str, Field(description=PORT)],
        port_b: Annotated[str, Field(description=PORT)],
        offset_mm: Annotated[float, Field(ge=0, le=200)] = 0.0,
        measured: Annotated[
            dict[str, float] | None,
            Field(description="Dimensions you measured on your unit, e.g. {'od_mm': 30}."),
        ] = None,
        out: Annotated[
            str | None, Field(description="Folder name under adapters/ to write STEP and glTF to.")
        ] = None,
    ) -> dict[str, Any]:
        """Design the printed part between two ports, or say which measurement is missing."""
        folder = None
        if out is not None:
            base = (root / "adapters").resolve()
            folder = (base / out).resolve()
            if not folder.is_relative_to(base):
                return lib()._answer(error="out must stay under adapters/")
        return lib().make_adapter(port_a, port_b, offset_mm, measured, folder)

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, openWorldHint=True))
    def ingest_url(
        url: Annotated[str, Field(description="One product page.")],
        family: str | None = None,
    ) -> dict[str, Any]:
        """Read one product page into a draft record and list what it does not state. Drafts are not part of the library."""
        from scavenger.ingest import ingest
        from scavenger.ingest.fetch import Refused

        try:
            return lib()._answer(**ingest(url, family=family, root=root))
        except (Refused, ValueError) as error:
            return lib()._answer(status="refused", why=str(error))

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
    def identify_photo(
        photos: Annotated[list[str], Field(description="Paths of photos on this computer.")],
    ) -> dict[str, Any]:
        """Candidate products for an object in photos, with the cues. Creates nothing."""
        from scavenger.ingest import identify

        return lib()._answer(**identify([Path(p) for p in photos]))

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, idempotentHint=True))
    def log_gap(
        subject: Annotated[str, Field(description="The need nothing in the library fills.")],
        why: str = "",
    ) -> dict[str, Any]:
        """Record an unfilled need in wanted/, so someone can look for an object."""
        return lib().log_gap(subject, why)

    @server.tool(annotations=READ)
    def list_vocabulary(
        section: Annotated[
            str | None,
            Field(description="roles, ports, archetypes, hazards, materials, robot_side"),
        ] = None,
    ) -> dict[str, Any]:
        """Ids for every filter; with a section, the full definitions."""
        return lib().list_vocabulary(section)

    return server


def main() -> None:
    create_server().run("stdio")
