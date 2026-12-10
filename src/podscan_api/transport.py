"""HTTP layer: authentication, parameter encoding, retries and response decoding.

Retry policy (bounded by PodscanConfig.max_retries and max_retry_wait_seconds):
- 429 per-minute and concurrency limits: retried for any method. A rejected
  request did nothing, so retrying a write is safe.
- 429 daily limit and per-action caps: never retried.
- 503 (data being prepared): retried for idempotent requests.
- Other 5xx and network errors: retried for idempotent requests only.
"""

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

import httpx

from podscan_api.config import PodscanConfig
from podscan_api.errors import build_api_error, decode_body
from podscan_api.exceptions import (
    ConcurrencyLimitError,
    PerMinuteLimitError,
    PodscanAPIError,
    PodscanError,
    PodscanTransportError,
    ServerError,
    ServiceUnavailableError,
)
from podscan_api.responses import ALIAS_HEADER, AliasFollowed, ApiResponse, RateLimitInfo

Sleeper = Callable[[float], None]

_BASE_BACKOFF_SECONDS = 1.0


@dataclass(frozen=True)
class RequestSpec:
    """One API call. path is relative to the base URL, e.g. "/podcasts/pd_123".

    idempotent defaults to True for GET; set it for read-only POSTs such as
    /episodes/bulk or /podcasts/batch-probe so they get the full retry policy.
    """

    method: str
    path: str
    params: Mapping[str, Any] = field(default_factory=dict)
    json_body: Any = None
    idempotent: bool | None = None
    timeout_seconds: float | None = None

    @property
    def is_idempotent(self) -> bool:
        if self.idempotent is not None:
            return self.idempotent
        return self.method.upper() == "GET"


def _encode_value(value: Any) -> Any:
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def encode_params(params: Mapping[str, Any]) -> list[tuple[str, Any]]:
    """Encode query parameters the way Podscan expects.

    None values are dropped, booleans become "true"/"false", and lists become
    comma-separated strings, except for keys ending in "[]" (e.g. "indices[]"),
    which are sent as repeated parameters.
    """
    encoded: list[tuple[str, Any]] = []
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, (list, tuple)):
            if key.endswith("[]"):
                for item in value:
                    encoded.append((key, _encode_value(item)))
            elif value:
                encoded.append((key, ",".join(str(_encode_value(item)) for item in value)))
            continue
        encoded.append((key, _encode_value(value)))
    return encoded


def _backoff(attempt: int) -> float:
    """Exponential backoff: 1s, 2s, 4s, ..."""
    return _BASE_BACKOFF_SECONDS * float(pow(2, attempt))


def _retry_wait(error: PodscanAPIError, attempt: int) -> float:
    if error.retry_after_seconds is not None:
        return error.retry_after_seconds
    return _backoff(attempt)


class Transport:
    """Sends RequestSpecs and returns ApiResponses, applying the retry policy."""

    def __init__(
        self,
        config: PodscanConfig,
        http_client: httpx.Client | None = None,
        sleeper: Sleeper = time.sleep,
    ) -> None:
        self._config = config
        self._owns_client = http_client is None
        self._http = http_client or httpx.Client(timeout=config.timeout_seconds)
        self._sleep = sleeper
        self.last_rate_limit = RateLimitInfo()
        self.last_response: ApiResponse | None = None

    def close(self) -> None:
        if self._owns_client:
            self._http.close()

    def request(self, spec: RequestSpec) -> ApiResponse:
        attempt = 0
        while True:
            try:
                return self._send_once(spec)
            except (PodscanAPIError, PodscanTransportError) as error:
                wait = self._should_retry(error, spec, attempt)
                if wait is None:
                    raise
                self._sleep(wait)
                attempt += 1

    def _should_retry(self, error: PodscanError, spec: RequestSpec, attempt: int) -> float | None:
        """Seconds to wait before retrying, or None to give up."""
        if attempt >= self._config.max_retries:
            return None
        if isinstance(error, PodscanTransportError):
            if not spec.is_idempotent:
                return None
            return _backoff(attempt)
        if isinstance(error, (PerMinuteLimitError, ConcurrencyLimitError)):
            wait = _retry_wait(error, attempt)
        elif isinstance(error, (ServiceUnavailableError, ServerError)) and spec.is_idempotent:
            wait = _retry_wait(error, attempt)
        else:
            return None
        if wait > self._config.max_retry_wait_seconds:
            return None
        return wait

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._config.api_key}",
            "Accept": "application/json",
            "User-Agent": self._config.user_agent,
        }

    def _timeout(self, spec: RequestSpec) -> httpx.Timeout:
        if spec.timeout_seconds is None:
            return self._http.timeout
        return httpx.Timeout(spec.timeout_seconds)

    def _send_once(self, spec: RequestSpec) -> ApiResponse:
        url = self._config.base_url.rstrip("/") + "/" + spec.path.lstrip("/")
        try:
            response = self._http.request(
                spec.method.upper(),
                url,
                params=encode_params(spec.params),
                json=spec.json_body,
                headers=self._headers(),
                follow_redirects=True,
                timeout=self._timeout(spec),
            )
        except (httpx.HTTPError, httpx.InvalidURL) as error:
            raise PodscanTransportError(f"{spec.method} {spec.path} failed: {error}") from error
        self.last_rate_limit = RateLimitInfo.from_headers(response.headers)
        if response.status_code >= 400:
            raise build_api_error(response)
        self.last_response = ApiResponse(
            status_code=response.status_code,
            data=decode_body(response),
            content_type=response.headers.get("Content-Type", ""),
            rate_limit=self.last_rate_limit,
            aliases_followed=AliasFollowed.from_header(response.headers.get(ALIAS_HEADER)),
        )
        return self.last_response
