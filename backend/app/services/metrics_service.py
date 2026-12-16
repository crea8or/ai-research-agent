import threading
from dataclasses import dataclass


@dataclass(frozen=True)
class MetricsSnapshot:
    chat_requests: int
    chat_errors: int
    average_latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    summarization_failures: int


@dataclass
class _MetricsState:
    chat_requests: int = 0
    chat_errors: int = 0
    latency_total_ms: float = 0.0
    latency_samples: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    summarization_failures: int = 0


_lock = threading.Lock()
_state = _MetricsState()


def record_chat_success(
    latency_ms: float,
    prompt_tokens: int,
    completion_tokens: int,
) -> None:
    with _lock:
        _state.chat_requests += 1
        _state.latency_total_ms += latency_ms
        _state.latency_samples += 1
        _state.prompt_tokens += prompt_tokens
        _state.completion_tokens += completion_tokens
        _state.total_tokens += prompt_tokens + completion_tokens


def record_chat_error(latency_ms: float) -> None:
    with _lock:
        _state.chat_requests += 1
        _state.chat_errors += 1
        _state.latency_total_ms += latency_ms
        _state.latency_samples += 1


def record_summarization_failure() -> None:
    with _lock:
        _state.summarization_failures += 1


def get_metrics_snapshot() -> MetricsSnapshot:
    with _lock:
        average_latency_ms = (
            _state.latency_total_ms / _state.latency_samples
            if _state.latency_samples
            else 0.0
        )
        return MetricsSnapshot(
            chat_requests=_state.chat_requests,
            chat_errors=_state.chat_errors,
            average_latency_ms=round(average_latency_ms, 2),
            prompt_tokens=_state.prompt_tokens,
            completion_tokens=_state.completion_tokens,
            total_tokens=_state.total_tokens,
            summarization_failures=_state.summarization_failures,
        )


def reset_metrics() -> None:
    global _state

    with _lock:
        _state = _MetricsState()
