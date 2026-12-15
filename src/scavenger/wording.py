"""Wording rules of doc 04 section 6 (invariants S8 and S12)."""

from __future__ import annotations

import re

from scavenger import DISCLAIMER

BANNED = re.compile(r"\b(tested|proven|validated|verified|safe|certified)\b", re.I)
_URL = re.compile(r"https?://\S+")


def banned_words(text: str) -> list[str]:
    """Banned words in a text, ignoring the disclaimer itself and web addresses."""
    cleaned = _URL.sub(" ", text.replace(DISCLAIMER, " "))
    return sorted({m.group(0).lower() for m in BANNED.finditer(cleaned)})
