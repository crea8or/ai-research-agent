import pytest

from app.services.chunking_service import (
    clean_text,
    create_chunks,
    split_into_paragraphs,
    split_large_paragraph,
    split_text,
)


@pytest.mark.unit
def test_clean_text():

    result = clean_text("  Python  \n\n  is great  ")

    assert result == "Python\nis great"


@pytest.mark.unit
def test_split_text():

    text = "A" * 2500

    chunks = split_text(
        text,
        chunk_size=1000,
        overlap=200,
    )

    assert len(chunks) == 3
    assert len(chunks[0]) == 1000
    assert len(chunks[1]) == 1000


@pytest.mark.unit
def test_empty_text():

    assert split_text("") == []


@pytest.mark.unit
def test_invalid_overlap():

    with pytest.raises(ValueError):
        split_text(
            "Some text",
            chunk_size=100,
            overlap=100,
        )


# New tests for paragraph-aware splitting


@pytest.mark.unit
def test_split_into_paragraphs():

    text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."

    paragraphs = split_into_paragraphs(text)

    assert len(paragraphs) == 3
    assert paragraphs[0] == "First paragraph."
    assert paragraphs[1] == "Second paragraph."
    assert paragraphs[2] == "Third paragraph."


@pytest.mark.unit
def test_split_into_paragraphs_single():

    text = "Single paragraph without blank lines."

    paragraphs = split_into_paragraphs(text)

    assert len(paragraphs) == 1
    assert paragraphs[0] == "Single paragraph without blank lines."


@pytest.mark.unit
def test_split_into_paragraphs_empty():

    assert split_into_paragraphs("") == []


@pytest.mark.unit
def test_split_into_paragraphs_only_whitespace():

    assert split_into_paragraphs("\n\n\n") == []


# New tests for split_large_paragraph


@pytest.mark.unit
def test_split_large_paragraph_small():

    short = "This is a short paragraph."
    result = split_large_paragraph(short, chunk_size=1000)
    assert result == [short]


@pytest.mark.unit
def test_split_large_paragraph_big():

    long_sentence = "This is a very long sentence. " * 50
    result = split_large_paragraph(long_sentence, chunk_size=100)
    assert len(result) > 1


# New tests for create_chunks


@pytest.mark.unit
def test_create_chunks_basic():

    paragraphs = [
        "First paragraph with some content.",
        "Second paragraph with different content.",
        "Third paragraph with even more content to make it longer.",
    ]

    chunks = create_chunks(paragraphs, chunk_size=1000, overlap=200, min_chunk_size=100)

    assert len(chunks) > 0
    assert all(len(c) > 0 for c in chunks)


@pytest.mark.unit
def test_create_chunks_with_large_paragraph():

    single_para = [
        "A short paragraph.",
        "A very long paragraph with " + " ".join(["word"] * 200) + " more text.",
    ]

    chunks = create_chunks(
        single_para,
        chunk_size=100,
        overlap=20,
        min_chunk_size=10,
    )

    assert len(chunks) > 0


@pytest.mark.unit
def test_create_chunks_empty():

    assert create_chunks([], chunk_size=1000, overlap=200, min_chunk_size=100) == []


@pytest.mark.unit
def test_create_chunks_respects_max_size():

    # Create a paragraph that would create many chunks
    long_para = "A " * 500  # 500 words, will create many chunks
    paragraphs = [long_para]

    chunks = create_chunks(
        paragraphs,
        chunk_size=50,
        overlap=10,
        min_chunk_size=10,
    )

    # All chunks should respect the max size (mostly)
    for chunk in chunks:
        assert len(chunk) <= 60, f"Chunk exceeds max size: {len(chunk)}"


@pytest.mark.unit
def test_create_chunks_deterministic():

    paragraphs = [
        "First paragraph content here.",
        "Second paragraph with different content.",
        "Third paragraph to verify determinism.",
    ]

    chunks1 = create_chunks(
        paragraphs,
        chunk_size=100,
        overlap=20,
        min_chunk_size=10,
    )

    chunks2 = create_chunks(
        paragraphs,
        chunk_size=100,
        overlap=20,
        min_chunk_size=10,
    )

    assert chunks1 == chunks2


# New tests for overlap functionality


@pytest.mark.unit
def test_create_chunks_with_overlap():

    paragraphs = [
        "First paragraph with content that should span across chunks.",
        "Second paragraph with different content.",
    ]

    chunks = create_chunks(
        paragraphs,
        chunk_size=50,
        overlap=10,
        min_chunk_size=10,
    )

    assert len(chunks) > 0


@pytest.mark.unit
def test_overlap_not_exceed_chunk_size():

    paragraphs = [
        "A" * 200,
        "B" * 200,
    ]

    chunks = create_chunks(
        paragraphs,
        chunk_size=100,
        overlap=50,
        min_chunk_size=10,
    )

    # No chunk should exceed chunk_size + a small margin
    for chunk in chunks:
        assert len(chunk) <= 110, f"Chunk exceeds size: {len(chunk)}"


@pytest.mark.unit
def test_no_empty_chunks():

    paragraphs = [
        "First paragraph.",
        "Second paragraph.",
    ]

    chunks = create_chunks(
        paragraphs,
        chunk_size=100,
        overlap=20,
        min_chunk_size=10,
    )

    assert all(len(c) > 0 for c in chunks)


# New tests for sentence-aware splitting


@pytest.mark.unit
def test_split_large_paragraph_with_sentences():

    sentences = "Sentence one. Sentence two. Sentence three. Sentence four."
    result = split_large_paragraph(sentences, chunk_size=50)
    assert len(result) > 0


@pytest.mark.unit
def test_metadata_preservation_import():

    # Verify that the chunking service can produce chunks with proper structure
    # by checking that create_chunks returns strings that can be used as chunk content
    paragraphs = ["Short paragraph."]
    chunks = create_chunks(paragraphs, chunk_size=100, overlap=10, min_chunk_size=10)
    assert len(chunks) == 1
    assert isinstance(chunks[0], str)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
