"""Every generator at its reference and edge parameters gives valid, non-empty solids."""

import pytest

from scavenger.archetypes import GENERATORS, REFERENCE, MissingParam, Params, generate


def cases():
    for name, params in REFERENCE.items():
        for i, label in enumerate(("low", "reference", "high")):
            yield pytest.param(name, {k: v[i] for k, v in params.items()}, id=f"{name}-{label}")


@pytest.mark.parametrize(("name", "values"), cases())
def test_solids(name, values, vocab):
    geometry = generate(name, Params(values))
    parts = vocab.archetypes[name]["components"]
    for component, shape in geometry.solids.items():
        assert component in parts
        assert shape.volume > 0, component
        assert all(s.is_valid for s in shape.solids()), component
    for port in geometry.ports.values():
        assert abs(sum(a * b for a, b in zip(port.z, port.x, strict=True))) < 1e-9


def test_vocabulary_and_generators_agree(vocab):
    built = {a for a, spec in vocab.archetypes.items() if spec["generator"] == "built"}
    assert built == set(GENERATORS) == set(REFERENCE)
    for name in built:
        needed = {p for p, s in vocab.archetypes[name]["params"].items() if s.get("required")}
        assert needed == set(REFERENCE[name]), name


@pytest.mark.parametrize("name", sorted(REFERENCE))
def test_missing_required_parameter_raises(name):
    values = {k: v[1] for k, v in REFERENCE[name].items()}
    dropped = next(iter(values))
    values[dropped] = None
    with pytest.raises(MissingParam) as error:
        generate(name, Params(values))
    assert error.value.names == [dropped]
