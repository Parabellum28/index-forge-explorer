import pytest

from app.services.extraction import ExtractionError, extract_text
from tests.helpers import make_blank_pdf_bytes, make_docx_bytes, make_pdf_bytes


def test_extract_txt() -> None:
    assert extract_text(b"Hello   IndexForge\n\n", "txt") == "Hello IndexForge"


def test_extract_pdf() -> None:
    content = make_pdf_bytes("IndexForge PDF sample")
    assert "IndexForge PDF sample" in extract_text(content, "pdf")


def test_extract_docx() -> None:
    content = make_docx_bytes("IndexForge DOCX sample")
    assert extract_text(content, "docx") == "IndexForge DOCX sample"


def test_blank_pdf_has_no_extractable_text() -> None:
    assert extract_text(make_blank_pdf_bytes(), "pdf") == ""


def test_invalid_pdf_raises_extraction_error() -> None:
    with pytest.raises(ExtractionError, match="Failed to extract text from PDF"):
        extract_text(b"not-a-pdf", "pdf")


def test_invalid_docx_raises_extraction_error() -> None:
    with pytest.raises(ExtractionError, match="Failed to extract text from DOCX"):
        extract_text(b"not-a-docx", "docx")
