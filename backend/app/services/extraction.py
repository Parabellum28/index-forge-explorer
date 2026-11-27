from io import BytesIO

import pymupdf
from docx import Document

from app.services.cleaning import clean_text


class ExtractionError(Exception):
    """Raised when a document cannot be parsed or has no extractable text."""


def extract_text(content: bytes, file_type: str) -> str:
    if file_type == "pdf":
        raw = _extract_pdf(content)
    elif file_type == "docx":
        raw = _extract_docx(content)
    elif file_type == "txt":
        raw = _extract_txt(content)
    else:
        raise ExtractionError(f"Unsupported file type: {file_type}")
    return clean_text(raw)


def _extract_txt(content: bytes) -> str:
    return content.decode("utf-8", errors="replace")


def _extract_pdf(content: bytes) -> str:
    try:
        document = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise ExtractionError("Failed to extract text from PDF.") from exc

    try:
        pages = [page.get_text("text") for page in document]
    finally:
        document.close()
    return "\n".join(pages)


def _extract_docx(content: bytes) -> str:
    try:
        document = Document(BytesIO(content))
    except Exception as exc:
        raise ExtractionError("Failed to extract text from DOCX.") from exc

    parts: list[str] = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)
