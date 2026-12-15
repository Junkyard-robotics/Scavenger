"""Flag source links that no longer answer. It reports; it never edits a record.

Hosts whose terms refuse automated reading (config/ingest.yaml) are skipped and counted.
"""

from __future__ import annotations

import re
import sys
import time

import httpx

from scavenger.ingest.fetch import AGENT, Refused, check_host
from scavenger.project import ROOT

DEAD = {404, 410}


def links() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for folder in ("objects", "transformations", "vocab"):
        for path in sorted((ROOT / folder).rglob("*.yaml")):
            for url in re.findall(r"url: [\"']?(https?://[^\s\"',}]+)", path.read_text("utf-8")):
                found.setdefault(url, []).append(str(path.relative_to(ROOT)))
    return found


def main() -> int:
    dead, skipped, unclear = [], 0, 0
    every = links()
    with httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": AGENT}) as client:
        for url, files in every.items():
            try:
                check_host(url)
                status = client.head(url).status_code
                if status in DEAD or status == 405:
                    status = client.get(url).status_code
            except Refused:
                skipped += 1
                continue
            except httpx.HTTPError:
                status = 0
            if status in DEAD:
                dead.append((url, status, files))
            elif status >= 400 or status == 0:
                unclear += 1
            time.sleep(0.5)
    for url, status, files in dead:
        print(f"::warning::dead link ({status}) {url} in {', '.join(dict.fromkeys(files))}")
    print(f"{len(every)} links: {len(dead)} dead, {unclear} unclear, {skipped} not read by rule")
    return 0


if __name__ == "__main__":
    sys.exit(main())
