"""Request parameter models.

Every field defaults to None, meaning "not sent; use Podscan's default".
Time filters take Unix timestamps and are converted to Podscan's date strings.
"""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.timeutil import format_date, format_datetime


def _datetime(timestamp: int | None) -> str | None:
    return None if timestamp is None else format_datetime(timestamp)


def _date(timestamp: int | None) -> str | None:
    return None if timestamp is None else format_date(timestamp)


@dataclass(frozen=True)
class TranscriptOptions:
    """Shared options for endpoints that return episodes.

    exclude_transcript=True skips loading the transcript and is much faster.
    transcript_formatter: paragraph | paragraph_no_timestamps | plain_text | speaker_segments.
    """

    exclude_transcript: bool | None = None
    transcript_formatter: str | None = None
    remove_timestamps: bool | None = None
    remove_speaker_labels: bool | None = None
    word_level_timestamps: bool | None = None
    show_full_podcast: bool | None = None
    include_processing_status: bool | None = None
    include_transcript_version: bool | None = None

    def to_params(self) -> dict[str, Any]:
        return {
            "exclude_transcript": self.exclude_transcript,
            "transcript_formatter": self.transcript_formatter,
            "remove_timestamps": self.remove_timestamps,
            "remove_speaker_labels": self.remove_speaker_labels,
            "word_level_timestamps": self.word_level_timestamps,
            "show_full_podcast": self.show_full_podcast,
            "include_processing_status": self.include_processing_status,
            "include_transcript_version": self.include_transcript_version,
        }


@dataclass(frozen=True)
class PodcastSearchParams:
    """GET /podcasts/search. per_page max 50 (default 5).

    order_by: best_match | name | created_at | episode_count | rating | audience_size | last_posted_at.
    search_fields: any of name, description, website, publisher_name.
    """

    query: str
    category_ids: list[str] | None = None
    page: int | None = None
    per_page: int | None = None
    order_by: str | None = None
    order_dir: str | None = None
    search_fields: list[str] | None = None
    language: str | None = None
    region: str | None = None
    min_audience_size: int | None = None
    max_audience_size: int | None = None
    min_episode_count: int | None = None
    max_episode_count: int | None = None
    min_last_episode_posted_at: int | None = None
    max_last_episode_posted_at: int | None = None
    has_guests: bool | None = None
    has_sponsors: bool | None = None

    def to_params(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "category_ids": self.category_ids,
            "page": self.page,
            "per_page": self.per_page,
            "order_by": self.order_by,
            "order_dir": self.order_dir,
            "search_fields": self.search_fields,
            "language": self.language,
            "region": self.region,
            "min_audience_size": self.min_audience_size,
            "max_audience_size": self.max_audience_size,
            "min_episode_count": self.min_episode_count,
            "max_episode_count": self.max_episode_count,
            "min_last_episode_posted_at": _date(self.min_last_episode_posted_at),
            "max_last_episode_posted_at": _date(self.max_last_episode_posted_at),
            "has_guests": self.has_guests,
            "has_sponsors": self.has_sponsors,
        }


@dataclass(frozen=True)
class PodcastEpisodesParams:
    """GET /podcasts/{podcast}/episodes. per_page max 250 (default 25).

    since defaults to one year ago on Podscan's side. order_by: posted_at |
    created_at | title | podcast_rating.
    """

    page: int | None = None
    per_page: int | None = None
    order_by: str | None = None
    order_dir: str | None = None
    since: int | None = None
    before: int | None = None
    has_guests: bool | None = None
    has_sponsors: bool | None = None
    title_contains: str | None = None
    title_excludes: str | None = None
    show_only_fully_processed: bool | None = None
    transcript: TranscriptOptions = field(default_factory=TranscriptOptions)

    def to_params(self) -> dict[str, Any]:
        params: dict[str, Any] = {
            "page": self.page,
            "per_page": self.per_page,
            "order_by": self.order_by,
            "order_dir": self.order_dir,
            "since": _datetime(self.since),
            "before": _datetime(self.before),
            "has_guests": self.has_guests,
            "has_sponsors": self.has_sponsors,
            "title_contains": self.title_contains,
            "title_excludes": self.title_excludes,
            "show_only_fully_processed": self.show_only_fully_processed,
        }
        params.update(self.transcript.to_params())
        return params


@dataclass(frozen=True)
class EpisodeSearchParams:
    """GET /episodes/search. per_page max 50 (default 5); since defaults to one year ago.

    order_by: best_match | created_at | title | posted_at | podcast_rating.
    search_fields: any of transcription, title, description.
    Durations are in seconds.
    """

    query: str
    category_ids: list[str] | None = None
    podcast_ids: list[str] | None = None
    since: int | None = None
    before: int | None = None
    page: int | None = None
    per_page: int | None = None
    order_by: str | None = None
    order_dir: str | None = None
    search_fields: list[str] | None = None
    podcast_language: str | None = None
    podcast_region: str | None = None
    min_duration: int | None = None
    max_duration: int | None = None
    min_podcast_audience_size: int | None = None
    max_podcast_audience_size: int | None = None
    has_guests: bool | None = None
    has_sponsors: bool | None = None
    show_only_fully_processed: bool | None = None
    transcript: TranscriptOptions = field(default_factory=TranscriptOptions)

    def to_params(self) -> dict[str, Any]:
        params: dict[str, Any] = {
            "query": self.query,
            "category_ids": self.category_ids,
            "podcast_ids": self.podcast_ids,
            "since": _datetime(self.since),
            "before": _datetime(self.before),
            "page": self.page,
            "per_page": self.per_page,
            "order_by": self.order_by,
            "order_dir": self.order_dir,
            "search_fields": self.search_fields,
            "podcast_language": self.podcast_language,
            "podcast_region": self.podcast_region,
            "min_duration": self.min_duration,
            "max_duration": self.max_duration,
            "min_podcast_audience_size": self.min_podcast_audience_size,
            "max_podcast_audience_size": self.max_podcast_audience_size,
            "has_guests": self.has_guests,
            "has_sponsors": self.has_sponsors,
            "show_only_fully_processed": self.show_only_fully_processed,
        }
        params.update(self.transcript.to_params())
        return params


@dataclass(frozen=True)
class RecentEpisodesParams:
    """GET /episodes/recent. since defaults to 7 days ago on Podscan's side."""

    limit: int | None = None
    category_ids: list[str] | None = None
    podcast_ids: list[str] | None = None
    since: int | None = None
    before: int | None = None
    podcast_language: str | None = None
    has_guests: bool | None = None
    has_sponsors: bool | None = None
    show_only_fully_processed: bool | None = None
    transcript: TranscriptOptions = field(default_factory=TranscriptOptions)

    def to_params(self) -> dict[str, Any]:
        params: dict[str, Any] = {
            "limit": self.limit,
            "category_ids": self.category_ids,
            "podcast_ids": self.podcast_ids,
            "since": _datetime(self.since),
            "before": _datetime(self.before),
            "podcast_language": self.podcast_language,
            "has_guests": self.has_guests,
            "has_sponsors": self.has_sponsors,
            "show_only_fully_processed": self.show_only_fully_processed,
        }
        params.update(self.transcript.to_params())
        return params


@dataclass(frozen=True)
class PageParams:
    """Plain page / per_page for paged list endpoints."""

    page: int | None = None
    per_page: int | None = None

    def to_params(self) -> dict[str, Any]:
        return {"page": self.page, "per_page": self.per_page}


@dataclass(frozen=True)
class SearchParams:
    """Full-text search over topics or publishers (order_by: best_match, name, ...)."""

    query: str
    page: int | None = None
    per_page: int | None = None
    order_by: str | None = None
    order_dir: str | None = None

    def to_params(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "page": self.page,
            "per_page": self.per_page,
            "order_by": self.order_by,
            "order_dir": self.order_dir,
        }


@dataclass(frozen=True)
class EntitySearchParams:
    """GET /entities/search. entity_type: person | organization; role: host | guest | sponsor."""

    query: str
    entity_type: str | None = None
    role: str | None = None
    min_appearances: int | None = None
    page: int | None = None
    per_page: int | None = None
    order_by: str | None = None
    order_dir: str | None = None

    def to_params(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "type": self.entity_type,
            "role": self.role,
            "min_appearances": self.min_appearances,
            "page": self.page,
            "per_page": self.per_page,
            "order_by": self.order_by,
            "order_dir": self.order_dir,
        }


@dataclass(frozen=True)
class AudienceOverlapParams:
    """GET /podcasts/{podcast}/audience-overlap. window e.g. "90d" (Podscan's default)."""

    window: str | None = None
    limit: int | None = None
    sort: str | None = None
    min_shared: int | None = None

    def to_params(self) -> dict[str, Any]:
        return {
            "window": self.window,
            "limit": self.limit,
            "sort": self.sort,
            "min_shared": self.min_shared,
        }


@dataclass(frozen=True)
class RankingsParams:
    """GET /podcasts/rankings: podcasts by Podscan Reach Score (0-100).

    order: desc | asc; limit up to 1000.
    """

    min_score: int | None = None
    max_score: int | None = None
    order: str | None = None
    limit: int | None = None

    def to_params(self) -> dict[str, Any]:
        return {
            "min_score": self.min_score,
            "max_score": self.max_score,
            "order": self.order,
            "limit": self.limit,
            "format": "json",
        }


@dataclass(frozen=True)
class SponsorPodcastsParams:
    """GET /sponsors/{sponsor}/podcasts. sort defaults to prs_score on Podscan's side."""

    sort: str | None = None
    window: str | None = None
    page: int | None = None
    per_page: int | None = None

    def to_params(self) -> dict[str, Any]:
        return {
            "sort": self.sort,
            "window": self.window,
            "page": self.page,
            "per_page": self.per_page,
        }


@dataclass(frozen=True)
class DiscoverParams:
    """GET /podcasts/{podcast}/discover. indices are Podscan's vector indices
    ("content" is the default); weights pair with indices by position. Unknown
    index names are ignored by Podscan. limit up to 50."""

    indices: list[str] | None = None
    weights: list[float] | None = None
    limit: int | None = None

    def to_params(self) -> dict[str, Any]:
        return {"indices[]": self.indices, "weights[]": self.weights, "limit": self.limit}


@dataclass(frozen=True)
class FeedGuidQuery:
    """One row for EpisodesResource.find_by_feed_and_guids."""

    rss_feed: str
    guid: str


@dataclass(frozen=True)
class FeedDateQuery:
    """One row for EpisodesResource.find_by_feed_and_dates. posted_at is a Unix
    timestamp."""

    rss_feed: str
    posted_at: int
