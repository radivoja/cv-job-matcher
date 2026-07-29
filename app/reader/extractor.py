from pathlib import Path

import pdfplumber

PDF_FILE_EXTENSION = ".pdf"
TEXT_FILE_EXTENSION = ".txt"
UTF8_ENCODING = "utf-8"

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