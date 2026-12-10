"""Episode models.

The AI-extracted metadata block may be inaccurate and its structure can change
(per Podscan's docs), so only its stable summary fields are modelled; the rest
stays available through Episode.raw / EpisodeMetadata.raw.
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
from podscan_api.models.common import Category, IabCategory, parse_items
from podscan_api.models.podcast import Podcast, PodcastRef


@dataclass(frozen=True)
class EpisodePerson:
    """A host or guest found by the analysis. Keys arrive as host_* or guest_*."""

    name: str | None
    company: str | None = None
    occupation: str | None = None
    industry: str | None = None
    speaker_label: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_prefixed(cls, data: dict[str, Any], prefix: str) -> "EpisodePerson":
        return cls(
            name=get_str(data, f"{prefix}_name"),
            company=get_str(data, f"{prefix}_company"),
            occupation=get_str(data, f"{prefix}_occupation"),
            industry=get_str(data, f"{prefix}_industry"),
            speaker_label=get_str(data, "speaker_label"),
            raw=data,
        )


def _people(values: Any, prefix: str) -> list[EpisodePerson]:
    people: list[EpisodePerson] = []
    if not isinstance(values, list):
        return people
    for value in values:
        if isinstance(value, dict):
            people.append(EpisodePerson.from_prefixed(value, prefix))
    return people


@dataclass(frozen=True)
class EpisodeMetadata:
    """AI-extracted analysis of an episode (None on the Episode when not analysed)."""

    summary_short: str | None = None
    summary_long: str | None = None
    summary_keywords: list[str] = field(default_factory=list)
    has_hosts: bool | None = None
    has_guests: bool | None = None
    has_sponsors: bool | None = None
    is_branded: bool | None = None
    hosts: list[EpisodePerson] = field(default_factory=list)
    guests: list[EpisodePerson] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: Any) -> "EpisodeMetadata | None":
        values = as_dict(data)
        if not values:
            return None
        return cls(
            summary_short=get_str(values, "summary_short"),
            summary_long=get_str(values, "summary_long"),
            summary_keywords=get_str_list(values, "summary_keywords"),
            has_hosts=get_bool(values, "has_hosts"),
            has_guests=get_bool(values, "has_guests"),
            has_sponsors=get_bool(values, "has_sponsors"),
            is_branded=get_bool(values, "is_branded"),
            hosts=_people(values.get("hosts"), "host"),
            guests=_people(values.get("guests"), "guest"),
            raw=values,
        )


@dataclass(frozen=True)
class EpisodeTopic:
    topic_id: str
    name: str | None = None
    name_normalized: str | None = None
    sentiment_label: str | None = None
    sentiment_score: float | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EpisodeTopic":
        sentiment = as_dict(data.get("sentiment"))
        return cls(
            topic_id=get_str(data, "topic_id") or "",
            name=get_str(data, "topic_name"),
            name_normalized=get_str(data, "topic_name_normalized"),
            sentiment_label=get_str(sentiment, "label"),
            sentiment_score=get_float(sentiment, "score"),
        )


@dataclass(frozen=True)
class SponsorSegment:
    """A detected ad read. Timestamps are transcript positions ("HH:MM:SS")."""

    sponsor_name: str | None
    sponsor_entity_id: str | None = None
    segment_type: str | None = None
    start_timestamp: str | None = None
    end_timestamp: str | None = None
    confidence: str | None = None
    transcript_content: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SponsorSegment":
        return cls(
            sponsor_name=get_str(data, "sponsor_name"),
            sponsor_entity_id=get_str(data, "sponsor_entity_id"),
            segment_type=get_str(data, "segment_type"),
            start_timestamp=get_str(data, "start_timestamp"),
            end_timestamp=get_str(data, "end_timestamp"),
            confidence=get_str(data, "confidence"),
            transcript_content=get_str(data, "transcript_content"),
        )


@dataclass(frozen=True)
class CompanyMention:
    """A publicly traded company mentioned in the episode. mention_count splits into
    ad_mention_count and editorial_mention_count; mentioned_as is the spoken name."""

    company_id: str
    name: str | None = None
    ticker: str | None = None
    exchange: str | None = None
    mention_id: str | None = None
    mention_count: int | None = None
    ad_mention_count: int | None = None
    editorial_mention_count: int | None = None
    is_within_ad_read: bool | None = None
    is_speaker_affiliated: bool | None = None
    mentioned_as: str | None = None
    salience: int | None = None
    sentiment: str | None = None
    sentiment_score: int | None = None
    confidence: int | None = None
    context_summary: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CompanyMention":
        return cls(
            company_id=get_str(data, "company_id") or "",
            name=get_str(data, "name"),
            ticker=get_str(data, "ticker"),
            exchange=get_str(data, "exchange"),
            mention_id=get_str(data, "mention_id"),
            mention_count=get_int(data, "mention_count"),
            ad_mention_count=get_int(data, "ad_mention_count"),
            editorial_mention_count=get_int(data, "editorial_mention_count"),
            is_within_ad_read=get_bool(data, "is_within_ad_read"),
            is_speaker_affiliated=get_bool(data, "is_speaker_affiliated"),
            mentioned_as=get_str(data, "mentioned_as"),
            salience=get_int(data, "salience"),
            sentiment=get_str(data, "sentiment"),
            sentiment_score=get_int(data, "sentiment_score"),
            confidence=get_int(data, "confidence"),
            context_summary=get_str(data, "context_summary"),
        )


def _full_podcast(data: Any) -> Podcast | None:
    """The full podcast block, present only with show_full_podcast=true."""
    values = as_dict(data)
    if "rss_url" not in values and "reach" not in values:
        return None
    return Podcast.from_dict(values)


def _iab_category(data: Any) -> IabCategory | None:
    values = as_dict(data)
    return IabCategory.from_dict(values) if values else None


@dataclass(frozen=True)
class Episode:
    """A podcast episode. Fields not modelled here are available in raw.

    transcript is None unless requested (and always None with
    exclude_transcript=true). processing_status and the transcript-version
    fields are only present on list endpoints when explicitly requested.
    All *_at fields are Unix timestamps (UTC).
    """

    episode_id: str
    title: str | None = None
    title_display: str | None = None
    description: str | None = None
    guid: str | None = None
    url: str | None = None
    audio_url: str | None = None
    image_url: str | None = None
    apple_url: str | None = None
    spotify_url: str | None = None
    duration_seconds: int | None = None
    word_count: int | None = None
    transcript: str | None = None
    has_guests: bool | None = None
    has_sponsors: bool | None = None
    fully_processed: bool | None = None
    analysis_status: str | None = None
    processing_status: str | None = None
    processing_failure_reason: str | None = None
    transcript_version: int | None = None
    is_diarized: bool | None = None
    audio_removed: bool | None = None
    podcast: PodcastRef | None = None
    podcast_full: Podcast | None = None
    categories: list[Category] = field(default_factory=list)
    iab_category: IabCategory | None = None
    metadata: EpisodeMetadata | None = None
    topics: list[EpisodeTopic] = field(default_factory=list)
    companies: list[CompanyMention] = field(default_factory=list)
    sponsor_segments: list[SponsorSegment] = field(default_factory=list)
    posted_at: int | None = None
    created_at: int | None = None
    updated_at: int | None = None
    transcribed_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Episode":
        podcast = as_dict(data.get("podcast"))
        return cls(
            episode_id=get_str(data, "episode_id") or "",
            title=get_str(data, "episode_title"),
            title_display=get_str(data, "episode_title_display"),
            description=get_str(data, "episode_description"),
            guid=get_str(data, "episode_guid"),
            url=get_str(data, "episode_url"),
            audio_url=get_str(data, "episode_audio_url"),
            image_url=get_str(data, "episode_image_url"),
            apple_url=get_str(data, "episode_apple_url"),
            spotify_url=get_str(data, "episode_spotify_url"),
            duration_seconds=get_int(data, "episode_duration"),
            word_count=get_int(data, "episode_word_count"),
            transcript=get_str(data, "episode_transcript"),
            has_guests=get_bool(data, "episode_has_guests"),
            has_sponsors=get_bool(data, "episode_has_sponsors"),
            fully_processed=get_bool(data, "episode_fully_processed"),
            analysis_status=get_str(data, "episode_analysis_status"),
            processing_status=get_str(data, "processing_status"),
            processing_failure_reason=get_str(data, "processing_failure_reason"),
            transcript_version=get_int(data, "transcript_version"),
            is_diarized=get_bool(data, "is_diarized"),
            audio_removed=get_bool(data, "audio_removed"),
            podcast=PodcastRef.from_dict(podcast) if podcast else None,
            podcast_full=_full_podcast(podcast),
            categories=parse_items(data.get("episode_categories"), Category.from_dict),
            iab_category=_iab_category(data.get("episode_iab_category")),
            metadata=EpisodeMetadata.from_dict(data.get("metadata")),
            topics=parse_items(data.get("topics"), EpisodeTopic.from_dict),
            companies=parse_items(data.get("companies"), CompanyMention.from_dict),
            sponsor_segments=parse_items(data.get("sponsor_segments"), SponsorSegment.from_dict),
            posted_at=get_timestamp(data, "posted_at"),
            created_at=get_timestamp(data, "created_at"),
            updated_at=get_timestamp(data, "updated_at"),
            transcribed_at=get_timestamp(data, "transcribed_at"),
            raw=data,
        )
