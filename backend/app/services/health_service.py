import logging
import platform
import time
from dataclasses import dataclass

import httpx
from sqlalchemy import func, select, text
from sqlmodel import Session

from app.config import get_settings
from app.models.conversation import Conversation
from app.models.memory import Memory
from app.models.message import Message
from app.models.user import User

logger = logging.getLogger(__name__)

LLM_HEALTH_TIMEOUT_SECONDS = 5.0

_PROCESS_STARTED_AT = time.monotonic()


@dataclass(frozen=True)
class DatabaseCheckResult:
    connected: bool
    latency_ms: float


@dataclass(frozen=True)
class LLMCheckResult:
    reachable: bool
    model_available: bool
    model: str
    latency_ms: float


@dataclass(frozen=True)
class ApplicationInfo:
    status: str
    name: str
    version: str
    environment: str
    python_version: str
    uptime_seconds: float


@dataclass(frozen=True)
class TableCounts:
    users: int
    conversations: int
    messages: int
    memories: int


def _elapsed_ms(started_at: float) -> float:
    return round((time.perf_counter() - started_at) * 1000, 2)


def check_database_connection(session: Session) -> DatabaseCheckResult:
    started_at = time.perf_counter()

    try:
        session.exec(text("SELECT 1"))
        connected = True
    except Exception:
        connected = False

    return DatabaseCheckResult(
        connected=connected,
        latency_ms=_elapsed_ms(started_at),
    )


def _model_is_available(configured_model: str, available_models: list[str]) -> bool:
    if configured_model in available_models:
        return True

    if ":" not in configured_model:
        return f"{configured_model}:latest" in available_models

    return False


async def check_llm_health() -> LLMCheckResult:
    settings = get_settings()
    started_at = time.perf_counter()

    try:
        async with httpx.AsyncClient(timeout=LLM_HEALTH_TIMEOUT_SECONDS) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:
        logger.warning("Ollama health check failed: %s", exc)
        return LLMCheckResult(
            reachable=False,
            model_available=False,
            model=settings.ollama_model,
            latency_ms=_elapsed_ms(started_at),
        )

    models_payload = payload.get("models", [])

    if not isinstance(models_payload, list):
        models_payload = []

    available_models = [
        item.get("name", "")
        for item in models_payload
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    ]

    return LLMCheckResult(
        reachable=True,
        model_available=_model_is_available(settings.ollama_model, available_models),
        model=settings.ollama_model,
        latency_ms=_elapsed_ms(started_at),
    )


def get_application_info() -> ApplicationInfo:
    settings = get_settings()

    return ApplicationInfo(
        status="healthy",
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        python_version=platform.python_version(),
        uptime_seconds=round(time.monotonic() - _PROCESS_STARTED_AT, 2),
    )


def get_table_counts(session: Session) -> TableCounts:
    def count(model: type) -> int:
        return session.scalar(select(func.count()).select_from(model)) or 0

    return TableCounts(
        users=count(User),
        conversations=count(Conversation),
        messages=count(Message),
        memories=count(Memory),
    )
