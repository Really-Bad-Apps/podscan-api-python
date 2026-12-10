"""Shared fixtures. All HTTP is mocked with httpx.MockTransport; no live calls."""

from collections.abc import Callable

import httpx
import pytest

from podscan_api import PodscanClient, PodscanConfig

Handler = Callable[[httpx.Request], httpx.Response]

TEST_API_KEY = "test-key-not-real"


class SleepRecorder:
    """Stands in for time.sleep and records the requested waits."""

    def __init__(self) -> None:
        self.waits: list[float] = []

    def __call__(self, seconds: float) -> None:
        self.waits.append(seconds)


class RecordingHandler:
    """Replays queued responses in order and records every request."""

    def __init__(self, responses: list[httpx.Response]) -> None:
        self._responses = list(responses)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if not self._responses:
            raise AssertionError(f"Unexpected extra request: {request.method} {request.url}")
        return self._responses.pop(0)


@pytest.fixture
def sleeper() -> SleepRecorder:
    return SleepRecorder()


@pytest.fixture
def make_client(sleeper: SleepRecorder) -> Callable[..., tuple[PodscanClient, RecordingHandler]]:
    def factory(
        responses: list[httpx.Response], team_id: str | None = "te_test", max_retries: int = 3
    ) -> tuple[PodscanClient, RecordingHandler]:
        handler = RecordingHandler(responses)
        config = PodscanConfig(api_key=TEST_API_KEY, team_id=team_id, max_retries=max_retries)
        http_client = httpx.Client(transport=httpx.MockTransport(handler))
        return PodscanClient(config, http_client=http_client, sleeper=sleeper), handler

    return factory
