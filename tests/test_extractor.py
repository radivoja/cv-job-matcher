import pytest

from app.reader.extractor import extract_text_from_upload


def _make_pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"

    xref_offset = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\n" % (len(objects) + 1)
    out += b"startxref\n%d\n%%%%EOF\n" % xref_offset
    return bytes(out)


def test_txt_upload_is_decoded_and_stripped():
    assert extract_text_from_upload("cv.txt", b"\n  Python developer  \n") == "Python developer"


def test_extension_check_is_case_insensitive():
    assert extract_text_from_upload("CV.TXT", b"hello") == "hello"


def test_pdf_upload_text_is_extracted():
    text = extract_text_from_upload("cv.pdf", _make_pdf("Senior Python Engineer"))
    assert "Senior Python Engineer" in text


def test_unsupported_extension_is_rejected():
    with pytest.raises(Exception, match="Unsupported file type"):
        extract_text_from_upload("cv.docx", b"data")


def test_empty_file_is_rejected():
    with pytest.raises(ValueError, match="No text could be extracted"):
        extract_text_from_upload("cv.txt", b"   \n ")
