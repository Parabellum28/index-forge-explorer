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


def _upload_txt(client: TestClient, name: str, content: bytes) -> dict:
    response = client.post(
        UPLOAD_URL,
        files={"file": (name, content, "text/plain")},
    )
    assert response.status_code == 201
    return response.json()


def test_delete_document_removes_all_persisted_data(client: TestClient, data_dir: Path) -> None:
    payload = _upload_txt(client, "doomed.txt", b"delete me completely")
    document_id = payload["id"]

    originals = data_dir / "originals" / document_id
    assert originals.exists()
    assert (data_dir / "documents" / f"{document_id}.json").exists()
    assert (data_dir / "chunks" / f"{document_id}.json").exists()

    response = client.delete(f"{LIST_URL}/{document_id}")
    assert response.status_code == 204

    assert not originals.exists()
    assert not (data_dir / "documents" / f"{document_id}.json").exists()
    assert not (data_dir / "chunks" / f"{document_id}.json").exists()
    assert not (data_dir / "embeddings" / f"{document_id}.npy").exists()
    assert not (data_dir / "embeddings" / f"{document_id}.json").exists()

    listed = client.get(LIST_URL)
    assert listed.status_code == 200
    assert all(item["id"] != document_id for item in listed.json()["documents"])


def test_delete_document_removes_from_keyword_search(client: TestClient) -> None:
    payload = _upload_txt(client, "keyword-target.txt", b"zephyrquasar uniquekeyword")
    other = _upload_txt(client, "keyword-other.txt", b"unrelated content")

    before = client.post("/api/v1/search/keyword", json={"query": "uniquekeyword", "top_k": 5})
    assert before.status_code == 200
    assert any(m["document_id"] == payload["id"] for m in before.json()["results"])

    response = client.delete(f"{LIST_URL}/{payload['id']}")
    assert response.status_code == 204

    after = client.post("/api/v1/search/keyword", json={"query": "uniquekeyword", "top_k": 5})
    assert after.status_code == 200
    assert all(m["document_id"] != payload["id"] for m in after.json()["results"])
    assert any(m["document_id"] == other["id"] for m in after.json()["results"]) is False


def test_delete_missing_document_returns_404(client: TestClient) -> None:
    response = client.delete(f"{LIST_URL}/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_delete_does_not_affect_other_documents(client: TestClient, data_dir: Path) -> None:
    first = _upload_txt(client, "first.txt", b"alpha content")
    second = _upload_txt(client, "second.txt", b"beta content")

    response = client.delete(f"{LIST_URL}/{first['id']}")
    assert response.status_code == 204

    listed = client.get(LIST_URL)
    remaining = {item["id"] for item in listed.json()["documents"]}
    assert first["id"] not in remaining
    assert second["id"] in remaining
    assert (data_dir / "chunks" / f"{second['id']}.json").exists()
