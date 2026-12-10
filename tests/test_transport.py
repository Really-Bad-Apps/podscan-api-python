import httpx
import pytest

from podscan_api import (
    ActionLimitError,
    AuthenticationError,
    ConcurrencyLimitError,
    DailyLimitError,
    InvalidRequestError,
    NotFoundError,
    PerMinuteLimitError,
    PermissionDeniedError,
    PodscanClient,
    PodscanConfig,
    PodscanConfigError,
    PodscanTransportError,
    RequestSpec,
    ServerError,
    ServiceUnavailableError,
)
from podscan_api.transport import encode_params
from tests.conftest import TEST_API_KEY


def _json(status: int, body: object, headers: dict[str, str] | None = None) -> httpx.Response:
    return httpx.Response(status, json=body, headers=headers)


PER_MINUTE = {"message": "Slow down", "error": "per_minute_limit_exceeded", "retry_after": 7}
PER_DAY = {"message": "Daily limit", "error": "per_day_limit_exceeded", "retry_after": 3600}
CONCURRENCY = {
    "error": "concurrency_limit_exceeded",
    "message": "Too many",
    "limit": 20,
    "current": 21,
}


def test_sends_bearer_auth_and_user_agent(make_client) -> None:
    client, handler = make_client([_json(200, {"ok": True})])
    client.get("/categories")
    request = handler.requests[0]
    assert request.headers["Authorization"] == f"Bearer {TEST_API_KEY}"
    assert request.headers["User-Agent"].startswith("podscan-api-python/")
    assert str(request.url) == "https://podscan.fm/api/v1/categories"


def test_success_exposes_rate_limit_and_aliases(make_client) -> None:
    headers = {
        "X-RateLimit-Limit": "120",
        "X-RateLimit-Remaining": "119",
        "X-Podscan-Alias-Followed": "pd_old=pd_new",
    }
    client, _ = make_client([_json(200, {"podcast": {}}, headers)])
    response = client.get("/podcasts/pd_old")
    assert response.rate_limit.remaining == 119
    assert client.last_rate_limit.limit == 120
    assert response.aliases_followed[0].requested_id == "pd_old"
    assert response.aliases_followed[0].merged_into == "pd_new"


def test_non_json_body_is_returned_as_text(make_client) -> None:
    csv = httpx.Response(200, text="a,b\n1,2\n", headers={"Content-Type": "text/csv"})
    client, _ = make_client([csv])
    response = client.get("/podcasts/rankings", {"format": "csv"})
    assert response.data == "a,b\n1,2\n"
    assert not response.is_json


def test_encode_params() -> None:
    encoded = encode_params(
        {
            "query": "ai",
            "skip": None,
            "exclude_transcript": True,
            "has_guests": False,
            "podcast_ids": ["pd_1", "pd_2"],
            "indices[]": ["content", "commercial"],
            "empty": [],
        }
    )
    assert encoded == [
        ("query", "ai"),
        ("exclude_transcript", "true"),
        ("has_guests", "false"),
        ("podcast_ids", "pd_1,pd_2"),
        ("indices[]", "content"),
        ("indices[]", "commercial"),
    ]


@pytest.mark.parametrize(
    ("status", "body", "error_class"),
    [
        (400, {"message": "bad"}, InvalidRequestError),
        (401, {"message": "Unauthenticated."}, AuthenticationError),
        (403, {"error": "Premium feature"}, PermissionDeniedError),
        (404, {"message": "Not found"}, NotFoundError),
        (422, {"message": "invalid", "errors": {}}, InvalidRequestError),
        (429, PER_DAY, DailyLimitError),
        (
            429,
            {"error": "Rate limit exceeded. Limited to 5 per hour.", "remaining_hourly_limit": 0},
            ActionLimitError,
        ),
    ],
)
def test_error_mapping_without_retry(make_client, sleeper, status, body, error_class) -> None:
    client, handler = make_client([_json(status, body)])
    with pytest.raises(error_class) as caught:
        client.get("/anything")
    assert caught.value.status_code == status
    assert len(handler.requests) == 1
    assert sleeper.waits == []


def test_daily_limit_keeps_code_and_retry_after(make_client) -> None:
    client, _ = make_client([_json(429, PER_DAY, {"Retry-After": "3600"})])
    with pytest.raises(DailyLimitError) as caught:
        client.get("/episodes/recent")
    assert caught.value.error_code == "per_day_limit_exceeded"
    assert caught.value.retry_after_seconds == 3600


def test_per_minute_limit_is_retried_after_retry_after(make_client, sleeper) -> None:
    client, handler = make_client(
        [_json(429, PER_MINUTE, {"Retry-After": "7"}), _json(200, {"ok": True})]
    )
    response = client.get("/episodes/recent")
    assert response.data == {"ok": True}
    assert sleeper.waits == [7.0]
    assert len(handler.requests) == 2


def test_concurrency_limit_is_retried_even_for_post(make_client, sleeper) -> None:
    client, handler = make_client(
        [_json(429, CONCURRENCY, {"Retry-After": "1"}), _json(200, {"queued": True})]
    )
    response = client.request(RequestSpec(method="POST", path="/episodes/ep_1/reanalyze"))
    assert response.data == {"queued": True}
    assert sleeper.waits == [1.0]


def test_concurrency_limit_raises_when_retries_run_out(make_client, sleeper) -> None:
    client, _ = make_client([_json(429, CONCURRENCY, {"Retry-After": "1"})], max_retries=0)
    with pytest.raises(ConcurrencyLimitError) as caught:
        client.get("/episodes/recent")
    assert caught.value.error_code == "concurrency_limit_exceeded"
    assert sleeper.waits == []


def test_retries_give_up_after_max_retries(make_client, sleeper) -> None:
    responses = [_json(429, PER_MINUTE, {"Retry-After": "1"}) for _ in range(3)]
    client, handler = make_client(responses, max_retries=2)
    with pytest.raises(PerMinuteLimitError):
        client.get("/episodes/recent")
    assert len(handler.requests) == 3
    assert sleeper.waits == [1.0, 1.0]


def test_retry_after_longer_than_max_wait_is_not_waited(make_client, sleeper) -> None:
    client, handler = make_client(
        [_json(503, {"code": "trending_not_ready"}, {"Retry-After": "300"})]
    )
    with pytest.raises(ServiceUnavailableError) as caught:
        client.get("/topics/trending")
    assert caught.value.error_code == "trending_not_ready"
    assert caught.value.retry_after_seconds == 300
    assert sleeper.waits == []
    assert len(handler.requests) == 1


def test_server_error_retried_for_get_with_backoff(make_client, sleeper) -> None:
    client, _ = make_client([_json(500, {}), _json(502, {}), _json(200, {"ok": True})])
    assert client.get("/categories").data == {"ok": True}
    assert sleeper.waits == [1.0, 2.0]


def test_server_error_not_retried_for_post(make_client, sleeper) -> None:
    client, handler = make_client([_json(500, {"message": "boom"})])
    with pytest.raises(ServerError):
        client.request(RequestSpec(method="POST", path="/podcasts/pd_1/resummarize"))
    assert len(handler.requests) == 1
    assert sleeper.waits == []


def test_read_only_post_can_opt_into_retries(make_client, sleeper) -> None:
    client, _ = make_client([_json(500, {}), _json(200, {"episodes": []})])
    spec = RequestSpec(
        method="POST", path="/episodes/bulk", json_body={"episode_ids": ["ep_1"]}, idempotent=True
    )
    assert client.request(spec).data == {"episodes": []}
    assert sleeper.waits == [1.0]


def test_network_error_retried_then_raised(sleeper) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    config = PodscanConfig(api_key=TEST_API_KEY, max_retries=1)
    client = PodscanClient(
        config, http_client=httpx.Client(transport=httpx.MockTransport(handler)), sleeper=sleeper
    )
    with pytest.raises(PodscanTransportError):
        client.get("/categories")
    assert sleeper.waits == [1.0]


def test_team_id_resolution(make_client) -> None:
    client, _ = make_client([], team_id=None)
    assert client.team_id("te_given") == "te_given"
    with pytest.raises(PodscanConfigError):
        client.team_id()


def test_default_client_uses_configured_timeout() -> None:
    client = PodscanClient(PodscanConfig(api_key="k", timeout_seconds=12.0))
    try:
        assert client._transport._http.timeout.read == 12.0
    finally:
        client.close()
