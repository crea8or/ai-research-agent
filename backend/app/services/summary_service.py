import httpx

from app.config import get_settings

settings = get_settings()


def build_summary_prompt(transcript: str, previous_summary: str | None = None) -> str:
    previous = ""

    if previous_summary:
        previous = (
            "A previous summary already exists. Merge it with the new messages "
            "below and keep every fact, preference, and decision it contains:\n"
            f"{previous_summary}\n\n"
        )

    return (
        "Summarize this conversation for future reference.\n\n"
        "Preserve:\n"
        "- Important facts\n"
        "- User preferences\n"
        "- Decisions\n"
        "- Unresolved questions\n"
        "- Relevant technical context\n\n"
        f"{previous}"
        "Do not invent information.\n\n"
        "Conversation:\n"
        f"{transcript}\n\n"
        "Return a concise factual summary.\n"
    )


async def summarize_conversation(
    messages: list[dict],
    previous_summary: str | None = None,
) -> str:
    transcript = "\n".join(
        f"{message['role']}: {message['content']}" for message in messages
    )

    prompt = build_summary_prompt(transcript, previous_summary)

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.ollama_base_url}/api/chat",
            json={
                "model": settings.ollama_model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {
                    "num_ctx": 8192,
                    "num_predict": 500,
                },
            },
        )

        response.raise_for_status()

    return response.json()["message"]["content"]
