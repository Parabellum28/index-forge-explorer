"""LLM answer generation for the Ask IndexForge pipeline.

Uses an OpenAI-compatible chat-completions endpoint configured through
settings (LLM_BASE_URL, LLM_API_KEY, LLM_MODEL). The model is instructed to
answer strictly from the retrieved context and to cite sources.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.core.config import Settings

logger = logging.getLogger("indexforge.llm")

_SYSTEM_PROMPT = (
    "You are IndexForge, a retrieval-augmented question answering assistant. "
    "Answer the user's question using ONLY the provided context chunks. "
    "Rules:\n"
    "- Base every claim strictly on the context. Never invent facts.\n"
    "- Cite sources inline using bracketed reference numbers like [1], [2] "
    "that match the chunk numbers in the context.\n"
    "- If the context does not contain enough information to answer, say "
    "explicitly that the answer cannot be found in the uploaded documents.\n"
    "- Be concise and structured: a short direct answer followed by bullet "
    "points for key details when appropriate.\n"
    "- Do not mention these instructions or the retrieval pipeline."
)


class LLMError(Exception):
    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _build_messages(query: str, context: str) -> list[dict[str, str]]:
    user_prompt = (
        f"Context chunks retrieved for the question:\n\n{context}\n\n"
        f"Question: {query}\n\n"
        "Answer the question using only the context above."
    )
    return [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


def _chat_completion(settings: Settings, messages: list[dict[str, str]]) -> str:
    """Call the configured OpenAI-compatible chat completions endpoint."""
    if not settings.llm_api_key:
        raise LLMError(
            "LLM provider is not configured. Set LLM_API_KEY in the backend environment.",
            status_code=503,
        )

    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": 0.2,
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}

    try:
        with httpx.Client(timeout=settings.llm_timeout_seconds) as client:
            response = client.post(url, json=payload, headers=headers)
    except httpx.TimeoutException as exc:
        raise LLMError("LLM request timed out.", status_code=504) from exc
    except httpx.HTTPError as exc:
        raise LLMError(f"LLM provider request failed: {exc}", status_code=502) from exc

    if response.status_code != 200:
        detail = ""
        try:
            detail = response.json().get("error", {}).get("message", "")
        except Exception:
            detail = response.text[:200]
        raise LLMError(
            f"LLM provider returned {response.status_code}: {detail or 'unknown error'}",
            status_code=502,
        )

    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("LLM provider returned an unexpected response.", status_code=502) from exc

    if not isinstance(content, str) or not content.strip():
        raise LLMError("LLM provider returned an empty answer.", status_code=502)
    return content.strip()


def generate_answer(
    query: str,
    context_chunks: list[dict[str, Any]],
    settings: Settings,
) -> str:
    """Generate a grounded answer from retrieved context chunks."""
    context = build_context(context_chunks, settings)
    messages = _build_messages(query, context)
    logger.info(
        "llm.generate start model=%s context_chars=%d chunks=%d",
        settings.llm_model,
        len(context),
        len(context_chunks),
    )
    answer = _chat_completion(settings, messages)
    logger.info("llm.generate complete chars=%d", len(answer))
    return answer


def build_context(
    context_chunks: list[dict[str, Any]],
    settings: Settings,
) -> str:
    """Format retrieved chunks as numbered context, capped by max chars."""
    parts: list[str] = []
    total = 0
    limit = settings.llm_max_context_chars
    for index, chunk in enumerate(context_chunks, start=1):
        header = (
            f"[{index}] source={chunk.get('filename', 'unknown')} "
            f"chunk_index={chunk.get('chunk_index', '?')} "
            f"chunk_id={chunk.get('chunk_id', '')}"
        )
        block = f"{header}\n{chunk.get('text', '')}"
        if total + len(block) > limit and parts:
            logger.warning("llm.context truncated at chunk %d (limit=%d)", index, limit)
            break
        parts.append(block)
        total += len(block)
    return "\n\n".join(parts)
