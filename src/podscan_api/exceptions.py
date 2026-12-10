"""Exception hierarchy for the Podscan client.

PodscanError
├── PodscanConfigError        bad or missing configuration
├── PodscanTransportError     network failure, timeout, unreadable response
└── PodscanAPIError           the API answered with an error status
    ├── InvalidRequestError       400, 422
    ├── AuthenticationError       401
    ├── PermissionDeniedError     403 (plan, add-on or role)
    ├── NotFoundError             404
    ├── ConflictError             409
    ├── RateLimitError            429
    │   ├── PerMinuteLimitError       per-minute plan limit
    │   ├── DailyLimitError           per-day plan limit (do not retry today)
    │   ├── ConcurrencyLimitError     too many requests in flight
    │   └── ActionLimitError          per-action cap (scan/all, retranscribe, ...)
    ├── ServiceUnavailableError   503 (data being prepared; see retry_after)
    └── ServerError               other 5xx
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class APIErrorDetails:
    """Everything known about an error response."""

    status_code: int
    message: str
    error_code: str | None = None
    retry_after_seconds: float | None = None
    body: Any = None


class PodscanError(Exception):
    """Base class for every error raised by this library."""


class PodscanConfigError(PodscanError):
    """The client was configured incorrectly."""


class PodscanTransportError(PodscanError):
    """The request could not be sent or the response could not be read."""


class PodscanAPIError(PodscanError):
    """The Podscan API returned an error status."""

    def __init__(self, details: APIErrorDetails) -> None:
        super().__init__(f"HTTP {details.status_code}: {details.message}")
        self.details = details

    @property
    def status_code(self) -> int:
        return self.details.status_code

    @property
    def error_code(self) -> str | None:
        return self.details.error_code

    @property
    def retry_after_seconds(self) -> float | None:
        return self.details.retry_after_seconds

    @property
    def body(self) -> Any:
        return self.details.body


class InvalidRequestError(PodscanAPIError):
    """400 or 422: a parameter was missing or invalid."""


class AuthenticationError(PodscanAPIError):
    """401: the API key is missing, wrong or revoked."""


class PermissionDeniedError(PodscanAPIError):
    """403: the plan, an add-on or the team role does not allow this."""


class NotFoundError(PodscanAPIError):
    """404: the resource does not exist or belongs to another team."""


class ConflictError(PodscanAPIError):
    """409: the request conflicts with the resource's current state."""


class RateLimitError(PodscanAPIError):
    """429: a rate limit was hit. Rejected requests do not count against the daily quota."""


class PerMinuteLimitError(RateLimitError):
    """The per-minute plan limit was exceeded; retry after retry_after_seconds."""


class DailyLimitError(RateLimitError):
    """The per-day plan limit was exceeded; retrying today is pointless."""


class ConcurrencyLimitError(RateLimitError):
    """Too many requests in flight at once."""


class ActionLimitError(RateLimitError):
    """A per-team cap on a specific action (deep scan, retranscribe, ...) was hit."""


class ServiceUnavailableError(PodscanAPIError):
    """503: the data is being prepared or the service is briefly unavailable."""


class ServerError(PodscanAPIError):
    """5xx other than 503: an error on Podscan's side."""
