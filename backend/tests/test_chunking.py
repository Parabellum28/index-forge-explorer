from app.services.chunking import chunk_text


def test_short_text_is_a_single_chunk() -> None:
    assert chunk_text("short", chunk_size=800, overlap=120) == ["short"]


def test_chunks_use_800_characters_with_120_overlap() -> None:
    text = "abcdefghij" * 100  # 1000 characters
    chunks = chunk_text(text, chunk_size=800, overlap=120)

    assert len(chunks) == 2
    assert chunks[0] == text[:800]
    assert chunks[1] == text[680:]
    assert chunks[0][-120:] == chunks[1][:120]
