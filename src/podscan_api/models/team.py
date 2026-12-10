"""Team-scoped models: alerts, mentions, lists and reports.

The probe account had no alerts, lists or reports, so these models follow the
field names in Podscan's docs and read every field leniently; raw always holds
the full payload.
"""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import (
    as_dict,
    get_bool,
    get_float,
    get_int,
    get_str,
    get_str_list,
    get_timestamp,
)
from podscan_api.models.episode import Episode


def _first_str(data: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = get_str(data, key)
        if value is not None:
            return value
    return None


@dataclass(frozen=True)
class Alert:
    """A keyword alert (al_...). prompt_filters are search-syntax expressions."""

    alert_id: str
    name: str | None = None
    enabled: bool | None = None
    prompt_filters: list[str] = field(default_factory=list)
    mention_count: int | None = None
    webhook_enabled: bool | None = None
    webhook_url: str | None = None
    notification_email: str | None = None
    created_at: int | None = None
    updated_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Alert":
        mention_count = get_int(data, "mention_count")
        if mention_count is None:
            mention_count = get_int(data, "mentions_count")
        return cls(
            alert_id=_first_str(data, "alert_id", "id") or "",
            name=_first_str(data, "alert_name", "name"),
            enabled=get_bool(data, "alert_enabled"),
            prompt_filters=get_str_list(data, "prompt_filters"),
            mention_count=mention_count,
            webhook_enabled=get_bool(data, "webhook_enabled"),
            webhook_url=get_str(data, "webhook_url"),
            notification_email=get_str(data, "notification_email"),
            created_at=get_timestamp(data, "created_at"),
            updated_at=get_timestamp(data, "updated_at"),
            raw=data,
        )


@dataclass(frozen=True)
class AlertMention:
    """An episode that matched an alert."""

    mention_id: str
    episode_id: str | None = None
    podcast_id: str | None = None
    episode: Episode | None = None
    created_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AlertMention":
        episode = as_dict(data.get("episode"))
        return cls(
            mention_id=_first_str(data, "mention_id", "id") or "",
            episode_id=_first_str(data, "episode_id") or get_str(episode, "episode_id"),
            podcast_id=_first_str(data, "podcast_id"),
            episode=Episode.from_dict(episode) if episode else None,
            created_at=get_timestamp(data, "created_at"),
            raw=data,
        )


@dataclass(frozen=True)
class PodcastList:
    """A team list of podcasts, episodes, topics, entities, ..."""

    list_id: str
    name: str | None = None
    description: str | None = None
    list_type: str | None = None
    is_private: bool | None = None
    priority_monitoring: bool | None = None
    item_count: int | None = None
    created_at: int | None = None
    updated_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PodcastList":
        return cls(
            list_id=_first_str(data, "list_id", "id") or "",
            name=get_str(data, "name"),
            description=get_str(data, "description"),
            list_type=get_str(data, "type"),
            is_private=get_bool(data, "is_private"),
            priority_monitoring=get_bool(data, "priority_monitoring"),
            item_count=get_int(data, "item_count"),
            created_at=get_timestamp(data, "created_at"),
            updated_at=get_timestamp(data, "updated_at"),
            raw=data,
        )


@dataclass(frozen=True)
class Report:
    """A report (status: pending | processing | completed | failed | cancelled)."""

    report_id: str
    name: str | None = None
    status: str | None = None
    filters: str | None = None
    lookback_days: int | None = None
    items_checked: int | None = None
    positive_matches: int | None = None
    progress_percentage: float | None = None
    created_at: int | None = None
    updated_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Report":
        return cls(
            report_id=_first_str(data, "report_id", "id") or "",
            name=_first_str(data, "report_name", "name"),
            status=get_str(data, "status"),
            filters=get_str(data, "filters"),
            lookback_days=get_int(data, "lookback_days"),
            items_checked=get_int(data, "items_checked"),
            positive_matches=get_int(data, "positive_matches"),
            progress_percentage=get_float(data, "progress_percentage"),
            created_at=get_timestamp(data, "created_at"),
            updated_at=get_timestamp(data, "updated_at"),
            raw=data,
        )


@dataclass(frozen=True)
class ReportStatus:
    """GET .../reports/{report}/status. Poll until is_ready, then fetch the report."""

    report_id: str
    status: str | None = None
    is_ready: bool | None = None
    is_completed: bool | None = None
    is_processing: bool | None = None
    items_checked: int | None = None
    positive_matches: int | None = None
    progress_percentage: float | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReportStatus":
        return cls(
            report_id=get_str(data, "report_id") or "",
            status=get_str(data, "status"),
            is_ready=get_bool(data, "is_ready"),
            is_completed=get_bool(data, "is_completed"),
            is_processing=get_bool(data, "is_processing"),
            items_checked=get_int(data, "items_checked"),
            positive_matches=get_int(data, "positive_matches"),
            progress_percentage=get_float(data, "progress_percentage"),
            raw=data,
        )


@dataclass(frozen=True)
class ReportItem:
    """One match in a completed report. detected_type: title | description | transcription."""

    report_item_id: str
    podcast_id: str | None = None
    episode_id: str | None = None
    podcast_name: str | None = None
    episode_title: str | None = None
    detected_filter: str | None = None
    detected_type: str | None = None
    detected_excerpt: str | None = None
    relevance_verdict: str | None = None
    created_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReportItem":
        return cls(
            report_item_id=get_str(data, "report_item_id") or "",
            podcast_id=get_str(data, "podcast_id"),
            episode_id=get_str(data, "episode_id"),
            podcast_name=get_str(data, "podcast_name"),
            episode_title=get_str(data, "episode_title"),
            detected_filter=get_str(data, "detected_filter"),
            detected_type=get_str(data, "detected_type"),
            detected_excerpt=get_str(data, "detected_excerpt"),
            relevance_verdict=get_str(data, "relevance_verdict"),
            created_at=get_timestamp(data, "created_at"),
            raw=data,
        )
