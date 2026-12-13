import httpx

from app.config import get_settings

settings = get_settings()


async def summarize_conversation(
    messages: list[dict],
) -> str:

    transcript = "\n".join(
        f"{message['role']}: {message['content']}" for message in messages
    )

    prompt = f"""
Summarize this conversation for future reference.

Preserve:
- Important facts
- User preferences
- Decisions
- Unresolved questions
- Relevant technical context

Do not invent information.

Conversation:
{transcript}

Return a concise factual summary.
"""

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
