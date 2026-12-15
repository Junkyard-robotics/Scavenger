"""What a page states about a product: JSON-LD and microdata first, then spec tables."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin

import extruct
from selectolax.lexbor import LexborHTMLParser

from scavenger.ingest.units import convert, quantity, series

#: What a label in a spec table means, several languages of the two seed regions.
LABELS = (
    ("mass_g", "weight|mass|gewicht|poids"),
    ("length", "length|länge|longueur"),
    ("width", "width|breite|largeur"),
    ("height", "height|höhe|hauteur"),
    ("depth", "depth|tiefe|profondeur"),
    ("outer_diameter", r"diameter|durchmesser|diamètre|o\.?d\.?"),
    ("bore", r"bore|inner diameter|inside diameter|bohrung|innendurchmesser|i\.?d\.?"),
    ("thickness", "thickness|dicke|stärke|épaisseur"),
    ("size", "dimensions?|size|abmessungen|masse|maße"),
)
#: Words that still mean the product itself. 'Shaft diameter' or 'wire length' is another part.
WHOLE = "product|item|overall|total|net|netto|outer|outside|wheel|dry"
NOT_THE_PRODUCT = re.compile(
    r"packag|shipping|verpack|versand|carton|box |emball|max|load|capacity|gross", re.I
)


@dataclass
class Found:
    """One statement: the normalised value and the words it came from."""

    name: str
    value: float | str
    unit: str | None
    location: str


@dataclass
class Extract:
    title: str = ""
    identity: dict[str, str] = field(default_factory=dict)
    found: list[Found] = field(default_factory=list)
    manuals: list[str] = field(default_factory=list)
    text: str = ""
    is_product: bool = False  # the page says so in its structured data


def _products(node: Any) -> list[dict]:
    if isinstance(node, list):
        return [p for n in node for p in _products(n)]
    if not isinstance(node, dict):
        return []
    kinds = node.get("@type") or node.get("type") or []
    kinds = [kinds] if isinstance(kinds, str) else kinds
    mine = (
        [node]
        if any(str(k).rsplit("/", 1)[-1] in {"Product", "ProductGroup"} for k in kinds)
        else []
    )
    return mine + [p for v in node.values() if isinstance(v, dict | list) for p in _products(v)]


def _text(node: Any) -> str | None:
    if isinstance(node, list):
        node = node[0] if node else None
    if isinstance(node, dict):
        node = node.get("name") or node.get("@value")
    return " ".join(str(node).split()) if node not in (None, "") else None


def _amount(node: Any) -> tuple[float, str, str] | None:
    """(value, unit, original words) of a schema.org quantity."""
    if isinstance(node, list):
        node = node[0] if node else None
    if isinstance(node, dict):
        raw, unit = node.get("value"), node.get("unitCode") or node.get("unitText") or ""
        try:
            done = convert(float(str(raw).replace(",", ".")), str(unit))
        except ValueError:
            return None
        return (*done, f"{raw} {unit}") if done else None
    done = quantity(str(node)) if node else None
    return (*done, str(node)) if done else None


def _structured(data: dict[str, list], out: Extract) -> None:
    for syntax in ("json-ld", "microdata"):
        items = data.get(syntax, [])
        if syntax == "microdata":
            items = [
                {"@type": i.get("type"), **i.get("properties", {})}
                for i in items
                if isinstance(i, dict)
            ]
        for product in _products(items)[:1]:
            out.is_product = True
            for key, names in {
                "name": ("name",),
                "brand": ("brand", "manufacturer"),
                "sku": ("sku", "mpn"),
                "gtin": ("gtin13", "gtin", "gtin14", "gtin12", "gtin8"),
                "description": ("description",),
            }.items():
                value = next((t for n in names if (t := _text(product.get(n)))), None)
                if value:
                    out.identity.setdefault(key, value)
            for key, name in (
                ("weight", "mass_g"),
                ("width", "width"),
                ("height", "height"),
                ("depth", "depth"),
            ):
                if amount := _amount(product.get(key)):
                    value, unit, words = amount
                    if (name == "mass_g") == (unit == "g"):
                        out.found.append(Found(name, value, unit, f"{syntax}, {key}: '{words}'"))
            offers = product.get("offers")
            offer = offers[0] if isinstance(offers, list) and offers else offers
            offer = offer.get("properties", offer) if isinstance(offer, dict) else {}
            price, currency = (
                offer.get("price") or offer.get("lowPrice"),
                offer.get("priceCurrency"),
            )
            try:
                if price and currency:
                    out.found.append(
                        Found("price", float(str(price)), str(currency), f"{syntax}, offers")
                    )
            except ValueError:
                pass
            extra = product.get("additionalProperty") or []
            for item in extra if isinstance(extra, list) else [extra]:
                if isinstance(item, dict) and (label := _text(item.get("name"))):
                    _labelled(label, str(item.get("value", "")), f"{syntax}, {label}", out)


def _means(words: str, label: str) -> bool:
    plain = re.sub(r"[(\[].*?[)\]]", "", label).strip()
    return re.fullmatch(rf"(?:(?:{WHOLE})\s+)*(?:{words})", plain, re.I) is not None


def _labelled(label: str, words: str, where: str, out: Extract) -> None:
    if NOT_THE_PRODUCT.search(label) or len(label) > 60 or len(words) > 160:
        return
    name = next((n for n, pattern in LABELS if _means(pattern, label)), None)
    if name is None:
        return
    words = " ".join(words.split())
    if name == "size":
        sizes = series(words)
        for axis, size in zip(("length", "width", "height"), sizes or [], strict=False):
            out.found.append(Found(axis, size, "mm", f"{where}: '{words}'"))
        return
    # '85 (mm)' and 'Width (mm) | 85' put the unit in the label.
    unit = re.search(r"[(\[]\s*(mm|cm|m|in|g|kg|lb|oz)\s*[)\]]", label)
    done = quantity(words) or (quantity(f"{words} {unit.group(1)}") if unit else None)
    if done and (name == "mass_g") == (done[1] == "g"):
        out.found.append(Found(name, *done, f"{where}: '{words}'"))


def extract(html: str, url: str) -> Extract:
    out = Extract()
    try:
        _structured(
            extruct.extract(html, base_url=url, syntaxes=["json-ld", "microdata"], errors="ignore"),
            out,
        )
    except (ValueError, TypeError, AttributeError, KeyError) as error:
        out.identity["structured_data_error"] = type(error).__name__
    tree = LexborHTMLParser(html)
    if title := tree.css_first("title"):
        out.title = " ".join(title.text().split())
    for link in tree.css("a[href]"):
        href = link.attributes.get("href") or ""
        if re.search(r"\.pdf($|\?)", href, re.I):
            out.manuals.append(urljoin(url, href))
    out.manuals = list(dict.fromkeys(out.manuals))[:10]
    for row in tree.css("tr"):
        cells = [" ".join(c.text(separator=" ").split()) for c in row.css("th, td")]
        if len(cells) == 2 and all(cells):
            _labelled(cells[0].rstrip(":"), cells[1], f"table row '{cells[0].rstrip(':')}'", out)
    for terms in tree.css("dl"):
        names, texts = terms.css("dt"), terms.css("dd")
        if len(names) == len(texts):
            for dt, dd in zip(names, texts, strict=True):
                label = " ".join(dt.text(separator=" ").split()).rstrip(":")
                _labelled(label, dd.text(separator=" "), f"list entry '{label}'", out)
    for line in tree.css("li, p"):
        # Spec lists written as 'Diameter: 65 mm', one statement per line or <br>.
        for part in line.text(separator="\n").replace("\xa0", " ").split("\n"):
            label, colon, words = part.partition(":")
            if colon and words.strip():
                _labelled(label.strip(), words.strip(), f"line '{label.strip()}'", out)
    tree.strip_tags(["script", "style", "noscript", "svg"])
    out.text = " ".join((tree.body or tree.root).text(separator=" ").split()) if tree.root else ""
    heading = tree.css_first("h1")
    if "name" not in out.identity:
        out.identity["name"] = " ".join(heading.text().split()) if heading else out.title
    return out
