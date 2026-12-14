from pathlib import Path

import pdfplumber
import io

PDF_FILE_EXTENSION = ".pdf"
TEXT_FILE_EXTENSION = ".txt"
UTF8_ENCODING = "utf-8"

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_TEXT_CHARS = 50_000


def extract_text_from_upload(filename: str, data: bytes) -> str:
    """Extract text from uploaded file bytes, choosing by the filename's extension."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError(
            f"File too large ({len(data) / 1024 / 1024:.1f} MB). "
            f"Maximum is {MAX_UPLOAD_BYTES // 1024 // 1024} MB."
        )

    suffix = Path(filename).suffix.lower()

    if suffix == ".pdf":
        pages: list[str] = []
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                pages.append(page.extract_text() or "")
        text = "\n".join(pages)
    elif suffix == ".txt":
        text = data.decode("utf-8")
    else:
        raise Exception(
            f"Unsupported file type '{suffix}'. Only .pdf and .txt are supported."
        )

    text = text.strip()
    if not text:
        raise ValueError(f"No text could be extracted from: {filename}")
    if len(text) > MAX_TEXT_CHARS:
        text = text[:MAX_TEXT_CHARS]
    return text


def extract_text(file_path: str) -> str:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = path.suffix.lower()

    if extension == PDF_FILE_EXTENSION:
        text = _extract_from_pdf(path)
    elif extension == TEXT_FILE_EXTENSION:
        text = _extract_from_txt(path)
    else:
        raise Exception(f"Unsupported file type '{extension}'. Only .pdf and .txt are supported.")

    text = text.strip()
    if not text:
        raise ValueError(f"No text could be extracted from: {file_path}")
    if len(text) > MAX_TEXT_CHARS:
        text = text[:MAX_TEXT_CHARS]
    return text


# Extract text from every page of a text-based PDF
def _extract_from_pdf(path: Path) -> str:
    pages: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            pages.append(page_text)
    return "\n".join(pages)


# Read a plain-text file as UTF-8
def _extract_from_txt(path: Path) -> str:
    return path.read_text(encoding=UTF8_ENCODING)