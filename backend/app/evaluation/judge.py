import json

import httpx

from app.config import get_settings

settings = get_settings()


async def evaluate_response(
    question: str,
    reference_answer: str,
    generated_answer: str,
) -> dict:

    prompt = f"""
You are an AI response evaluator.

Evaluate the generated answer against the reference.

Question:
{question}

Reference answer:
{reference_answer}

Generated answer:
{generated_answer}

Evaluate:
1. Correctness
2. Relevance
3. Completeness

Return ONLY valid JSON in this format:

{{
    "correctness": 0,
    "relevance": 0,
    "completeness": 0,
    "reason": "Brief explanation"
}}

Scores must be integers from 1 to 5.

Do not reward unsupported claims.
"""

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.ollama_base_url}/api/chat",
            json={
                "model": settings.ollama_model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "format": "json",
                "options": {
                    "temperature": 0,
                    "num_predict": 300,
                },
            },
        )

        response.raise_for_status()

    content = response.json()["message"]["content"]

    result = json.loads(content)

    for metric in (
        "correctness",
        "relevance",
        "completeness",
    ):
        score = result.get(metric)

        if not isinstance(score, int) or not 1 <= score <= 5:
            raise ValueError(f"Invalid evaluation score: {metric}")

    if not isinstance(result.get("reason"), str):
        raise ValueError("Invalid evaluation explanation")

    return result
