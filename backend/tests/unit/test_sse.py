import pytest

from app.utils.sse import format_sse


@pytest.mark.unit
def test_format_sse():
    result = format_sse(
        "token",
        {"content": "Hello"},
    )

    assert result.startswith("event: token\n")
    assert 'data: {"content": "Hello"}' in result
    assert result.endswith("\n\n")


@pytest.mark.unit
def test_format_sse_unicode():
    result = format_sse(
        "token",
        {"content": "नमस्ते"},
    )

    assert "नमस्ते" in result
