"""The agent surfaces: one scripted MCP session, golden answers and the CLI."""

import asyncio
import json

import pytest
from mcp.client import Client
from typer.testing import CliRunner

from scavenger import DISCLAIMER
from scavenger.cli import app
from scavenger.mcp_server import create_server
from scavenger.project import ROOT
from scavenger.query import Library

GOLDEN = ROOT / "tests/golden"
TOOLS = {
    "search_objects",
    "find_for_role",
    "get_object",
    "check_fit",
    "make_adapter",
    "ingest_url",
    "identify_photo",
    "log_gap",
    "list_vocabulary",
}


@pytest.fixture(scope="module")
def lib(dist):
    return Library(dist)


def session(lib, root, calls):
    async def run():
        async with Client(create_server(lib, root)) as client:
            tools = {t.name for t in (await client.list_tools()).tools}
            answers = []
            for name, given in calls:
                result = await client.call_tool(name, given)
                assert not result.is_error, result
                answers.append(json.loads(result.content[0].text))
            return tools, answers

    return asyncio.run(run())


def test_scripted_session(lib, dist, tmp_path, monkeypatch):
    real = Library.log_gap
    monkeypatch.setattr(
        Library, "log_gap", lambda self, s, w="": real(self, s, w, folder=tmp_path / "wanted")
    )
    gap = "a spring that folds flat"
    tools, answers = session(
        lib,
        tmp_path,
        [
            ("find_for_role", {"role": "chassis_frame", "constraints": {"payload_kg_min": 5}}),
            ("get_object", {"id": "ikea_raskog"}),
            (
                "make_adapter",
                {"port_a": "ikea_raskog#rim_top_front", "port_b": "plate_m4_40", "out": "rim"},
            ),
            ("find_for_role", {"role": "linear_axis"}),
            ("log_gap", {"subject": gap}),
            ("make_adapter", {"port_a": "a#b", "port_b": "c", "out": "../../escape"}),
            ("list_vocabulary", {}),
        ],
    )
    assert tools == TOOLS
    found, record, adapter, nothing, logged, escape, _ = answers
    assert found["results"][0]["id"] == "obj.structure.ikea_raskog"
    static = json.loads((dist / "api/v1/objects/obj.structure.ikea_raskog.json").read_text())
    assert record == static
    assert adapter["status"] == "ok" and all((tmp_path / f).is_file() for f in adapter["files"])
    assert nothing["results"] == [] and nothing["hint"]["tool"] == "log_gap"
    assert (tmp_path / "wanted" / logged["file"]).is_file()
    assert "error" in escape and not (tmp_path.parent / "escape").exists()
    for answer in answers:
        assert answer["disclaimer"] == DISCLAIMER
        assert answer["catalog_hash"].startswith("sha256:") and answer["scavenger_version"]


def test_gap_is_logged_once(lib, tmp_path):
    first = lib.log_gap("A flat spring", folder=tmp_path)
    second = lib.log_gap("a flat  spring", folder=tmp_path)
    assert first["logged"] and second["already_known"] and len(list(tmp_path.iterdir())) == 1
    assert "error" in lib.log_gap("a proven spring", folder=tmp_path)


QUERIES = {
    "role_chassis": lambda q: q.find_for_role(
        "chassis_frame",
        {"footprint_min_mm": [300, 400], "payload_kg_min": 5, "mount": "bolt_pattern"},
    ),
    "role_words": lambda q: q.find_for_role("something that rolls"),
    "role_nothing": lambda q: q.find_for_role("structural_rope"),
    "bad_constraint": lambda q: q.find_for_role("caster", {"colour": "red"}),
    "search_cart": lambda q: q.search_objects("kitchen trolley"),
    "fit": lambda q: q.check_fit("inline_84mm#seat_left", "motor_shaft_6mm_d"),
    "adapter_measure": lambda q: q.make_adapter("ikea_raskog#upright_left", "plate_m4_40"),
    "unknown_object": lambda q: q.get_object("flying carpet"),
}


@pytest.mark.parametrize("name", QUERIES)
def test_golden(lib, name, request):
    answer = QUERIES[name](lib)
    assert json.dumps(answer) == json.dumps(QUERIES[name](lib))
    answer = {k: v for k, v in answer.items() if k != "catalog_hash"}
    path = GOLDEN / f"{name}.json"
    if request.config.getoption("--update-golden"):
        GOLDEN.mkdir(exist_ok=True)
        path.write_text(json.dumps(answer, indent=1, ensure_ascii=False) + "\n")
    assert answer == json.loads(path.read_text())


def test_constraints(lib):
    def ids(role, **constraints):
        return {r["id"] for r in lib.find_for_role(role, constraints)["results"]}

    assert "obj.structure.ikea_raskog" in ids("chassis_frame", payload_kg_min=5)
    assert ids("chassis_frame", payload_kg_min=500) == set()
    assert ids("chassis_frame", footprint_min_mm=[900, 900]) == set()
    assert "obj.structure.ikea_raskog" not in ids("chassis_frame", kind="class")
    assert "error" in lib.find_for_role("caster", {"payload_kg_min": "a lot"})
    assert "error" in lib.find_for_role("caster", {"payload_kg_min": float("nan")})


def test_cli_json_equals_the_library(lib, dist, monkeypatch):
    from scavenger import cli

    monkeypatch.setattr(cli, "_library", lambda: lib)
    out = CliRunner().invoke(app, ["find-for-role", "spring arm", "--json"])
    assert json.loads(out.output) == lib.find_for_role("spring arm")
    out = CliRunner().invoke(app, ["get", "ikea_tertial"])
    assert json.loads(out.output) == lib.get_object("ikea_tertial")
