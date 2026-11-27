"""BM25 keyword retrieval over persisted document chunks.

Tokenization lowercases text and strips punctuation while keeping technical
identifiers such as user_id, all-minilm-l6-v2, and dotted names.
The index is persisted under data/bm25 and rebuilt only when chunk files change.
"""

from __future__ import annotations

import hashlib
import math
import pickle
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rank_bm25 import BM25Okapi

from app.core.config import Settings
from app.schemas.documents import ChunkRecord
from app.services import storage

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", re.IGNORECASE)


class BM25Error(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class BM25Index:
    signature: str
    records: list[dict[str, Any]]
    tokenized: list[list[str]]
    model: BM25Okapi | None


_index_cache: dict[str, BM25Index] = {}


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def bm25_dir(settings: Settings) -> Path:
    path = storage.data_root(settings) / "bm25"
    path.mkdir(parents=True, exist_ok=True)
    return path


def bm25_index_path(settings: Settings) -> Path:
    return bm25_dir(settings) / "index.pkl"


def reset_bm25_index() -> None:
    _index_cache.clear()


def corpus_signature(settings: Settings) -> str:
    directory = storage.chunks_dir(settings)
    if not directory.exists():
        return "empty"
    parts: list[str] = []
    for path in sorted(directory.glob("*.json")):
        stat = path.stat()
        parts.append(f"{path.name}:{stat.st_mtime_ns}:{stat.st_size}")
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def rebuild_bm25_index(settings: Settings) -> BM25Index:
    """Rebuild from persisted chunks and write the local index file."""
    records: list[dict[str, Any]] = []
    tokenized: list[list[str]] = []
    for document in storage.list_document_records(settings):
        chunks = storage.load_chunk_records(settings, document.id) or []
        for chunk in chunks:
            records.append(_record(chunk))
            tokenized.append(tokenize(chunk.text))

    signature = corpus_signature(settings)
    model = _build_model(tokenized)
    index = BM25Index(signature=signature, records=records, tokenized=tokenized, model=model)
    _persist(settings, index)
    _index_cache[_cache_key(settings)] = index
    return index


def get_bm25_index(settings: Settings) -> BM25Index:
    """Return the current index, loading from disk or rebuilding only when needed."""
    signature = corpus_signature(settings)
    key = _cache_key(settings)
    cached = _index_cache.get(key)
    if cached is not None and cached.signature == signature:
        return cached

    disk = _load_disk(settings)
    if disk is not None and disk.signature == signature:
        if disk.tokenized and disk.model is None:
            disk.model = _build_model(disk.tokenized)
        _index_cache[key] = disk
        return disk

    return rebuild_bm25_index(settings)


def search_keywords(
    query: str,
    settings: Settings,
    *,
    top_k: int = 5,
    document_id: str | None = None,
) -> list[dict[str, Any]]:
    tokens = tokenize(query)
    if not tokens:
        return []

    index = get_bm25_index(settings)
    if index.model is None or not index.records:
        return []

    scores = index.model.get_scores(tokens)
    query_terms = set(tokens)
    ranked: list[tuple[float, int, int, dict[str, Any]]] = []
    for position, record in enumerate(index.records):
        if document_id and record["document_id"] != document_id:
            continue
        if not query_terms.intersection(index.tokenized[position]):
            continue
        term_frequency = sum(index.tokenized[position].count(term) for term in query_terms)
        ranked.append((float(scores[position]), term_frequency, position, record))

    ranked.sort(key=lambda item: (-item[0], -item[1], item[2]))
    matches: list[dict[str, Any]] = []
    for score, term_frequency, _position, record in ranked[:top_k]:
        reported = score if score > 0 else float(term_frequency)
        matches.append(
            {
                "chunk_id": record["chunk_id"],
                "document_id": record["document_id"],
                "filename": record["filename"],
                "chunk_index": record["chunk_index"],
                "text": record["text"],
                "score": reported,
            }
        )
    return matches


def _record(chunk: ChunkRecord) -> dict[str, Any]:
    return {
        "chunk_id": chunk.id,
        "document_id": chunk.document_id,
        "filename": chunk.filename,
        "chunk_index": chunk.chunk_index,
        "text": chunk.text,
    }


def _cache_key(settings: Settings) -> str:
    return str(bm25_index_path(settings).resolve())


def _persist(settings: Settings, index: BM25Index) -> None:
    payload = {
        "signature": index.signature,
        "records": index.records,
        "tokenized": index.tokenized,
    }
    bm25_index_path(settings).write_bytes(pickle.dumps(payload, protocol=pickle.HIGHEST_PROTOCOL))


def _load_disk(settings: Settings) -> BM25Index | None:
    path = bm25_index_path(settings)
    if not path.exists():
        return None
    try:
        payload = pickle.loads(path.read_bytes())
    except Exception:
        return None
    tokenized = list(payload.get("tokenized") or [])
    return BM25Index(
        signature=str(payload.get("signature") or ""),
        records=list(payload.get("records") or []),
        tokenized=tokenized,
        model=_build_model(tokenized),
    )


def _build_model(tokenized: list[list[str]]) -> BM25Okapi | None:
    if not tokenized:
        return None
    model = BM25Okapi(tokenized)
    # rank-bm25 can assign negative IDF on small corpora; use Lucene-style positive IDF.
    document_frequency: dict[str, int] = {}
    for frequencies in model.doc_freqs:
        for word in frequencies:
            document_frequency[word] = document_frequency.get(word, 0) + 1
    n = model.corpus_size
    for word, df in document_frequency.items():
        model.idf[word] = math.log(1 + (n - df + 0.5) / (df + 0.5))
    return model
