"""The 40 questions. The floor is the first measured result; raise it, never lower it."""

from scavenger.benchmark import run
from scavenger.query import Library


def test_benchmark(dist):
    result = run(Library(dist))
    assert result["questions"] == 40
    assert result["right"] >= 38, [r for r in result["rows"] if not r["ok"]]
