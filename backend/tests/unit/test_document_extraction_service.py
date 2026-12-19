import pytest

from app.services.document_extraction_service import extract_text


@pytest.mark.unit
def test_extract_text_reads_utf8_txt():
    pages = extract_text("notes.txt", b"\xef\xbb\xbfHello world")

    assert pages == [{"page": 1, "text": "Hello world"}]


@pytest.mark.unit
def test_extract_text_rejects_invalid_utf8_txt():
    with pytest.raises(ValueError, match="UTF-8"):
        extract_text("notes.txt", b"\xff\xfe\x00")


@pytest.mark.unit
def test_extract_text_rejects_nul_in_txt():
    with pytest.raises(ValueError, match="text document"):
        extract_text("notes.txt", b"hello\x00world")


@pytest.mark.unit
def test_extract_text_reads_pdf(sample_pdf_bytes):
    pages = extract_text("sample.pdf", sample_pdf_bytes)

    assert len(pages) == 1
    assert pages[0]["page"] == 1
    assert "Python is a programming language." in pages[0]["text"]


@pytest.mark.unit
def test_extract_text_rejects_pdf_without_pdf_header():
    with pytest.raises(ValueError, match="not a valid PDF"):
        extract_text("fake.pdf", b"plain text pretending to be a pdf")


@pytest.mark.unit
def test_extract_text_rejects_unsupported_extension():
    with pytest.raises(ValueError, match="Unsupported file format"):
        extract_text("notes.md", b"# Heading")


@pytest.mark.unit
def test_extract_txt():
    result = extract_text(
        "sample.txt",
        b"Python is a programming language.",
    )

    assert len(result) == 1
    assert result[0]["page"] == 1
    assert "Python" in result[0]["text"]


@pytest.mark.unit
def test_unsupported_file():
    with pytest.raises(ValueError):
        extract_text(
            "sample.docx",
            b"content",
        )
