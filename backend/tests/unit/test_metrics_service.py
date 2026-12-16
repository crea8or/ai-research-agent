import pytest

from app.services import metrics_service


@pytest.fixture(autouse=True)
def reset_metrics():
    metrics_service.reset_metrics()
    yield
    metrics_service.reset_metrics()


@pytest.mark.unit
def test_initial_snapshot_is_empty():
    snapshot = metrics_service.get_metrics_snapshot()

    assert snapshot.chat_requests == 0
    assert snapshot.chat_errors == 0
    assert snapshot.average_latency_ms == 0.0
    assert snapshot.prompt_tokens == 0
    assert snapshot.completion_tokens == 0
    assert snapshot.total_tokens == 0
    assert snapshot.summarization_failures == 0


@pytest.mark.unit
def test_record_success_accumulates_tokens_and_latency():
    metrics_service.record_chat_success(100.0, 10, 5)
    metrics_service.record_chat_success(300.0, 20, 10)

    snapshot = metrics_service.get_metrics_snapshot()

    assert snapshot.chat_requests == 2
    assert snapshot.chat_errors == 0
    assert snapshot.average_latency_ms == 200.0
    assert snapshot.prompt_tokens == 30
    assert snapshot.completion_tokens == 15
    assert snapshot.total_tokens == 45


@pytest.mark.unit
def test_record_error_and_summarization_failure():
    metrics_service.record_chat_success(50.0, 4, 2)
    metrics_service.record_chat_error(150.0)
    metrics_service.record_summarization_failure()

    snapshot = metrics_service.get_metrics_snapshot()

    assert snapshot.chat_requests == 2
    assert snapshot.chat_errors == 1
    assert snapshot.average_latency_ms == 100.0
    assert snapshot.prompt_tokens == 4
    assert snapshot.completion_tokens == 2
    assert snapshot.total_tokens == 6
    assert snapshot.summarization_failures == 1


@pytest.mark.unit
def test_reset_metrics_clears_state():
    metrics_service.record_chat_success(100.0, 10, 5)
    metrics_service.record_chat_error(50.0)
    metrics_service.record_summarization_failure()

    metrics_service.reset_metrics()
    snapshot = metrics_service.get_metrics_snapshot()

    assert snapshot.chat_requests == 0
    assert snapshot.chat_errors == 0
    assert snapshot.average_latency_ms == 0.0
    assert snapshot.prompt_tokens == 0
    assert snapshot.completion_tokens == 0
    assert snapshot.total_tokens == 0
    assert snapshot.summarization_failures == 0
