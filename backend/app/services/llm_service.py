import json

import httpx

from app.config import get_settings
from app.schemas.llm import LLMResult, LLMUsage
from app.services.context_service import select_context
from app.services.prompt_service import build_messages

settings = get_settings()


async def stream_response(
    history: list[dict], summary: str | None = None, memories: list[str] | None = None
):
    payload = {
        "model": settings.ollama_model,
        "messages": build_messages(
            select_context(history),
            summary,
            memories,
        ),
        "stream": True,
        "options": {
            "num_ctx": 8192,
            "num_predict": 1024,
        },
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream(
            "POST",
            f"{settings.ollama_base_url}/api/chat",
            json=payload,
        ) as response:
            response.raise_for_status()

            async for line in response.aiter_lines():
                if not line:
                    continue

                chunk = json.loads(line)

                if chunk.get("error"):
                    raise RuntimeError(chunk["error"])

                content = chunk.get("message", {}).get("content")

                if content:
                    yield {
                        "type": "token",
                        "content": content,
                    }

                if chunk.get("done"):
                    yield {
                        "type": "usage",
                        "prompt_tokens": chunk.get("prompt_eval_count", 0),
                        "completion_tokens": chunk.get("eval_count", 0),
                    }


# Instead of /api/generate, we will use Ollama's /api/chat endpoint
# because it supports structured message history and roles.
async def generate_response(
    history: list[dict],
    summary: str | None = None,
    memories: list[str] | None = None,
) -> LLMResult:
    url = f"{settings.ollama_base_url}/api/chat"

    payload = {
        "model": settings.ollama_model,
        "messages": build_messages(select_context(history), summary, memories),
        "stream": False,
        "options": {
            "num_ctx": 8192,
            "num_predict": 1024,
        },
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()

        result = response.json()

    prompt_tokens = result.get("prompt_eval_count", 0)
    completion_tokens = result.get("eval_count", 0)

    return LLMResult(
        content=result["message"]["content"],
        usage=LLMUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        ),
    )
