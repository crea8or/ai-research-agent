import httpx

from app.config import get_settings
from app.services.prompt_service import build_messages

settings = get_settings()


# Instead of /api/generate, we will use Ollama's /api/chat endpoint
# because it supports structured message history and roles.
async def generate_response(history: list[dict]) -> str:
    url = f"{settings.ollama_base_url}/api/chat"

    payload = {
        "model": settings.ollama_model,
        "messages": build_messages(history),
        "stream": False,
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()

        result = response.json()

    return result["message"]["content"]
