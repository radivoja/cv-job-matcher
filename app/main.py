# app/main.py — FastAPI application
import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from openai import APITimeoutError, OpenAIError
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from sse_starlette.sse import EventSourceResponse

from app.config import setup_logging
from app.logging_buffer import log_buffer
from app.models.common import ErrorResponse
from app.reader.extractor import extract_text_from_upload
from app.reader.web_reader import fetch_job_text
from app.services.cv_parser import parse_cv
from app.services.job_parser import parse_job
from app.services.matcher import match
from app.models.match import MatchResult

logger = logging.getLogger("app.request")

STATIC_DIR = Path(__file__).parent / "static"

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app):
    from app.config import settings
    from app.llm.client import client

    key = settings.openai_api_key
    if not key or key.isspace():
        logger.error("OPENAI_API_KEY is not set — LLM calls will fail")
    elif not key.startswith("sk-"):
        logger.warning("OPENAI_API_KEY does not start with 'sk-' — may be invalid")
    else:
        try:
            await client.models.list()
            logger.info("OpenAI API key validated")
        except Exception as e:
            logger.warning("OpenAI API key check failed: %s", e)
    yield


app = FastAPI(
    title="CV-Job Matcher",
    description="Upload a CV and a job posting to see how well they match. "
                "Uses OpenAI to extract skills and compute a match score.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)
app.state.limiter = limiter

setup_logging()


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/ui/index.html")


app.mount("/ui", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'"
    return response


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.monotonic()
    method = request.method
    path = request.url.path
    client_ip = request.client.host if request.client else "unknown"

    logger.info("%s %s from %s", method, path, client_ip)
    response = await call_next(request)

    duration_ms = (time.monotonic() - start) * 1000
    logger.info("%s %s -> %d (%.0fms)", method, path, response.status_code, duration_ms)
    return response


def _error(status: int, error: str, detail: str) -> JSONResponse:
    return JSONResponse(status_code=status, content=ErrorResponse(error=error, detail=detail).model_dump())


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return _error(429, "rate_limited", "Too many requests. Try again later.")


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    messages = "; ".join(f"{'.'.join(str(l) for l in e['loc'])}: {e['msg']}" for e in exc.errors())
    return _error(422, "validation_error", messages)


@app.exception_handler(APITimeoutError)
async def timeout_error_handler(request: Request, exc: APITimeoutError) -> JSONResponse:
    return _error(504, "timeout", "LLM request timed out. Try again.")


@app.exception_handler(OpenAIError)
async def openai_error_handler(request: Request, exc: OpenAIError) -> JSONResponse:
    return _error(502, "llm_error", f"LLM request failed ({type(exc).__name__}).")


@app.get("/health", tags=["System"], summary="Health check")
def health():
    """Returns service status, LLM configuration, and model in use."""
    from app.config import settings
    return {
        "status": "ok",
        "llm_configured": bool(settings.openai_api_key),
        "model": settings.openai_model,
    }


@app.post("/match", response_model=MatchResult, tags=["Matching"], summary="Match CV against job file")
@limiter.limit("10/minute")
async def match_endpoint(
    request: Request,
    cv: UploadFile = File(..., description="CV file (PDF or .txt)"),
    job: UploadFile = File(..., description="Job posting file (PDF or .txt)"),
) -> MatchResult:
    """Upload a CV and a job posting file to get a match score, justification, and skill breakdown."""
    try:
        cv_text = extract_text_from_upload(cv.filename, await cv.read())
        job_text = extract_text_from_upload(job.filename, await job.read())
    except (Exception, ValueError) as e:
        return _error(400, "bad_input", str(e))

    cv_profile, job_posting = await asyncio.gather(
        parse_cv(cv_text), parse_job(job_text),
    )
    return await match(cv_profile, job_posting)


@app.post("/match-url", response_model=MatchResult, tags=["Matching"], summary="Match CV against job URL")
@limiter.limit("10/minute")
async def match_url_endpoint(
    request: Request,
    cv: UploadFile = File(..., description="CV file (PDF or .txt)"),
    job_url: str = Form(..., description="URL of the job posting page"),
) -> MatchResult:
    """Upload a CV and provide a job posting URL to get a match score, justification, and skill breakdown."""
    try:
        cv_text = extract_text_from_upload(cv.filename, await cv.read())
    except (Exception, ValueError) as e:
        return _error(400, "bad_input", str(e))

    try:
        job_text = fetch_job_text(job_url)
    except httpx.HTTPError as e:
        return _error(502, "fetch_error", f"Could not fetch job page: {e}")
    except ValueError as e:
        return _error(422, "invalid_url", str(e))

    cv_profile, job_posting = await asyncio.gather(
        parse_cv(cv_text), parse_job(job_text),
    )
    return await match(cv_profile, job_posting)


# --- Log viewer ---

@app.get("/logs", response_model=list[dict])
def get_logs():
    return list(log_buffer.records)


@app.get("/logs/stream")
async def stream_logs():
    async def event_generator():
        queue = log_buffer.subscribe()
        try:
            while True:
                entry = await queue.get()
                yield {"data": json.dumps(entry)}
        except asyncio.CancelledError:
            log_buffer.unsubscribe(queue)

    return EventSourceResponse(event_generator())


LOG_VIEWER_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>CV-Job Matcher — Logs</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { background: #0d1117; color: #c9d1d9; font-family: 'Consolas', 'Monaco', monospace; font-size: 13px; }
  header { background: #161b22; padding: 16px 24px; border-bottom: 1px solid #30363d; display: flex; align-items: center; justify-content: space-between; }
  header h1 { font-size: 16px; font-weight: 600; color: #f0f6fc; }
  .controls { display: flex; gap: 8px; align-items: center; }
  .controls select, .controls button { background: #21262d; color: #c9d1d9; border: 1px solid #30363d; border-radius: 6px; padding: 4px 10px; font-size: 12px; cursor: pointer; }
  .controls button:hover { background: #30363d; }
  .status { font-size: 11px; padding: 3px 8px; border-radius: 10px; }
  .status.connected { background: #1a7f37; color: #fff; }
  .status.disconnected { background: #da3633; color: #fff; }
  #log-container { padding: 12px 24px; overflow-y: auto; height: calc(100vh - 60px); }
  .log-entry { padding: 3px 0; display: flex; gap: 12px; border-bottom: 1px solid #21262d; }
  .log-entry:hover { background: #161b22; }
  .ts { color: #8b949e; min-width: 170px; }
  .level { min-width: 60px; font-weight: 600; }
  .level.INFO { color: #58a6ff; }
  .level.WARNING { color: #d29922; }
  .level.ERROR { color: #f85149; }
  .level.DEBUG { color: #8b949e; }
  .logger-name { color: #bc8cff; min-width: 140px; }
  .msg { color: #c9d1d9; }
  .empty { color: #484f58; text-align: center; padding: 40px; }
</style>
</head>
<body>
<header>
  <h1>CV-Job Matcher Logs</h1>
  <div class="controls">
    <select id="filter">
      <option value="ALL">All levels</option>
      <option value="DEBUG">DEBUG</option>
      <option value="INFO">INFO</option>
      <option value="WARNING">WARNING</option>
      <option value="ERROR">ERROR</option>
    </select>
    <button onclick="clearLogs()">Clear</button>
    <span id="status" class="status disconnected">disconnected</span>
  </div>
</header>
<div id="log-container"><div class="empty">Waiting for logs...</div></div>
<script>
const container = document.getElementById('log-container');
const statusEl = document.getElementById('status');
const filterEl = document.getElementById('filter');
let entries = [];
let autoScroll = true;

container.addEventListener('scroll', () => {
  autoScroll = container.scrollTop + container.clientHeight >= container.scrollHeight - 30;
});

function renderEntry(e) {
  const div = document.createElement('div');
  div.className = 'log-entry';
  div.dataset.level = e.level;
  div.innerHTML =
    '<span class="ts">' + esc(e.timestamp) + '</span>' +
    '<span class="level ' + e.level + '">' + e.level + '</span>' +
    '<span class="logger-name">' + esc(e.logger) + '</span>' +
    '<span class="msg">' + esc(e.message) + '</span>';
  return div;
}

function esc(s) { const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

function applyFilter() {
  const level = filterEl.value;
  document.querySelectorAll('.log-entry').forEach(el => {
    el.style.display = (level === 'ALL' || el.dataset.level === level) ? '' : 'none';
  });
}

filterEl.addEventListener('change', applyFilter);

function addEntry(e) {
  entries.push(e);
  if (container.querySelector('.empty')) container.innerHTML = '';
  container.appendChild(renderEntry(e));
  const level = filterEl.value;
  if (level !== 'ALL' && e.level !== level) container.lastChild.style.display = 'none';
  if (autoScroll) container.scrollTop = container.scrollHeight;
}

function clearLogs() { entries = []; container.innerHTML = '<div class="empty">Cleared.</div>'; }

fetch('/logs').then(r => r.json()).then(data => { data.forEach(addEntry); });

function connect() {
  const es = new EventSource('/logs/stream');
  es.onopen = () => { statusEl.textContent = 'live'; statusEl.className = 'status connected'; };
  es.onmessage = (ev) => { addEntry(JSON.parse(ev.data)); };
  es.onerror = () => {
    statusEl.textContent = 'disconnected'; statusEl.className = 'status disconnected';
    es.close();
    setTimeout(connect, 3000);
  };
}
connect();
</script>
</body>
</html>
"""


@app.get("/logs/view", response_class=HTMLResponse)
def log_viewer():
    return LOG_VIEWER_HTML
