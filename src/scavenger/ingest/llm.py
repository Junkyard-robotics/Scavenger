"""The only place a language model is called (V13).

Configured by environment; no model is named here. Without configuration every
call returns None and the stage reports itself as not evaluated.

    SCAVENGER_LLM_KEY    API key
    SCAVENGER_LLM_MODEL  model id
    SCAVENGER_LLM_URL    optional, an endpoint speaking the Anthropic Messages format
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
from pathlib import Path
from typing import Any

import httpx

DEFAULT_URL = "https://api.anthropic.com/v1/messages"
NEEDED = ("SCAVENGER_LLM_KEY", "SCAVENGER_LLM_MODEL")


def missing() -> list[str]:
    return [name for name in NEEDED if not os.environ.get(name)]


def ask(
    system: str, text: str, images: list[Path] = (), client: httpx.Client | None = None
) -> Any | None:
    """JSON answer of the configured model, or None when none is configured."""
    if missing():
        return None
    content: list[dict[str, Any]] = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": mimetypes.guess_type(p.name)[0] or "image/jpeg",
                "data": base64.b64encode(p.read_bytes()).decode(),
            },
        }
        for p in images
    ]
    content.append({"type": "text", "text": text})
    answer = (client or httpx).post(
        os.environ.get("SCAVENGER_LLM_URL") or DEFAULT_URL,
        timeout=120,
        headers={"x-api-key": os.environ["SCAVENGER_LLM_KEY"], "anthropic-version": "2023-06-01"},
        json={
            "model": os.environ["SCAVENGER_LLM_MODEL"],
            "max_tokens": 4000,
            "system": system + " Answer with one JSON value and nothing else.",
            "messages": [{"role": "user", "content": content}],
        },
    )
    answer.raise_for_status()
    words = "".join(b.get("text", "") for b in answer.json().get("content", []))
    match = re.search(r"[\[{].*[\]}]", words, re.S)
    if not match:
        raise ValueError("the model did not answer with JSON")
    return json.loads(match.group(0))
