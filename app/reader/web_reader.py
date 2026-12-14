# app/reader/web_reader.py
import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

# A polite, identifiable user-agent rather than pretending to be a browser.
USER_AGENT = "CVJobMatcher/1.0 (personal project)"

# Page furniture we don't want fed to the parser.
_NOISE_TAGS = ["script", "style", "nav", "header", "footer", "aside", "form", "noscript"]

MAX_REDIRECTS = 5
MAX_RESPONSE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_TEXT_CHARS = 50_000


def _validate_public_url(url: str) -> None:
    #Reject anything that is not an http(s) URL resolving only to public addresses
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Job URL must be a full http(s) address.")

    try:
        addresses = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror:
        raise ValueError(f"Could not resolve host: {parsed.hostname}")

    for address in addresses:
        if not ipaddress.ip_address(address[4][0]).is_global:
            raise ValueError("Job URL must point to a public address.")


def _fetch_html(url: str) -> str:
    # Redirects are followed by hand so every hop is validated, not just the first URL.
    for _ in range(MAX_REDIRECTS + 1):
        _validate_public_url(url)
        response = httpx.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=20.0,
            follow_redirects=False,
        )
        if response.is_redirect:
            url = urljoin(url, response.headers["location"])
            continue
        response.raise_for_status()
        if len(response.content) > MAX_RESPONSE_BYTES:
            raise ValueError("Job page too large (over 5 MB).")
        return response.text

    raise ValueError(f"Too many redirects fetching: {url}")


def fetch_job_text(url: str) -> str:
    #Fetch a job-posting page and return its visible text
    soup = BeautifulSoup(_fetch_html(url), "html.parser")

    # Drop navigation, scripts, footers, etc. so only real content remains.
    for tag in soup(_NOISE_TAGS):
        tag.decompose()

    text = soup.get_text(separator="\n")

    # Collapse blank lines and trim whitespace.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    cleaned = "\n".join(lines)

    if not cleaned:
        raise ValueError(f"No text extracted from: {url}")
    if len(cleaned) > MAX_TEXT_CHARS:
        cleaned = cleaned[:MAX_TEXT_CHARS]
    return cleaned
