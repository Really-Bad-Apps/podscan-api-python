"""A podcast's own chart record and its vector-similarity neighbours.

GET /podcasts/{podcast}/chart-history: daily ranks per platform, country and
category, plus Podscan's trend summary over the same window.
GET /podcasts/{podcast}/discover: similar shows from Podscan's vector indices.
"""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import (
    as_dict,
    as_list,
    get_float,
    get_int,
    get_str,
    get_str_list,
    get_timestamp,
)
from podscan_api.models.podcast import Podcast


@dataclass(frozen=True)
class ChartPosition:
    """One day's rank. date is the Unix timestamp of that day (00:00 UTC).
    movement: NEW | UP | DOWN | UNCHANGED."""

    date: int | None
    rank: int | None = None
    platform: str | None = None
    country: str | None = None
    category: str | None = None
    movement: str | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "ChartPosition":
        values = as_dict(data)
        return cls(
            date=get_timestamp(values, "date"),
            rank=get_int(values, "rank"),
            platform=get_str(values, "platform"),
            country=get_str(values, "country"),
            category=get_str(values, "category"),
            movement=get_str(values, "movement"),
        )


@dataclass(frozen=True)
class ChartTrend:
    """Movement on one chart across the window. change is positive when the rank
    improved (moved toward #1). direction: up | down | stable."""

    platform: str | None = None
    country: str | None = None
    category: str | None = None
    first_rank: int | None = None
    last_rank: int | None = None
    first_date: int | None = None
    last_date: int | None = None
    change: int | None = None
    direction: str | None = None
    highest_rank: int | None = None
    highest_date: int | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "ChartTrend":
        values = as_dict(data)
        return cls(
            platform=get_str(values, "platform"),
            country=get_str(values, "country"),
            category=get_str(values, "category"),
            first_rank=get_int(values, "first_rank"),
            last_rank=get_int(values, "last_rank"),
            first_date=get_timestamp(values, "first_date"),
            last_date=get_timestamp(values, "last_date"),
            change=get_int(values, "change"),
            direction=get_str(values, "direction"),
            highest_rank=get_int(values, "highest_rank"),
            highest_date=get_timestamp(values, "highest_date"),
        )


@dataclass(frozen=True)
class PlatformTrend:
    """How many of the show's charts on one platform went up, down or stayed."""

    platform: str
    up: int | None = None
    down: int | None = None
    stable: int | None = None
    highest_rank: int | None = None
    categories: list[str] = field(default_factory=list)


def _platform_trends(value: Any) -> list[PlatformTrend]:
    trends: list[PlatformTrend] = []
    platforms = as_dict(value)
    for name in platforms:
        values = as_dict(platforms[name])
        trends.append(
            PlatformTrend(
                platform=name,
                up=get_int(values, "up"),
                down=get_int(values, "down"),
                stable=get_int(values, "stable"),
                highest_rank=get_int(values, "highest_rank"),
                categories=get_str_list(values, "categories"),
            )
        )
    return trends


@dataclass(frozen=True)
class ChartHistory:
    """overall is Podscan's verdict for the window, e.g. "strongly_up"."""

    podcast_id: str
    podcast_name: str | None = None
    days: int | None = None
    positions: list[ChartPosition] = field(default_factory=list)
    trends: list[ChartTrend] = field(default_factory=list)
    overall: str | None = None
    highest_rank: int | None = None
    platforms: list[PlatformTrend] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ChartHistory":
        # The trend block is nested twice: {"trends": {"trends": [...], "summary": {...}}}.
        trend_block = as_dict(data.get("trends"))
        summary = as_dict(trend_block.get("summary"))
        positions: list[ChartPosition] = []
        for item in as_list(data.get("chart_history")):
            positions.append(ChartPosition.from_dict(item))
        trends: list[ChartTrend] = []
        for item in as_list(trend_block.get("trends")):
            trends.append(ChartTrend.from_dict(item))
        return cls(
            podcast_id=get_str(data, "podcast_id") or "",
            podcast_name=get_str(data, "podcast_name"),
            days=get_int(data, "days_used"),
            positions=positions,
            trends=trends,
            overall=get_str(summary, "overall"),
            highest_rank=get_int(summary, "highest_rank"),
            platforms=_platform_trends(summary.get("platforms")),
            raw=data,
        )


@dataclass(frozen=True)
class IndexWeight:
    index: str
    weight: float | None = None


@dataclass(frozen=True)
class SimilarPodcast:
    """A discovered show. similarity_score runs 0-1, higher is closer."""

    podcast: Podcast
    similarity_score: float | None = None


@dataclass(frozen=True)
class Discovery:
    """indices and weights are what Podscan actually used: unknown index names
    are dropped silently and fall back to "content"."""

    podcast_id: str
    indices: list[str] = field(default_factory=list)
    weights: list[IndexWeight] = field(default_factory=list)
    podcasts: list[SimilarPodcast] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Discovery":
        meta = as_dict(data.get("meta"))
        weights: list[IndexWeight] = []
        weight_map = as_dict(meta.get("weights"))
        for name in weight_map:
            weights.append(IndexWeight(index=name, weight=get_float(weight_map, name)))
        podcasts: list[SimilarPodcast] = []
        for item in as_list(data.get("similar_podcasts")):
            values = as_dict(item)
            if values:
                podcasts.append(
                    SimilarPodcast(
                        podcast=Podcast.from_dict(values),
                        similarity_score=get_float(values, "similarity_score"),
                    )
                )
        return cls(
            podcast_id=get_str(meta, "podcast_id") or "",
            indices=get_str_list(meta, "indices"),
            weights=weights,
            podcasts=podcasts,
        )
