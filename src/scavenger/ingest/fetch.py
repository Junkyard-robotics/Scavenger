"""Fetch one page: robots rules respected, refused hosts refused, no crawling."""

from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from scavenger.project import ROOT, read_yaml

AGENT = "scavenger-ingest"
MAX_BYTES = 8_000_000


class Refused(RuntimeError):
    """The page is not fetched, with the reason in words."""


@dataclass
class Page:
    url: str
    html: str


def _public(host: str) -> None:
    """Only public addresses: the URL may come from an agent."""
    try:
        found = {info[4][0] for info in socket.getaddrinfo(host, None)}
    except OSError as error:
        raise Refused(f"cannot resolve {host}") from error
    for address in found:
        if not ipaddress.ip_address(address.split("%")[0]).is_global:
            raise Refused(f"{host} is not a public address")


def check_host(url: str, root: Path = ROOT) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme not in {"http", "https"} or not host:
        raise Refused("only http and https addresses are read")
    for refused, why in read_yaml(root / "config" / "ingest.yaml")["refused_hosts"].items():
        if host == refused or host.endswith("." + refused):
            raise Refused(f"{refused} is not read automatically. {why}")
    return host


def _allowed(client: httpx.Client, url: str) -> None:
    parts = urlsplit(url)
    robots = RobotFileParser()
    try:
        answer = client.get(f"{parts.scheme}://{parts.netloc}/robots.txt", follow_redirects=False)
    except httpx.HTTPError as error:
        raise Refused(f"robots.txt could not be read ({type(error).__name__})") from error
    if answer.status_code in {401, 403} or answer.status_code >= 500:
        raise Refused(f"robots.txt answered {answer.status_code}")
    robots.parse(answer.text.splitlines() if answer.status_code == 200 else [])
    if not robots.can_fetch(AGENT, url):
        raise Refused("robots.txt does not allow this page")


def fetch(url: str, root: Path = ROOT, client: httpx.Client | None = None) -> Page:
    """One page, following at most five redirects, each checked like the first address."""
    own = client is None
    client = client or httpx.Client(timeout=30, headers={"User-Agent": AGENT})
    try:
        for _ in range(6):
            host = check_host(url, root)
            if own:
                _public(host)
            _allowed(client, url)
            with client.stream("GET", url, follow_redirects=False) as answer:
                if answer.is_redirect:
                    url = urljoin(url, answer.headers.get("location", ""))
                    continue
                if answer.status_code != 200:
                    raise Refused(f"the page answered {answer.status_code}")
                body = b""
                for chunk in answer.iter_bytes():
                    body += chunk
                    if len(body) > MAX_BYTES:
                        raise Refused("the page is too large")
                return Page(url, body.decode(answer.encoding or "utf-8", "replace"))
        raise Refused("too many redirects")
    except httpx.HTTPError as error:
        raise Refused(f"the page could not be read ({type(error).__name__})") from error
    finally:
        if own:
            client.close()


def saved_page(path: Path, url: str) -> Page:
    """A page a person saved. ``url`` is where they saved it from."""
    if not re.match(r"https?://", url):
        raise Refused("give the address the page was saved from")
    return Page(url, path.read_text(encoding="utf-8", errors="replace"))
