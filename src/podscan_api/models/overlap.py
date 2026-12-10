"""Audience overlap (GET /podcasts/{podcast}/audience-overlap) and reach rankings.

Counts are listeners seen in Podscan's behavioural analytics sample for the
window, not total audience; the ratio metrics are the meaningful ones.
Result fields follow the names in the response's data_basis note.
"""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import as_dict, get_bool, get_float, get_int, get_str
from podscan_api.models.common import parse_items
from podscan_api.models.podcast import Podcast


@dataclass(frozen=True)
class OverlapSource:
    """The podcast being compared. reason explains an empty result
    (e.g. insufficient_listener_data)."""

    podcast_id: str
    title: str | None = None
    distinct_listeners: int | None = None
    window: str | None = None
    sampled: bool | None = None
    sample_size: int | None = None
    reason: str | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "OverlapSource":
        values = as_dict(data)
        return cls(
            podcast_id=get_str(values, "podcast_id") or "",
            title=get_str(values, "title"),
            distinct_listeners=get_int(values, "distinct_listeners"),
            window=get_str(values, "window"),
            sampled=get_bool(values, "sampled"),
            sample_size=get_int(values, "sample_size"),
            reason=get_str(values, "reason"),
        )


@dataclass(frozen=True)
class OverlapResult:
    """Another podcast that shares listeners with the source."""

    podcast_id: str
    title: str | None = None
    podcast_audience_size: int | None = None
    shared_listeners: int | None = None
    source_overlap_pct: float | None = None
    target_overlap_pct: float | None = None
    jaccard: float | None = None
    lift: float | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OverlapResult":
        return cls(
            podcast_id=get_str(data, "podcast_id") or "",
            title=get_str(data, "title") or get_str(data, "podcast_name"),
            podcast_audience_size=get_int(data, "podcast_audience_size"),
            shared_listeners=get_int(data, "shared_listeners"),
            source_overlap_pct=get_float(data, "source_overlap_pct"),
            target_overlap_pct=get_float(data, "target_overlap_pct"),
            jaccard=get_float(data, "jaccard"),
            lift=get_float(data, "lift"),
            raw=data,
        )


@dataclass(frozen=True)
class AudienceOverlap:
    source: OverlapSource
    results: list[OverlapResult] = field(default_factory=list)
    data_basis: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AudienceOverlap":
        return cls(
            source=OverlapSource.from_dict(data.get("source")),
            results=parse_items(data.get("results"), OverlapResult.from_dict),
            data_basis=get_str(data, "data_basis"),
        )


@dataclass(frozen=True)
class PodcastRankings:
    """GET /podcasts/rankings. podcasts carry only summary fields (reach_score,
    episode_count, last_posted_at, ...); statistics describe the whole ranked set."""

    podcasts: list[Podcast] = field(default_factory=list)
    total_count: int | None = None
    average_score: float | None = None
    min_score: int | None = None
    max_score: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PodcastRankings":
        statistics = as_dict(data.get("statistics"))
        return cls(
            podcasts=parse_items(data.get("podcasts"), Podcast.from_dict),
            total_count=get_int(statistics, "total_count"),
            average_score=get_float(statistics, "average_score"),
            min_score=get_int(statistics, "min_score"),
            max_score=get_int(statistics, "max_score"),
        )
