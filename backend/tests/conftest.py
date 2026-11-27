from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.services.bm25 import reset_bm25_index
from app.services.vectordb import reset_chroma_client


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "data"
    monkeypatch.setenv("DATA_DIR", str(directory))
    get_settings.cache_clear()
    reset_chroma_client()
    reset_bm25_index()
    yield directory
    reset_chroma_client()
    reset_bm25_index()
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def mock_embedding_model(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeEmbeddingModel:
        def encode(self, sentences: list[str], convert_to_numpy: bool = True, **kwargs: object) -> np.ndarray:
            return np.ones((len(sentences), 384), dtype=np.float32)

    monkeypatch.setattr(
        "app.services.embeddings.get_embedding_model",
        lambda settings: FakeEmbeddingModel(),
    )


@pytest.fixture
def client(data_dir: Path) -> Iterator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client
