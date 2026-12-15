"""Ingest on pages written for the tests: evidence, conflicts, refusals, and no model."""

import json

import httpx
import pytest

from scavenger.ingest import identify, ingest, llm
from scavenger.ingest.fetch import Page, Refused, check_host, fetch
from scavenger.ingest.units import convert, quantity, series
from scavenger.models import ObjectRecord
from scavenger.project import ROOT

URL = "https://shop.example.org/caster"
PAGE = Page(URL, (ROOT / "tests/pages/conflict.html").read_text())


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    for name in (*llm.NEEDED, "SCAVENGER_LLM_URL"):
        monkeypatch.delenv(name, raising=False)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("84 mm", (84, "mm")),
        ("3,5 cm", (35, "mm")),
        ("1'200 g", (1200, "g")),
        ("1.2 kg", (1200, "g")),
        ("2.5 in (63.5 mm)", (63.5, "mm")),
        ("10 to 20 mm and 5 kg", None),
        ("about three", None),
    ],
)
def test_quantity(text, expected):
    assert quantity(text) == expected


def test_units_and_series():
    assert convert(1, "KGM") == (1000, "g")
    assert convert(1, "parsec") is None
    assert series("60 x 40 x 22 cm") == [600, 400, 220]
    assert series("60 x 40") is None


def test_conflict_is_recorded_and_nothing_is_made_up(tmp_path):
    result = ingest(URL, page=PAGE, drafts=tmp_path)
    record = ObjectRecord.model_validate(result["record"])
    assert record.review_status == "draft"
    assert record.mass_g.value == 400
    assert [c.value for c in record.mass_g.conflicts] == [450]
    assert result["conflicts"] == ["mass_g: 400 and 450 g"]
    assert record.properties["width_mm"].conflicts == []
    assert record.properties["outer_diameter_mm"].value == 63.5  # not the 8 mm axle
    assert record.properties["outer_diameter_mm"].conflicts == []
    assert record.properties["length_mm"].value == 70
    for value in (record.mass_g, record.price, *record.properties.values()):
        assert value.value is None or (value.basis and value.source.url == URL)
    assert "height: not found on the page" in result["missing"]
    assert result["model_stage"]["status"] == "not_evaluated"
    assert "height" in result["model_stage"]["skipped"]
    assert result["manuals"] == ["https://shop.example.org/sheets/ex60.pdf"]
    assert "must not be copied" not in (tmp_path / "example_ex_60/object.yaml").read_text()


def test_second_run_keeps_a_stronger_value(tmp_path):
    ingest(URL, page=PAGE, drafts=tmp_path)
    changed = Page(URL, PAGE.html.replace('"0.4"', '"0.9"'))
    again = ingest(URL, page=changed, drafts=tmp_path)
    assert again["record"]["mass_g"]["value"] == 400


def test_model_values_need_a_quote_from_the_page(tmp_path, monkeypatch):
    rows = [
        {"name": "height", "quote": "The fork is 80 mm high."},
        {"name": "thickness", "quote": "It is 4 mm thick."},
    ]
    monkeypatch.setenv("SCAVENGER_LLM_KEY", "x")
    monkeypatch.setenv("SCAVENGER_LLM_MODEL", "x")
    monkeypatch.setattr(llm, "ask", lambda *_: {"values": rows, "archetype": "caster"})
    result = ingest(URL, page=PAGE, drafts=tmp_path)
    assert result["record"]["properties"]["height_mm"]["value"] == 80
    assert "80 mm" in result["record"]["properties"]["height_mm"]["source"]["location"]
    assert "thickness_mm" not in result["record"]["properties"]
    assert result["model_stage"]["dropped"] == ["thickness"]
    assert result["record"]["archetype"] == "caster"
    assert result["record"].get("review_status", "draft") == "draft"


@pytest.mark.parametrize(
    "url", ["https://www.ikea.com/ch/de/p/x", "file:///etc/passwd", "ftp://a.b"]
)
def test_refused_addresses(url):
    with pytest.raises(Refused):
        check_host(url)


def test_private_addresses_are_refused():
    with pytest.raises(Refused, match="public"):
        fetch("http://127.0.0.1/product")


def client(routes):
    def answer(request):
        status, body, headers = routes.get(str(request.url), (404, "", {}))
        return httpx.Response(status, text=body, headers=headers)

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_robots_rules_are_respected():
    robots = "User-agent: *\nDisallow: /private"
    routes = {
        "https://a.example/robots.txt": (200, robots, {}),
        "https://a.example/ok": (200, "<h1>x</h1>", {}),
        "https://a.example/jump": (302, "", {"location": "/private/x"}),
        "https://b.example/robots.txt": (403, "", {}),
    }
    assert fetch("https://a.example/ok", client=client(routes)).html == "<h1>x</h1>"
    for url in ("https://a.example/private/x", "https://a.example/jump", "https://b.example/x"):
        with pytest.raises(Refused):
            fetch(url, client=client(routes))


def test_identify_without_a_model(tmp_path):
    photo = tmp_path / "a.jpg"
    photo.write_bytes(b"x")
    answer = identify([photo])
    assert answer["status"] == "not_evaluated"
    assert answer["missing"] == list(llm.NEEDED)
    assert answer["candidates"] == answer["created"] == []
    assert identify([tmp_path / "none.jpg"])["status"] == "error"


def test_identify_gives_at_most_five(tmp_path, monkeypatch):
    photo = tmp_path / "a.jpg"
    photo.write_bytes(b"x")
    seen = {}

    def post(url, **kwargs):
        seen.update(kwargs["json"], url=url)
        rows = [{"name": f"n{i}", "cues": "c", "extra": 1} for i in range(8)]
        return httpx.Response(
            200,
            json={"content": [{"type": "text", "text": json.dumps(rows)}]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setenv("SCAVENGER_LLM_KEY", "k")
    monkeypatch.setenv("SCAVENGER_LLM_MODEL", "some-model")
    monkeypatch.setattr(httpx, "post", post)
    answer = identify([photo])
    assert len(answer["candidates"]) == 5 and "extra" not in answer["candidates"][0]
    assert seen["model"] == "some-model" and seen["messages"][0]["content"][0]["type"] == "image"


def test_a_page_without_a_product_gives_no_draft(tmp_path):
    with pytest.raises(ValueError, match="no product data"):
        ingest(URL, page=Page(URL, "<h1>Welcome</h1><p>News</p>"), drafts=tmp_path)
    assert not list(tmp_path.iterdir())
