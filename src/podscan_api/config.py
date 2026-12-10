"""Client configuration."""

import os
from urllib.parse import urlsplit
from collections.abc import Mapping
from dataclasses import dataclass

from podscan_api._version import __version__
from podscan_api.exceptions import PodscanConfigError

DEFAULT_BASE_URL = "https://podscan.fm/api/v1"
API_KEY_ENV = "PODSCAN_API_KEY"
TEAM_ID_ENV = "PODSCAN_TEAM_ID"
BASE_URL_ENV = "PODSCAN_BASE_URL"


@dataclass(frozen=True)
class PodscanConfig:
    """Settings for a PodscanClient.

    api_key: Podscan API key, sent as a Bearer token.
    team_id: Encoded team ID (te_...), needed for team-scoped endpoints.
    max_retries: Retries for rate-limited (per-minute / concurrency), 503 and,
        for idempotent requests only, 5xx and network errors.
    max_retry_wait_seconds: A Retry-After longer than this is not waited out;
        the error is raised instead.
    """

    api_key: str
    team_id: str | None = None
    base_url: str = DEFAULT_BASE_URL
    timeout_seconds: float = 30.0
    max_retries: int = 3
    max_retry_wait_seconds: float = 60.0
    user_agent: str = f"podscan-api-python/{__version__}"

    def __post_init__(self) -> None:
        if not self.api_key or not self.api_key.strip():
            raise PodscanConfigError("api_key must not be empty")
        if self.max_retries < 0:
            raise PodscanConfigError("max_retries must be >= 0")
        if self.timeout_seconds <= 0:
            raise PodscanConfigError("timeout_seconds must be > 0")
        if self.max_retry_wait_seconds < 0:
            raise PodscanConfigError("max_retry_wait_seconds must be >= 0")
        # The API key travels in a header on every request: never send it in clear.
        parts = urlsplit(self.base_url)
        if parts.scheme != "https" or not parts.netloc:
            raise PodscanConfigError("base_url must be an https:// URL")

    def __repr__(self) -> str:
        # Never expose the API key in logs or tracebacks.
        return (
            f"PodscanConfig(api_key='***', team_id={self.team_id!r}, "
            f"base_url={self.base_url!r})"
        )

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "PodscanConfig":
        """Build a config from PODSCAN_API_KEY, PODSCAN_TEAM_ID and PODSCAN_BASE_URL."""
        env = os.environ if environ is None else environ
        api_key = env.get(API_KEY_ENV, "")
        if not api_key:
            raise PodscanConfigError(f"{API_KEY_ENV} is not set")
        team_id = env.get(TEAM_ID_ENV) or None
        base_url = env.get(BASE_URL_ENV) or DEFAULT_BASE_URL
        return cls(api_key=api_key, team_id=team_id, base_url=base_url)
