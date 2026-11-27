from app.services.cleaning import clean_text


def test_clean_text_normalizes_whitespace_and_blank_lines() -> None:
    raw = "Hello,\r\n\r\n\n   world.\tIndexForge   RAG\n\n"
    assert clean_text(raw) == "Hello,\nworld. IndexForge RAG"
