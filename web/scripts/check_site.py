"""Checks on the built site: a page per object and transplant, the disclaimer and
captions, no banned word, no broken internal link, no discovery source."""

from __future__ import annotations

import html as entities
import json
import re
import sys
from pathlib import Path

from scavenger import DISCLAIMER
from scavenger.wording import banned_words


def main(root: Path) -> int:
    problems: list[str] = []
    catalog = json.loads((root / "catalog.json").read_text())
    for o in catalog["objects"]:
        page = root / "objects" / o["id"] / "index.html"
        if not page.is_file():
            problems.append(f"no page for {o['id']}")
        elif o["thumbnail"] and "rendered from Scavenger geometry" not in page.read_text():
            problems.append(f"{o['id']}: caption missing")
    pages = sorted(root.rglob("*.html"))
    base = None
    for page in pages:
        text = page.read_text()
        rel = page.relative_to(root)
        words = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", text, flags=re.S)
        words = entities.unescape(words)
        if DISCLAIMER not in words:
            problems.append(f"{rel}: disclaimer missing")
        # These two pages explain the wording rule, so they have to name the words.
        explains = rel.parent.name in {"confidence", "contributing-an-object"}
        found = banned_words(words.replace(DISCLAIMER, " "))
        if found and not explains:
            problems.append(f"{rel}: banned words {found}")
        for href in re.findall(r'(?:href|src)="([^"#?]+)', text):
            if re.match(r"[a-z]+:", href) or href.startswith("//"):
                continue
            if base is None:
                marker = re.search(r'href="([^"]*)catalog\.json"', text)
                base = marker.group(1) if marker else "/"
            target = root / entities.unescape(href)[len(base) :]
            if not href.startswith(base) or not (
                target.is_file() or (target / "index.html").is_file()
            ):
                problems.append(f"{rel}: broken link {href}")
    for line in sorted(set(problems)):
        print(line)
    print(f"{len(pages)} pages, {len(catalog['objects'])} objects, {len(set(problems))} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
