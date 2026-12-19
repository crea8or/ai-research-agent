import pytest

from app.services.chunking_service import (
    clean_text,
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
