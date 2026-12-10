"""Podscan-wide data: database statistics and the identity-change log.

GET /stats: totals across Podscan's whole catalogue, with top-20 breakdowns.
GET /identity-changes: an append-only log of ID and publisher changes on
podcasts (and other subjects), oldest first, paged by cursor.
"""

from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

from podscan_api.models._parse import as_dict, get_int, get_str, get_timestamp

T = TypeVar("T")


@dataclass(frozen=True)
class NamedCount:
    """One entry of a top-N breakdown: a category, language code, country code
    or hosting company, and how many podcasts it has."""

    name: str
    count: int


def parse_counts(value: Any) -> list[NamedCount]:
    """A {name: count} object as a list, largest first."""
    counts: list[NamedCount] = []
    values = as_dict(value)
    for name in values:
        count = get_int(values, name)
        if count is not None:
            counts.append(NamedCount(name=name, count=count))
    counts.sort(key=_count_key, reverse=True)
    return counts


def _count_key(item: NamedCount) -> int:
    return item.count


@dataclass(frozen=True)
class PlatformStats:
    """Catalogue totals. "active" means posted within active_window_days.
    Each top_* list is Podscan's top 20, sorted largest first."""

    total_podcasts: int | None = None
    total_episodes: int | None = None
    active_podcasts: int | None = None
    active_episodes: int | None = None
    active_window_days: int | None = None
    generated_at: int | None = None
    top_categories: list[NamedCount] = field(default_factory=list)
    top_categories_active: list[NamedCount] = field(default_factory=list)
    top_languages: list[NamedCount] = field(default_factory=list)
    top_languages_active: list[NamedCount] = field(default_factory=list)
    top_countries: list[NamedCount] = field(default_factory=list)
    top_countries_active: list[NamedCount] = field(default_factory=list)
    top_hosting_companies: list[NamedCount] = field(default_factory=list)
    top_hosting_companies_active: list[NamedCount] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PlatformStats":
        return cls(
            total_podcasts=get_int(data, "total_podcasts"),
            total_episodes=get_int(data, "total_episodes"),
            active_podcasts=get_int(data, "active_podcasts"),
            active_episodes=get_int(data, "active_episodes"),
            active_window_days=get_int(data, "active_window_days"),
            generated_at=get_timestamp(data, "generated_at"),
            top_categories=parse_counts(data.get("top_categories")),
            top_categories_active=parse_counts(data.get("top_categories_active")),
            top_languages=parse_counts(data.get("top_languages")),
            top_languages_active=parse_counts(data.get("top_languages_active")),
            top_countries=parse_counts(data.get("top_countries")),
            top_countries_active=parse_counts(data.get("top_countries_active")),
            top_hosting_companies=parse_counts(data.get("top_hosting_companies")),
            top_hosting_companies_active=parse_counts(data.get("top_hosting_companies_active")),
            raw=data,
        )


@dataclass(frozen=True)
class IdentityChange:
    """One logged change. Seen so far: change_type id_set (field_name apple_id or
    spotify_id) and publisher_assigned (after is a pb_ ID). before and after are
    None when empty or not a plain value; details stays in raw."""

    change_id: str
    change_type: str | None = None
    subject_type: str | None = None
    subject_id: str | None = None
    field_name: str | None = None
    before: str | None = None
    after: str | None = None
    actor: str | None = None
    occurred_at: int | None = None
    recorded_at: int | None = None
    reverts: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "IdentityChange":
        return cls(
            change_id=get_str(data, "change_id") or "",
            change_type=get_str(data, "change_type"),
            subject_type=get_str(data, "subject_type"),
            subject_id=get_str(data, "subject_id"),
            field_name=get_str(data, "field"),
            before=get_str(data, "before"),
            after=get_str(data, "after"),
            actor=get_str(data, "actor"),
            occurred_at=get_timestamp(data, "occurred_at"),
            recorded_at=get_timestamp(data, "recorded_at"),
            reverts=get_str(data, "reverts"),
            raw=data,
        )


@dataclass(frozen=True)
class CursorPage(Generic[T]):
    """One page of a cursor-paged endpoint. Pass next_cursor back to get the
    next page while has_more is true."""

    items: list[T]
    next_cursor: str | None = None
    has_more: bool = False
