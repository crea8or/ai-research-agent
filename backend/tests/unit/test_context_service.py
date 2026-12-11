import pytest

from app.services.context_service import (
    estimate_tokens,
    select_context,
)


@pytest.mark.unit
def test_estimate_tokens():
    assert estimate_tokens("12345678") == 2


@pytest.mark.unit
def test_context_keeps_recent_messages():
    history = [
        {"role": "user", "content": "Old question"},
        {"role": "assistant", "content": "Old answer"},
        {"role": "user", "content": "Recent question"},
        {"role": "assistant", "content": "Recent answer"},
    ]

    result = select_context(history)

    assert result[-1]["content"] == "Recent answer"
    assert result[-2]["content"] == "Recent question"


@pytest.mark.unit
def test_context_preserves_message_order():
    history = [
        {"role": "user", "content": "Question 1"},
        {"role": "assistant", "content": "Answer 1"},
        {"role": "user", "content": "Question 2"},
    ]

    result = select_context(history)

    assert result == history
