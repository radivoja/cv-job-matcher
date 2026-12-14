# CV–Job Matcher

An AI harness that reads a CV and a job posting, extracts structured data from
each, and scores how well the candidate matches the role.

The input documents can be PDF or plain text (English), and the job posting can
also be given as a URL. The output is a match percentage with a short
justification and a breakdown of matched and missing skills.

## How it works

The pipeline runs in three stages, each backed by OpenAI structured outputs:

1. **Parse the CV** — raw text is turned into a validated `CVProfile`
   (skills, experience, seniority, education, languages).
2. **Parse the job** — the posting is turned into a `JobPosting` of the same
   shape, so the two objects line up field for field.
3. **Match** — the two structured objects are compared by the model
   (LLM-as-judge), producing a `MatchResult`: a 0–100 score, a justification,
   and matched / missing skills.

Parsing first means the final comparison happens on clean, structured data
rather than messy document text.

## Tech stack

- **Python**
- **FastAPI** — HTTP layer
- **Pydantic** — data models and validation
- **OpenAI API** — extraction and matching (structured outputs)
- **pdfplumber** — PDF text extraction
- **httpx** + **BeautifulSoup** — fetching a job page and extracting its text

## Project structure

```
cv-job-matcher/
├── app/
│   ├── models/        # Pydantic schemas: CVProfile, JobPosting, MatchResult
│   ├── reader/        # file (PDF / .txt) or job URL -> raw text
│   ├── services/      # cv_parser, job_parser, matcher (the OpenAI calls)
│   ├── prompts/       # extraction and matching prompts, kept out of the code
│   ├── llm/           # shared OpenAI client
│   ├── config.py      # settings loaded from .env
│   └── main.py        # FastAPI application
├── samples/           # sample CV and job files for local testing
├── tests/             # pytest suite (no OpenAI calls, no network)
├── .env               # OPENAI_API_KEY (not committed)
├── .env.example       # placeholder to copy
├── requirements.txt
└── requirements-dev.txt   # requirements.txt + pytest
```

## Setup

```bash
# 1. create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

# 2. install dependencies
pip install -r requirements.txt

# 3. configure your API key
copy .env.example .env          # then edit .env and set OPENAI_API_KEY
```

## Running

Start the API server from the project root:

```bash
uvicorn app.main:app --reload
```

The server runs at `http://127.0.0.1:8000`. Interactive API docs are available
at `http://127.0.0.1:8000/docs`, where you can upload files and try the
endpoint directly in the browser.

## API

### `POST /match`

Match a CV against a job posting.

- **Request:** multipart form with two files, `cv` and `job`
  (each a PDF or `.txt`).
- **Response:** a `MatchResult` JSON object.

Example with curl:

```bash
curl -X POST http://127.0.0.1:8000/match \
  -F "cv=@samples/sample_cv.txt" \
  -F "job=@samples/sample_job.txt"
```

Example response:

```json
{
  "match_percentage": 80,
  "justification": "Strong overlap in Python, FastAPI and LLM tooling; lacks LangChain.",
  "matched_skills": ["Python", "FastAPI", "OpenAI API"],
  "missing_skills": ["LangChain"]
}
```

### `POST /match-url`

Match a CV against a job posting fetched from a web page.

- **Request:** multipart form with a `cv` file (PDF or `.txt`) and a `job_url`
  text field.
- **Response:** a `MatchResult` JSON object, same shape as `/match`.
- **Errors:** `502` if the page cannot be fetched, `422` if the URL is not a
  public http(s) address or no text could be extracted from the page.

Only public pages are fetched: URLs that resolve to localhost or a private
network address are rejected, including when reached through a redirect.

```bash
curl -X POST http://127.0.0.1:8000/match-url \
  -F "cv=@samples/sample_cv.txt" \
  -F "job_url=https://example.com/jobs/llm-engineer"
```

### `GET /health`

Liveness check. Returns `{"status": "ok"}`.

### Errors

Both match endpoints return `400` for an unsupported or empty file and `502`
if a call to the OpenAI API fails.

## Testing

```bash
pip install -r requirements-dev.txt
```

```bash
pytest
```

The tests replace the OpenAI client and HTTP requests with fakes, so they need
no API key and no network access.

## Notes

- Scope is English, text-based documents (no OCR for scanned PDFs).
- `/match-url` reads the page's static HTML only, so job boards that render
  their content with JavaScript may return little or no text.
- Matching uses an LLM as judge. All three model calls run at temperature 0
  to keep results stable, but scores can still vary slightly between runs.
