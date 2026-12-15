"""Lengths to millimetres and masses to grams; the original string is kept by the caller."""

from __future__ import annotations

import re

LENGTH = {
    "mm": 1.0,
    "cm": 10.0,
    "m": 1000.0,
    "in": 25.4,
    "inch": 25.4,
    "inches": 25.4,
    '"': 25.4,
    "”": 25.4,
    "″": 25.4,
    "ft": 304.8,
}
MASS = {
    "mg": 0.001,
    "g": 1.0,
    "gram": 1.0,
    "grams": 1.0,
    "gr": 1.0,
    "kg": 1000.0,
    "lb": 453.59237,
    "lbs": 453.59237,
    "oz": 28.349523125,
}
#: UN/CEFACT codes used in schema.org data.
CODES = {
    "MMT": "mm",
    "CMT": "cm",
    "MTR": "m",
    "INH": "in",
    "FOT": "ft",
    "GRM": "g",
    "KGM": "kg",
    "LBR": "lb",
    "ONZ": "oz",
}
NUMBER = r"\d{1,3}(?:[',’ ]\d{3})+(?:\.\d+)?|\d+(?:[.,]\d+)?"
_UNITS = "|".join(sorted((re.escape(u) for u in {**LENGTH, **MASS}), key=len, reverse=True))
QUANTITY = re.compile(rf"(?<![\w.,/])({NUMBER})\s*({_UNITS})(?![\w])", re.I)
SERIES = re.compile(
    rf"({NUMBER})(?:\s*({_UNITS}))?\s*[x×*]\s*({NUMBER})(?:\s*({_UNITS}))?(?:\s*[x×*]\s*({NUMBER}))?\s*({_UNITS})?(?![\w])",
    re.I,
)


def number(text: str) -> float:
    text = text.strip()
    if re.fullmatch(r"\d{1,3}(?:[',’ ]\d{3})+(?:\.\d+)?", text):
        return float(re.sub(r"[',’ ]", "", text))
    return float(text.replace(",", "."))


def convert(value: float, unit: str) -> tuple[float, str] | None:
    """(value, 'mm' or 'g')"""
    unit = CODES.get(unit.strip(), unit.strip().lower().rstrip("."))
    for table, target in ((LENGTH, "mm"), (MASS, "g")):
        if unit in table:
            return round(value * table[unit], 3), target
    return None


def quantity(text: str) -> tuple[float, str] | None:
    """The quantity in a short string, or None when there is none or more than one reading."""
    found = {convert(number(n), u) for n, u in QUANTITY.findall(text)} - {None}
    if len(found) == 1:
        return found.pop()
    # '3.3 in (84 mm)': one size in two units. Keep the metric statement.
    metric = {
        convert(number(n), u)
        for n, u in QUANTITY.findall(text)
        if u.lower() in {"mm", "cm", "m", "g", "kg"}
    }
    kinds = {f[1] for f in found}
    if len(metric) == 1 and len(kinds) == 1:
        low, high = min(f[0] for f in found), max(f[0] for f in found)
        if high <= 1.05 * low:
            return metric.pop()
    return None


def series(text: str) -> list[float] | None:
    """Two or three lengths written as 'a x b x c unit', in millimetres."""
    match = SERIES.search(text)
    if not match:
        return None
    a, ua, b, ub, c, uc = match.groups()
    unit = uc or ub or ua
    if unit is None or convert(1, unit) is None or convert(1, unit)[1] != "mm":
        return None
    sizes = [(a, ua), (b, ub), *([(c, uc)] if c else [])]
    return [convert(number(n), u or unit)[0] for n, u in sizes]
