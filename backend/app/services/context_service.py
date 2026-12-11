from app.services.prompt_service import SYSTEM_PROMPT

CONTEXT_LIMIT = 8192  # Adjust this value based on your model's context window size
OUTPUT_RESERVE = 1024  # Reserve tokens for the model's output
SAFETY_MARGIN = 512  # Safety margin to avoid hitting the context limit

CHARS_PER_TOKEN = 4  # Average number of characters per token


def estimate_tokens(text: str) -> int:
    return (len(text) + CHARS_PER_TOKEN - 1) // CHARS_PER_TOKEN


def select_context(history: list[dict]) -> list[dict]:
    """
    Selects a subset of the conversation history
    that fits within the model's context window.
    """
    available_tokens = (
        CONTEXT_LIMIT - OUTPUT_RESERVE - SAFETY_MARGIN - estimate_tokens(SYSTEM_PROMPT)
    )

    selected = []
    used_tokens = 0

    for message in reversed(history):
        message_tokens = estimate_tokens(message["content"])
        if used_tokens + message_tokens > available_tokens:
            break
        selected.append(message)
        used_tokens += message_tokens

    return list(reversed(selected))
