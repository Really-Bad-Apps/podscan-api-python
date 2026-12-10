"""Models for topics, entities, sponsors, companies, publishers and charts."""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import (
    as_dict,
    as_list,
    get_bool,
    get_float,
    get_int,
    get_str,
    get_timestamp,
)
from podscan_api.models.common import parse_items
from podscan_api.models.episode import CompanyMention, Episode
from podscan_api.models.podcast import SocialLink


@dataclass(frozen=True)
class TopicRef:
    topic_id: str
    name: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TopicRef":
        return cls(topic_id=get_str(data, "topic_id") or "", name=get_str(data, "name"))


@dataclass(frozen=True)
class TopicMomentum:
    daily_growth: float | None = None
    weekly_growth: float | None = None
    is_trending: bool | None = None
    occurrences_last_hour: int | None = None
    occurrences_last_day: int | None = None
    occurrences_last_week: int | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "TopicMomentum | None":
        values = as_dict(data)
        if not values:
            return None
        velocity = as_dict(values.get("current_velocity"))
        return cls(
            daily_growth=get_float(values, "daily_growth"),
            weekly_growth=get_float(values, "weekly_growth"),
            is_trending=get_bool(values, "is_trending"),
            occurrences_last_hour=get_int(velocity, "occurrences_last_hour"),
            occurrences_last_day=get_int(velocity, "occurrences_last_day"),
            occurrences_last_week=get_int(velocity, "occurrences_last_week"),
        )


@dataclass(frozen=True)
class TopicOccurrence:
    episode_id: str
    podcast_id: str | None = None
    posted_at: int | None = None
    sentiment_label: str | None = None
    sentiment_score: float | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TopicOccurrence":
        sentiment = as_dict(data.get("sentiment"))
        return cls(
            episode_id=get_str(data, "episode_id") or "",
            podcast_id=get_str(data, "podcast_id"),
            posted_at=get_timestamp(data, "posted_at"),
            sentiment_label=get_str(sentiment, "label"),
            sentiment_score=get_float(sentiment, "score"),
        )


@dataclass(frozen=True)
class Topic:
    """A topic (tp_...). occurrences comes from "occurrences" (trending) or
    "occurrences_count" (search, details)."""

    topic_id: str
    name: str | None = None
    occurrences: int | None = None
    latest_occurrence: int | None = None
    momentum: TopicMomentum | None = None
    related_topics: list[TopicRef] = field(default_factory=list)
    recent_occurrences: list[TopicOccurrence] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Topic":
        occurrences = get_int(data, "occurrences")
        if occurrences is None:
            occurrences = get_int(data, "occurrences_count")
        return cls(
            topic_id=get_str(data, "topic_id") or "",
            name=get_str(data, "name"),
            occurrences=occurrences,
            latest_occurrence=get_timestamp(data, "latest_occurrence"),
            momentum=TopicMomentum.from_dict(data.get("momentum")),
            related_topics=parse_related_topics(data.get("related_topics")),
            recent_occurrences=parse_items(
                data.get("recent_occurrences"), TopicOccurrence.from_dict
            ),
            raw=data,
        )


@dataclass(frozen=True)
class EntityAppearanceCounts:
    hosts: int | None = None
    guests: int | None = None
    sponsors: int | None = None
    total: int | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "EntityAppearanceCounts | None":
        values = as_dict(data)
        if not values:
            return None
        return cls(
            hosts=get_int(values, "hosts_count"),
            guests=get_int(values, "guests_count"),
            sponsors=get_int(values, "sponsors_count"),
            total=get_int(values, "total_count"),
        )


@dataclass(frozen=True)
class Entity:
    """A person or organization (en_...) that hosts, guests on or sponsors podcasts."""

    entity_id: str
    name: str | None = None
    entity_type: str | None = None
    company: str | None = None
    occupation: str | None = None
    industry: str | None = None
    url: str | None = None
    social_links: list[SocialLink] = field(default_factory=list)
    appearance_counts: EntityAppearanceCounts | None = None
    created_at: int | None = None
    updated_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Entity":
        return cls(
            entity_id=get_str(data, "entity_id") or "",
            name=get_str(data, "entity_name"),
            entity_type=get_str(data, "entity_type"),
            company=get_str(data, "company"),
            occupation=get_str(data, "occupation"),
            industry=get_str(data, "industry"),
            url=get_str(data, "url"),
            social_links=parse_items(data.get("social_links"), SocialLink.from_dict),
            appearance_counts=EntityAppearanceCounts.from_dict(data.get("appearances")),
            created_at=get_timestamp(data, "created_at"),
            updated_at=get_timestamp(data, "updated_at"),
            raw=data,
        )


@dataclass(frozen=True)
class EntityAppearance:
    """One appearance of an entity on an episode, as host, guest or sponsor."""

    appearance_id: str
    role: str | None = None
    episode: Episode | None = None
    company: str | None = None
    occupation: str | None = None
    industry: str | None = None
    speaker_label: str | None = None
    created_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EntityAppearance":
        episode = as_dict(data.get("episode"))
        metadata = as_dict(data.get("metadata"))
        return cls(
            appearance_id=get_str(data, "appearance_id") or "",
            role=get_str(data, "role"),
            episode=Episode.from_dict(episode) if episode else None,
            company=get_str(metadata, "company"),
            occupation=get_str(metadata, "occupation"),
            industry=get_str(metadata, "industry"),
            speaker_label=get_str(metadata, "speaker_label"),
            created_at=get_timestamp(data, "created_at"),
            raw=data,
        )


@dataclass(frozen=True)
class Sponsor:
    """A sponsor. sponsor_id is the encoded en_... id that the sponsor endpoints take
    (the list endpoint sends it as "api_id" next to a numeric "entity_id")."""

    sponsor_id: str
    name: str | None = None
    url: str | None = None
    podcast_count: int | None = None
    episode_count: int | None = None
    reach_score: int | None = None
    total_prs: int | None = None
    first_seen: int | None = None
    last_seen: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Sponsor":
        sponsor_id = get_str(data, "api_id") or get_str(data, "sponsor_id")
        if sponsor_id is None:
            entity_id = get_str(data, "entity_id") or ""
            sponsor_id = entity_id if entity_id.startswith("en_") else ""
        return cls(
            sponsor_id=sponsor_id,
            name=get_str(data, "name") or get_str(data, "entity_name"),
            url=get_str(data, "url"),
            podcast_count=get_int(data, "podcast_count"),
            episode_count=get_int(data, "episode_count"),
            reach_score=get_int(data, "reach_score"),
            total_prs=get_int(data, "total_prs"),
            first_seen=get_timestamp(data, "first_seen"),
            last_seen=get_timestamp(data, "last_seen"),
            raw=data,
        )


@dataclass(frozen=True)
class Company:
    """A publicly traded issuer (co_...). Trending results also fill the mention counts."""

    company_id: str
    name: str | None = None
    ticker: str | None = None
    exchange: str | None = None
    status: str | None = None
    security_type: str | None = None
    mentions: int | None = None
    ad_mentions: int | None = None
    editorial_mentions: int | None = None
    episodes: int | None = None
    previous_mentions: int | None = None
    momentum: float | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Company":
        return cls(
            company_id=get_str(data, "company_id") or "",
            name=get_str(data, "name"),
            ticker=get_str(data, "ticker"),
            exchange=get_str(data, "exchange"),
            status=get_str(data, "status"),
            security_type=get_str(data, "security_type"),
            mentions=get_int(data, "mentions"),
            ad_mentions=get_int(data, "ad_mentions"),
            editorial_mentions=get_int(data, "editorial_mentions"),
            episodes=get_int(data, "episodes"),
            previous_mentions=get_int(data, "previous_mentions"),
            momentum=get_float(data, "momentum"),
            raw=data,
        )


@dataclass(frozen=True)
class CompanyEpisodeMention:
    """A row from /companies/{company}/episodes: one company's mentions in one episode."""

    mention: CompanyMention
    episode_id: str | None = None
    episode: Episode | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CompanyEpisodeMention":
        episode = as_dict(data.get("episode"))
        return cls(
            mention=CompanyMention.from_dict(data),
            episode_id=get_str(data, "episode_id") or get_str(episode, "episode_id"),
            episode=Episode.from_dict(episode) if episode else None,
            raw=data,
        )


@dataclass(frozen=True)
class Publisher:
    publisher_id: str
    name: str | None = None
    podcast_count: int | None = None
    episode_count: int | None = None
    audience: int | None = None
    verified: bool | None = None
    created_at: int | None = None
    updated_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Publisher":
        return cls(
            publisher_id=get_str(data, "publisher_id") or "",
            name=get_str(data, "publisher_name"),
            podcast_count=get_int(data, "podcast_count"),
            episode_count=get_int(data, "episode_count"),
            audience=get_int(data, "audience"),
            verified=get_bool(data, "verified"),
            created_at=get_timestamp(data, "created_at"),
            updated_at=get_timestamp(data, "updated_at"),
            raw=data,
        )


@dataclass(frozen=True)
class Country:
    code: str
    name: str


@dataclass(frozen=True)
class ChartCategory:
    """A chart category. Apple nests subcategories; Spotify's list is flat."""

    slug: str
    name: str | None = None
    subcategories: list["ChartCategory"] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ChartCategory":
        raw_subs = data.get("subcategories")
        subcategories: list[ChartCategory] = []
        if isinstance(raw_subs, dict):  # Apple: {slug: name}
            for slug in raw_subs:
                subcategories.append(cls(slug=str(slug), name=get_str(raw_subs, slug)))
        else:  # a list of category objects
            subcategories = parse_items(raw_subs, ChartCategory.from_dict)
        return cls(
            slug=get_str(data, "slug") or "",
            name=get_str(data, "name"),
            subcategories=subcategories,
        )


def parse_chart_categories(data: Any) -> list[ChartCategory]:
    """Categories arrive as a list (Spotify) or as an object keyed by slug (Apple)."""
    if isinstance(data, dict):
        return parse_items(list(data.values()), ChartCategory.from_dict)
    return parse_items(as_list(data), ChartCategory.from_dict)


@dataclass(frozen=True)
class ChartShow:
    """A ranked show. movement: NEW | UP | DOWN | UNCHANGED."""

    rank: int | None
    name: str | None = None
    publisher: str | None = None
    movement: str | None = None
    podcast_id: str | None = None
    platform: str | None = None
    trending_score: float | None = None
    audience_size: int | None = None
    best_category: str | None = None
    best_category_rank: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ChartShow":
        best = as_dict(data.get("best_category"))
        return cls(
            rank=get_int(data, "rank"),
            name=get_str(data, "name"),
            publisher=get_str(data, "publisher"),
            movement=get_str(data, "movement"),
            podcast_id=get_str(data, "podcast_id"),
            platform=get_str(data, "platform"),
            trending_score=get_float(data, "trending_score"),
            audience_size=get_int(data, "audience_size"),
            best_category=get_str(best, "category"),
            best_category_rank=get_int(best, "rank"),
            raw=data,
        )


@dataclass(frozen=True)
class SponsoredPodcast:
    """A podcast a sponsor has advertised on (GET /sponsors/{sponsor}/podcasts).

    podcast_id is the pd_ id (sent as "api_id" next to a numeric "podcast_id").
    episode_count is the number of sponsored episodes; prs_score is the Reach Score.
    """

    podcast_id: str
    name: str | None = None
    publisher: str | None = None
    website: str | None = None
    image_url: str | None = None
    episode_count: int | None = None
    prs_score: int | None = None
    first_sponsored: int | None = None
    last_sponsored: int | None = None
    is_active: bool | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SponsoredPodcast":
        podcast_id = get_str(data, "api_id")
        if podcast_id is None:
            fallback = get_str(data, "podcast_id") or ""
            podcast_id = fallback if fallback.startswith("pd_") else ""
        return cls(
            podcast_id=podcast_id,
            name=get_str(data, "name"),
            publisher=get_str(data, "publisher"),
            website=get_str(data, "website"),
            image_url=get_str(data, "image_url"),
            episode_count=get_int(data, "episode_count"),
            prs_score=get_int(data, "prs_score"),
            first_sponsored=get_timestamp(data, "first_sponsored"),
            last_sponsored=get_timestamp(data, "last_sponsored"),
            is_active=get_bool(data, "is_active"),
            raw=data,
        )


@dataclass(frozen=True)
class SponsorTrendPoint:
    """One bucket of a sponsor trend. label is Podscan's display label (e.g. "Nov 10")."""

    label: str | None
    episode_count: int | None = None
    podcast_count: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SponsorTrendPoint":
        return cls(
            label=get_str(data, "label"),
            episode_count=get_int(data, "episode_count"),
            podcast_count=get_int(data, "podcast_count"),
        )


@dataclass(frozen=True)
class SponsorTrend:
    """GET /sponsors/{sponsor}/trend: sponsored episodes and podcasts per bucket."""

    sponsor_id: str
    period: str | None = None
    points: list[SponsorTrendPoint] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SponsorTrend":
        trend = as_dict(data.get("trend"))
        return cls(
            sponsor_id=get_str(data, "sponsor_id") or "",
            period=get_str(data, "period") or get_str(trend, "period"),
            points=parse_items(trend.get("data"), SponsorTrendPoint.from_dict),
        )


@dataclass(frozen=True)
class MentionPoint:
    """One day of company mentions. date is the day's start (UTC) as a Unix timestamp."""

    date: int | None
    mention_count: int | None = None
    ad_mention_count: int | None = None
    editorial_mention_count: int | None = None
    episode_count: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MentionPoint":
        return cls(
            date=get_timestamp(data, "date"),
            mention_count=get_int(data, "mention_count"),
            ad_mention_count=get_int(data, "ad_mention_count"),
            editorial_mention_count=get_int(data, "editorial_mention_count"),
            episode_count=get_int(data, "episode_count"),
        )


@dataclass(frozen=True)
class CompanyTimeseries:
    """GET /companies/{company}/mentions/timeseries: daily mentions (90 days by default)."""

    company_id: str
    start: int | None = None
    end: int | None = None
    points: list[MentionPoint] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CompanyTimeseries":
        return cls(
            company_id=get_str(data, "company_id") or "",
            start=get_timestamp(data, "from"),
            end=get_timestamp(data, "to"),
            points=parse_items(data.get("timeseries"), MentionPoint.from_dict),
        )


def parse_related_topics(data: Any) -> list[TopicRef]:
    """Related topics arrive as an object keyed by internal numeric IDs, or as a list."""
    values = list(data.values()) if isinstance(data, dict) else as_list(data)
    return parse_items(values, TopicRef.from_dict)
