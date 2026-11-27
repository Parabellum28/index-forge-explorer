from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_service_status_and_version() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "IndexForge"
    assert payload["version"] == "0.1.0"
