import pytest

from services.chunking import chunk_text, count_tokens

WORDS = " ".join(f"word{i}" for i in range(2000))


def test_empty_and_short_text():
    assert chunk_text("") == []
    assert chunk_text("   \n ") == []
    assert chunk_text("Just a short note.") == ["Just a short note."]


def test_chunks_never_exceed_500_tokens():
    chunks = chunk_text(WORDS, 500, 50)
    assert len(chunks) > 3
    assert all(count_tokens(c) <= 500 for c in chunks)


def test_exact_overlap_without_sentence_boundaries():
    chunks = chunk_text(WORDS, 500, 50)
    first, second = chunks[0].split(), chunks[1].split()
    assert first[-50:] == second[:50]


def test_all_content_is_covered():
    chunks = chunk_text(WORDS, 500, 50)
    seen = set()
    for c in chunks:
        seen.update(c.split())
    assert seen == set(WORDS.split())


def test_prefers_sentence_boundaries():
    sentence = "This is a complete sentence about retrieval systems. "
    text = sentence * 200
    for chunk in chunk_text(text, 500, 50)[:-1]:
        assert chunk.endswith(".")


def test_invalid_arguments():
    with pytest.raises(ValueError):
        chunk_text("x", 100, 100)
    with pytest.raises(ValueError):
        chunk_text("x", 0, 0)


def test_terminates_with_small_chunks():
    assert len(chunk_text(WORDS, 20, 19)) > 10
