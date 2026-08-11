# app/reader/web_reader.py
import httpx
from bs4 import BeautifulSoup

# A polite, identifiable user-agent rather than pretending to be a browser.
USER_AGENT = "CVJobMatcher/1.0 (personal project)"

# Page furniture we don't want fed to the parser.
_NOISE_TAGS = ["script", "style", "nav", "header", "footer", "aside", "form", "noscript"]


def fetch_job_text(url: str) -> str:
    #Fetch a job-posting page and return its visible text
    response = httpx.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=20.0,
        follow_redirects=True,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Drop navigation, scripts, footers, etc. so only real content remains.
    for tag in soup(_NOISE_TAGS):
        tag.decompose()

    text = soup.get_text(separator="\n")

    # Collapse blank lines and trim whitespace.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    cleaned = "\n".join(lines)

    if not cleaned:
        raise ValueError(f"No text extracted from: {url}")
    return cleaned