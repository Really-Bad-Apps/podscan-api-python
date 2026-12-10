"""Turn an error HTTP response into the matching PodscanAPIError subclass."""

from typing import Any

import httpx

from podscan_api.exceptions import (
    ActionLimitError,
    APIErrorDetails,
    AuthenticationError,
    ConcurrencyLimitError,
    ConflictError,
    DailyLimitError,
    InvalidRequestError,
    NotFoundError,
    PerMinuteLimitError,
    PermissionDeniedError,
    PodscanAPIError,
    RateLimitError,
    ServerError,
    ServiceUnavailableError,
)

_STATUS_ERRORS: dict[int, type[PodscanAPIError]] = {
    400: InvalidRequestError,
    401: AuthenticationError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    422: InvalidRequestError,
    503: ServiceUnavailableError,
}

_RATE_LIMIT_ERRORS: dict[str, type[RateLimitError]] = {
    "per_minute_limit_exceeded": PerMinuteLimitError,
    "per_day_limit_exceeded": DailyLimitError,
    "concurrency_limit_exceeded": ConcurrencyLimitError,
}


def decode_body(response: httpx.Response) -> Any:
    """Return the JSON body if there is one, else the text (or None if empty)."""
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        return response.text


def _is_code(value: Any) -> bool:
    """True for machine codes like "per_day_limit_exceeded", not sentences."""
    return isinstance(value, str) and bool(value) and " " not in value


def _error_code(body: Any) -> str | None:
    if not isinstance(body, dict):
        return None
    for key in ("code", "error"):
        if _is_code(body.get(key)):
            return str(body[key])
    return None


def _message(body: Any, response: httpx.Response) -> str:
    if isinstance(body, dict):
        for key in ("message", "error"):
            value = body.get(key)
            if isinstance(value, str) and value:
                return value
    if isinstance(body, str) and body.strip():
        return body.strip()[:500]
    return response.reason_phrase or "error"


def _retry_after(body: Any, response: httpx.Response) -> float | None:
    candidates = [response.headers.get("Retry-After")]
    if isinstance(body, dict):
        candidates.append(body.get("retry_after"))
    for value in candidates:
        if value is None or isinstance(value, bool):
            continue
        try:
            return max(0.0, float(value))
        except (TypeError, ValueError):
            continue  # HTTP-date form is not used by Podscan; ignore it.
    return None


def _error_class(status_code: int, error_code: str | None) -> type[PodscanAPIError]:
    if status_code == 429:
        return _RATE_LIMIT_ERRORS.get(error_code or "", ActionLimitError)
    if status_code in _STATUS_ERRORS:
        return _STATUS_ERRORS[status_code]
    if status_code >= 500:
        return ServerError
    return PodscanAPIError


def build_api_error(response: httpx.Response) -> PodscanAPIError:
    """Build the exception for an error response (status >= 400)."""
    body = decode_body(response)
    error_code = _error_code(body)
    details = APIErrorDetails(
        status_code=response.status_code,
        message=_message(body, response),
        error_code=error_code,
        retry_after_seconds=_retry_after(body, response),
        body=body,
    )
    return _error_class(response.status_code, error_code)(details)
