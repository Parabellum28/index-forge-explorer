from pathlib import Path

from fastapi.testclient import TestClient

from tests.helpers import make_blank_pdf_bytes, make_docx_bytes, make_pdf_bytes

UPLOAD_URL = "/api/v1/documents/upload"
LIST_URL = "/api/v1/documents"


def test_upload_txt_and_list_documents(client: TestClient, data_dir: Path) -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("notes.txt", b"IndexForge ingestion test", "text/plain")},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["filename"] == "notes.txt"
    assert payload["file_type"] == "txt"
    assert payload["chunk_count"] == 1
    assert payload["chunks"][0]["chunk_index"] == 0
    assert payload["chunks"][0]["total_chunks"] == 1
    assert payload["chunks"][0]["document_id"] == payload["id"]
    assert payload["chunks"][0]["filename"] == "notes.txt"
    assert payload["chunks"][0]["text"] == "IndexForge ingestion test"

    original = data_dir / "originals" / payload["id"] / "notes.txt"
    assert original.read_bytes() == b"IndexForge ingestion test"
    assert (data_dir / "documents" / f"{payload['id']}.json").exists()
    assert (data_dir / "chunks" / f"{payload['id']}.json").exists()

    listed = client.get(LIST_URL)
    assert listed.status_code == 200
    documents = listed.json()["documents"]
    assert len(documents) == 1
    assert documents[0]["id"] == payload["id"]
    assert documents[0]["filename"] == "notes.txt"
    assert documents[0]["chunk_count"] == 1


def test_upload_pdf_and_docx(client: TestClient) -> None:
    pdf_response = client.post(
        UPLOAD_URL,
        files={"file": ("paper.pdf", make_pdf_bytes("PDF body text"), "application/pdf")},
    )
    docx_response = client.post(
        UPLOAD_URL,
        files={
            "file": (
                "brief.docx",
                make_docx_bytes("DOCX body text"),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert pdf_response.status_code == 201
    assert "PDF body text" in pdf_response.json()["chunks"][0]["text"]
    assert docx_response.status_code == 201
    assert docx_response.json()["chunks"][0]["text"] == "DOCX body text"

    listed = client.get(LIST_URL)
    assert listed.status_code == 200
    assert {item["file_type"] for item in listed.json()["documents"]} == {"pdf", "docx"}


def test_rejects_invalid_extension(client: TestClient) -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("malware.exe", b"binary", "application/octet-stream")},
    )
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]


def test_rejects_empty_file(client: TestClient) -> None:
    response = client.post(UPLOAD_URL, files={"file": ("empty.txt", b"", "text/plain")})
    assert response.status_code == 400
    assert "Empty files" in response.json()["detail"]


def test_rejects_file_over_10mb(client: TestClient) -> None:
    oversized = b"a" * (10 * 1024 * 1024 + 1)
    response = client.post(
        UPLOAD_URL,
        files={"file": ("big.txt", oversized, "text/plain")},
    )
    assert response.status_code == 413
    assert "10 MB" in response.json()["detail"]


def test_blank_pdf_does_not_claim_ocr(client: TestClient) -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("scan.pdf", make_blank_pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "OCR" in detail
    assert "not OCR-processed" in detail
