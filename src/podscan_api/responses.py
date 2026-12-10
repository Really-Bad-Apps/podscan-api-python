"""Transport-level response models: rate limits, merged-id aliases, raw responses."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

ALIAS_HEADER = "X-Podscan-Alias-Followed"


def _header_int(headers: Mapping[str, str], name: str) -> int | None:
    value = headers.get(name)
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


@dataclass(frozen=True)
class RateLimitInfo:
    """Rate-limit headers from the most recent response. Fields are None when absent."""

    limit: int | None = None
    remaining: int | None = None
    reset: int | None = None
    concurrency_limit: int | None = None
    concurrency_current: int | None = None

    @classmethod
    def from_headers(cls, headers: Mapping[str, str]) -> "RateLimitInfo":
        return cls(
            limit=_header_int(headers, "X-RateLimit-Limit"),
            remaining=_header_int(headers, "X-RateLimit-Remaining"),
            reset=_header_int(headers, "X-RateLimit-Reset"),
            concurrency_limit=_header_int(headers, "X-Concurrency-Limit"),
            concurrency_current=_header_int(headers, "X-Concurrency-Current"),
        )


@dataclass(frozen=True)
class AliasFollowed:
    """A merged (retired) ID that the API resolved to its surviving record.

    Store merged_into in place of requested_id.
    """

    requested_id: str
    merged_into: str

    @classmethod
    def from_header(cls, value: str | None) -> list["AliasFollowed"]:
        """Parse "pd_old=pd_new" (comma-separated if several) into aliases."""
        aliases: list[AliasFollowed] = []
        if not value:
            return aliases
        for part in value.split(","):
            old, sep, new = part.strip().partition("=")
            if sep and old and new:
                aliases.append(cls(requested_id=old.strip(), merged_into=new.strip()))
        return aliases


@dataclass(frozen=True)
class ApiResponse:
    """A successful response: decoded body plus the metadata from its headers.

    data is the decoded JSON (dict or list), or the text for non-JSON bodies
    such as CSV, SRT or VTT downloads.
    """

    status_code: int
    data: Any
    content_type: str
    rate_limit: RateLimitInfo
    aliases_followed: list[AliasFollowed]

    @property
    def is_json(self) -> bool:
        return "json" in self.content_type
