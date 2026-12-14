import httpx
import pytest

from app.reader import web_reader

# IP literals keep the tests off DNS; this one is a public address.
PUBLIC = "http://93.184.216.34"


def _response(url, status=200, text="", headers=None):
    return httpx.Response(status, text=text, headers=headers, request=httpx.Request("GET", url))


def _serve(monkeypatch, pages):
    requested = []

    def fake_get(url, **kwargs):
        requested.append(url)
        return pages[url]

    monkeypatch.setattr(web_reader.httpx, "get", fake_get)
    return requested


@pytest.mark.parametrize(
    "url",
    [
        "ftp://93.184.216.34/job",
        "file:///etc/passwd",
        "not a url",
        "http://127.0.0.1/",
        "http://localhost:8000/",
        "http://10.0.0.5/",
        "http://192.168.1.1/",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/",
    ],
)
def test_non_public_urls_are_rejected_without_a_request(monkeypatch, url):
    requested = _serve(monkeypatch, {})
    with pytest.raises(ValueError):
        web_reader.fetch_job_text(url)
    assert requested == []


def test_page_noise_is_stripped(monkeypatch):
    html = """
    <html><head><style>p { color: red }</style><script>track()</script></head>
    <body>
      <nav>Home | Jobs</nav>
      <main><h1>LLM Engineer</h1><p>  Python and FastAPI.  </p></main>
      <footer>Copyright</footer>
    </body></html>
    """
    url = f"{PUBLIC}/job"
    _serve(monkeypatch, {url: _response(url, text=html)})

    assert web_reader.fetch_job_text(url) == "LLM Engineer\nPython and FastAPI."


def test_page_without_text_is_rejected(monkeypatch):
    url = f"{PUBLIC}/job"
    _serve(monkeypatch, {url: _response(url, text="<html><script>app()</script></html>")})

    with pytest.raises(ValueError, match="No text extracted"):
        web_reader.fetch_job_text(url)


def test_relative_redirect_is_followed(monkeypatch):
    start, final = f"{PUBLIC}/old", f"{PUBLIC}/new"
    requested = _serve(
        monkeypatch,
        {
            start: _response(start, status=302, headers={"location": "/new"}),
            final: _response(final, text="<p>Moved posting</p>"),
        },
    )

    assert web_reader.fetch_job_text(start) == "Moved posting"
    assert requested == [start, final]


def test_redirect_to_private_address_is_blocked(monkeypatch):
    start = f"{PUBLIC}/job"
    requested = _serve(
        monkeypatch,
        {start: _response(start, status=302, headers={"location": "http://127.0.0.1/admin"})},
    )

    with pytest.raises(ValueError, match="public address"):
        web_reader.fetch_job_text(start)
    assert requested == [start]


def test_redirect_loop_gives_up(monkeypatch):
    url = f"{PUBLIC}/loop"
    requested = _serve(monkeypatch, {url: _response(url, status=302, headers={"location": url})})

    with pytest.raises(ValueError, match="Too many redirects"):
        web_reader.fetch_job_text(url)
    assert len(requested) == web_reader.MAX_REDIRECTS + 1


def test_http_error_status_is_raised(monkeypatch):
    url = f"{PUBLIC}/missing"
    _serve(monkeypatch, {url: _response(url, status=404)})

    with pytest.raises(httpx.HTTPStatusError):
        web_reader.fetch_job_text(url)
