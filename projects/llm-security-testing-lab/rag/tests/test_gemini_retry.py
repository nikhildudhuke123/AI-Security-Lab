import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from gemini_retry import generate_with_retry


class FakeModels:
    def __init__(self, outcomes):
        self.outcomes = iter(outcomes)
        self.calls = 0

    def generate_content(self, **kwargs):
        self.calls += 1
        outcome = next(self.outcomes)

        if isinstance(outcome, Exception):
            raise outcome

        return outcome


class FakeClient:
    def __init__(self, outcomes):
        self.models = FakeModels(outcomes)


def test_successful_generation_uses_one_attempt():
    expected = object()
    client = FakeClient([expected])

    result = generate_with_retry(
        client, "gemini-3.8-flash", "test prompt",
        sleep=lambda _: None,
    )

    assert result is expected
    assert client.models.calls == 1


@pytest.mark.parametrize("status", ["503", "504"])
def test_retryable_errors_retry_until_success(status):
    expected = object()
    client = FakeClient([
        RuntimeError(f"HTTP {status} temporary failure"),
        expected,
    ])
    waits = []

    result = generate_with_retry(
        client, "gemini-3.8-flash", "test prompt",
        sleep=waits.append,
    )

    assert result is expected
    assert client.models.calls == 2
    assert waits == [2]


def test_retry_exhaustion_stops_after_three_attempts():
    client = FakeClient([
        RuntimeError("503 unavailable"),
        RuntimeError("504 deadline exceeded"),
        RuntimeError("503 unavailable"),
    ])
    waits = []

    with pytest.raises(RuntimeError, match="503 unavailable"):
        generate_with_retry(
            client, "gemini-3.8-flash", "test prompt",
            sleep=waits.append,
        )

    assert client.models.calls == 3
    assert waits == [2, 4]


def test_non_retryable_error_is_not_retried():
    client = FakeClient([RuntimeError("400 invalid request")])
    waits = []

    with pytest.raises(RuntimeError, match="400 invalid request"):
        generate_with_retry(
            client, "gemini-3.8-flash", "test prompt",
            sleep=waits.append,
        )

    assert client.models.calls == 1
    assert waits == []


def test_invalid_attempt_count_is_rejected():
    client = FakeClient([])

    with pytest.raises(ValueError):
        generate_with_retry(
            client, "gemini-3.8-flash", "test prompt",
            max_attempts=0,
            sleep=lambda _: None,
        )

    assert client.models.calls == 0
