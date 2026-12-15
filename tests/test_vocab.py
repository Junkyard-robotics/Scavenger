import yaml

from scavenger.models import ObjectRecord  # noqa: F401  (schemas import the models)
from scavenger.project import ROOT
from scavenger.roles import PREDICATES
from scavenger.schemas import write


def test_roles(vocab):
    assert len(vocab.roles) == 26
    for role in vocab.roles.values():
        assert set(role["required"] + role["supporting"]) <= PREDICATES.keys(), role["id"]
        assert set(role["realizes"]) <= set(vocab.library["mechanisms"])
        assert role["robot_port"] in vocab.ports


def test_ports_superset(vocab):
    library = [p for p in vocab.ports.values() if p["defined_by"] == "junkyard-library"]
    assert len(library) == 15
    for port in vocab.ports.values():
        mates = port.get("mates_with", [])
        for other in [mates] if isinstance(mates, str) else mates:
            assert other in vocab.ports or other == "tube_clamp", (port["type"], other)


def test_archetypes_refer_to_their_own_parts(vocab):
    assert len(vocab.archetypes) == 30
    for archetype in vocab.archetypes.values():
        parts = archetype["components"]
        for part in parts.values():
            assert set(part.get("includes", [])) <= parts.keys()
            assert set(part.get("dims", {}).values()) <= archetype["params"].keys()


def test_material_densities_have_a_source():
    for m in yaml.safe_load((ROOT / "vocab/materials.yaml").read_text())["materials"]:
        assert (m["density_kg_m3"] is None) or m["source"]["url"].startswith("https://")


def test_schemas_are_current():
    assert write(check=True) == []
