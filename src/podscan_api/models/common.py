"""Models shared across resources: pagination, pages, categories, teams."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

from podscan_api.models._parse import as_dict, as_list, get_float, get_int, get_str, get_timestamp
from podscan_api.responses import AliasFollowed

T = TypeVar("T")


def _last_page(values: dict[str, Any]) -> int | None:
    """last_page, or total_pages on endpoints that use that name (sponsor podcasts)."""
    last_page = get_int(values, "last_page")
    return last_page if last_page is not None else get_int(values, "total_pages")


@dataclass(frozen=True)
class Pagination:
    """Page metadata. Search totals are capped by Podscan at 10,000."""

    total: int | None = None
    per_page: int | None = None
    current_page: int | None = None
    last_page: int | None = None
    from_index: int | None = None
    to_index: int | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "Pagination":
        values = as_dict(data)
        return cls(
            total=get_int(values, "total"),
            per_page=get_int(values, "per_page"),
            current_page=get_int(values, "current_page"),
            last_page=_last_page(values),
            from_index=get_int(values, "from"),
            to_index=get_int(values, "to"),
        )

    @property
    def has_more(self) -> bool:
        if self.current_page is None or self.last_page is None:
            return False
        return self.current_page < self.last_page


@dataclass(frozen=True)
class Page(Generic[T]):
    """One page of a list endpoint."""

    items: list[T]
    pagination: Pagination
    aliases_followed: list[AliasFollowed] = field(default_factory=list)


def parse_items(values: Any, parser: Callable[[Any], T]) -> list[T]:
    """Parse every dict in a list with parser, skipping anything that is not a dict."""
    items: list[T] = []
    for value in as_list(values):
        if isinstance(value, dict):
            items.append(parser(value))
    return items


@dataclass(frozen=True)
class Category:
    """A Podscan genre category (ct_...). display_name is only on /categories."""

    category_id: str
    name: str | None = None
    display_name: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Category":
        return cls(
            category_id=get_str(data, "category_id") or "",
            name=get_str(data, "category_name"),
            display_name=get_str(data, "category_display_name"),
        )


@dataclass(frozen=True)
class IabCategory:
    """An IAB content category (ic_...) with the AI's confidence and reasoning."""

    iab_category_id: str
    name: str | None = None
    tier_path: str | None = None
    unique_id: str | None = None
    confidence: float | None = None
    reason: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "IabCategory":
        return cls(
            iab_category_id=get_str(data, "iab_category_id") or "",
            name=get_str(data, "name"),
            tier_path=get_str(data, "tier_path"),
            unique_id=get_str(data, "unique_id"),
            confidence=get_float(data, "confidence"),
            reason=get_str(data, "reason"),
        )


@dataclass(frozen=True)
class Team:
    team_id: str
    team_name: str | None = None
    created_at: int | None = None
    updated_at: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Team":
        return cls(
            team_id=get_str(data, "team_id") or "",
            team_name=get_str(data, "team_name"),
            created_at=get_timestamp(data, "created_at"),
            updated_at=get_timestamp(data, "updated_at"),
        )
