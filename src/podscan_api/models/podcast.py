"""Podcast models."""

from dataclasses import dataclass, field, replace
from typing import Any

from podscan_api.models._parse import (
    as_dict,
    get_bool,
    get_float,
    get_int,
    get_str,
    get_timestamp,
)
from podscan_api.models.common import Category, IabCategory, parse_items


@dataclass(frozen=True)
class SocialLink:
    platform: str | None
    url: str | None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SocialLink":
        return cls(platform=get_str(data, "platform"), url=get_str(data, "url"))


@dataclass(frozen=True)
class PlatformRating:
    """iTunes or Spotify rating block. Counts/averages are Premium-and-above fields."""

    rating_average: float | None = None
    rating_count: int | None = None
    rating_count_bracket: str | None = None

    @classmethod
    def from_dict(cls, data: Any, prefix: str) -> "PlatformRating | None":
        values = as_dict(data)  # an empty block arrives as []
        if not values:
            return None
        return cls(
            rating_average=get_float(values, f"{prefix}_rating_average"),
            rating_count=get_int(values, f"{prefix}_rating_count"),
            rating_count_bracket=get_str(values, f"{prefix}_rating_count_bracket"),
        )


@dataclass(frozen=True)
class PodcastReach:
    """Reach and contact data. email may hold up to three comma-separated addresses."""

    audience_size: int | None = None
    itunes: PlatformRating | None = None
    spotify: PlatformRating | None = None
    social_links: list[SocialLink] = field(default_factory=list)
    website: str | None = None
    email: str | None = None
    feed_email: str | None = None
    feed_email_type: str | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "PodcastReach":
        values = as_dict(data)
        return cls(
            audience_size=get_int(values, "audience_size"),
            itunes=PlatformRating.from_dict(values.get("itunes"), "itunes"),
            spotify=PlatformRating.from_dict(values.get("spotify"), "spotify"),
            social_links=parse_items(values.get("social_links"), SocialLink.from_dict),
            website=get_str(values, "website"),
            email=get_str(values, "email"),
            feed_email=get_str(values, "feed_email"),
            feed_email_type=get_str(values, "feed_email_type"),
        )


def _reach(data: dict[str, Any]) -> PodcastReach:
    """The reach block; some listings (publisher podcasts) put audience_size at the top level."""
    reach = PodcastReach.from_dict(data.get("reach"))
    if reach.audience_size is None:
        top_level = get_int(data, "audience_size")
        if top_level is not None:
            return replace(reach, audience_size=top_level)
    return reach


@dataclass(frozen=True)
class PodcastRef:
    """The short podcast block embedded in episodes (without show_full_podcast)."""

    podcast_id: str
    podcast_name: str | None = None
    podcast_name_display: str | None = None
    podcast_url: str | None = None
    podcast_reach_score: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PodcastRef":
        return cls(
            podcast_id=get_str(data, "podcast_id") or "",
            podcast_name=get_str(data, "podcast_name"),
            podcast_name_display=get_str(data, "podcast_name_display"),
            podcast_url=get_str(data, "podcast_url"),
            podcast_reach_score=get_int(data, "podcast_reach_score"),
        )


@dataclass(frozen=True)
class Podcast:
    """A podcast. Fields not modelled here are available in raw.

    All *_at fields are Unix timestamps (UTC).
    """

    podcast_id: str
    podcast_name: str | None = None
    podcast_name_display: str | None = None
    podcast_guid: str | None = None
    podcast_url: str | None = None
    podcast_description: str | None = None
    podcast_image_url: str | None = None
    publisher_name: str | None = None
    rss_url: str | None = None
    rss_url_normalized: str | None = None
    language: str | None = None
    region: str | None = None
    itunes_id: str | None = None
    spotify_id: str | None = None
    reach_score: int | None = None
    release_frequency: str | None = None
    days_between_episodes: float | None = None
    episode_count: int | None = None
    episodes_in_database: int | None = None
    avg_episode_duration: int | None = None
    has_guests: bool | None = None
    has_sponsors: bool | None = None
    is_active: bool | None = None
    is_duplicate: bool | None = None
    is_duplicate_of: str | None = None
    diarization_status: str | None = None
    diarization_enabled: bool | None = None
    categories: list[Category] = field(default_factory=list)
    iab_categories: list[IabCategory] = field(default_factory=list)
    reach: PodcastReach = field(default_factory=PodcastReach)
    summary: str | None = None
    last_posted_at: int | None = None
    last_scanned_at: int | None = None
    created_at: int | None = None
    updated_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Podcast":
        return cls(
            podcast_id=get_str(data, "podcast_id") or "",
            podcast_name=get_str(data, "podcast_name"),
            podcast_name_display=get_str(data, "podcast_name_display"),
            podcast_guid=get_str(data, "podcast_guid"),
            podcast_url=get_str(data, "podcast_url"),
            podcast_description=get_str(data, "podcast_description"),
            podcast_image_url=get_str(data, "podcast_image_url"),
            publisher_name=get_str(data, "publisher_name"),
            rss_url=get_str(data, "rss_url"),
            rss_url_normalized=get_str(data, "rss_url_normalized"),
            language=get_str(data, "language"),
            region=get_str(data, "region"),
            itunes_id=get_str(data, "podcast_itunes_id"),
            spotify_id=get_str(data, "podcast_spotify_id"),
            reach_score=get_int(data, "podcast_reach_score"),
            release_frequency=get_str(data, "podcast_release_frequency"),
            days_between_episodes=get_float(data, "podcast_days_between_episodes"),
            episode_count=get_int(data, "episode_count"),
            episodes_in_database=get_int(data, "episodes_in_database"),
            avg_episode_duration=get_int(data, "avg_episode_duration"),
            has_guests=get_bool(data, "podcast_has_guests"),
            has_sponsors=get_bool(data, "podcast_has_sponsors"),
            is_active=get_bool(data, "is_active"),
            is_duplicate=get_bool(data, "is_duplicate"),
            is_duplicate_of=get_str(data, "is_duplicate_of"),
            diarization_status=get_str(data, "diarization_status"),
            diarization_enabled=get_bool(data, "diarization_enabled"),
            categories=parse_items(data.get("podcast_categories"), Category.from_dict),
            iab_categories=parse_items(data.get("podcast_iab_categories"), IabCategory.from_dict),
            reach=_reach(data),
            summary=get_str(data, "podcast_summary"),
            last_posted_at=get_timestamp(data, "last_posted_at"),
            last_scanned_at=get_timestamp(data, "last_scanned_at"),
            created_at=get_timestamp(data, "created_at"),
            updated_at=get_timestamp(data, "updated_at"),
            raw=data,
        )
