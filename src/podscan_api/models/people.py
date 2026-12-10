"""Who is on a podcast: guests, hosts and sponsors (analysis, latest, per episode)."""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import (
    as_dict,
    get_bool,
    get_int,
    get_str,
    get_str_list,
    get_timestamp,
)
from podscan_api.models.common import parse_items
from podscan_api.models.episode import EpisodePerson


@dataclass(frozen=True)
class AnalysisPerson:
    """A guest or host across a podcast's recent episodes."""

    name: str | None
    company: str | None = None
    industry: str | None = None
    occupation: str | None = None
    episode_count: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AnalysisPerson":
        return cls(
            name=get_str(data, "name"),
            company=get_str(data, "company"),
            industry=get_str(data, "industry"),
            occupation=get_str(data, "occupation"),
            episode_count=get_int(data, "episode_count"),
        )


@dataclass(frozen=True)
class AnalysisSponsor:
    """A sponsor across a podcast's recent episodes."""

    name: str | None
    product_mentioned: str | None = None
    url: str | None = None
    episode_count: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AnalysisSponsor":
        return cls(
            name=get_str(data, "name"),
            product_mentioned=get_str(data, "product_mentioned"),
            url=get_str(data, "url"),
            episode_count=get_int(data, "episode_count"),
        )


@dataclass(frozen=True)
class CatchupSummary:
    """Summary of the podcast's most recent analysed episode."""

    episode_id: str | None
    episode_title: str | None = None
    posted_at: int | None = None
    summary_paragraph: str | None = None
    summary_single_sentence: str | None = None
    summary_keywords: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Any) -> "CatchupSummary | None":
        values = as_dict(data)
        if not values:
            return None
        return cls(
            episode_id=get_str(values, "episode_id"),
            episode_title=get_str(values, "episode_title"),
            posted_at=get_timestamp(values, "posted_at"),
            summary_paragraph=get_str(values, "summary_paragraph"),
            summary_single_sentence=get_str(values, "summary_single_sentence"),
            summary_keywords=get_str_list(values, "summary_keywords"),
        )


@dataclass(frozen=True)
class PodcastAnalysis:
    """GET /podcasts/{podcast}/analysis: people and sponsors over episodes_analyzed episodes."""

    podcast_id: str
    podcast_name: str | None = None
    episodes_analyzed: int | None = None
    guests: list[AnalysisPerson] = field(default_factory=list)
    hosts: list[AnalysisPerson] = field(default_factory=list)
    sponsors: list[AnalysisSponsor] = field(default_factory=list)
    catchup_summary: CatchupSummary | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PodcastAnalysis":
        return cls(
            podcast_id=get_str(data, "podcast_id") or "",
            podcast_name=get_str(data, "podcast_name"),
            episodes_analyzed=get_int(data, "episodes_analyzed"),
            guests=parse_items(data.get("guests"), AnalysisPerson.from_dict),
            hosts=parse_items(data.get("hosts"), AnalysisPerson.from_dict),
            sponsors=parse_items(data.get("sponsors"), AnalysisSponsor.from_dict),
            catchup_summary=CatchupSummary.from_dict(data.get("catchup_summary")),
            raw=data,
        )


def _guest(data: dict[str, Any]) -> EpisodePerson:
    return EpisodePerson.from_prefixed(data, "guest")


@dataclass(frozen=True)
class LatestGuests:
    """GET /podcasts/{podcast}/latest/guest: the newest episode that had guests."""

    episode_id: str
    episode_title: str | None = None
    posted_at: int | None = None
    guests: list[EpisodePerson] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LatestGuests":
        return cls(
            episode_id=get_str(data, "episode_id") or "",
            episode_title=get_str(data, "episode_title"),
            posted_at=get_timestamp(data, "posted_at"),
            guests=parse_items(data.get("guests"), _guest),
        )


@dataclass(frozen=True)
class EpisodeSponsor:
    """A sponsor of one episode."""

    name: str | None
    url: str | None = None
    is_commercial: bool | None = None
    product_mentioned: str | None = None
    speaker_label: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EpisodeSponsor":
        return cls(
            name=get_str(data, "sponsor_name"),
            url=get_str(data, "sponsor_url"),
            is_commercial=get_bool(data, "sponsor_is_commercial"),
            product_mentioned=get_str(data, "sponsor_product_mentioned"),
            speaker_label=get_str(data, "speaker_label"),
        )


@dataclass(frozen=True)
class LatestSponsors:
    """GET /podcasts/{podcast}/latest/sponsor: the newest episode that had sponsors."""

    episode_id: str
    episode_title: str | None = None
    posted_at: int | None = None
    sponsors: list[EpisodeSponsor] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LatestSponsors":
        return cls(
            episode_id=get_str(data, "episode_id") or "",
            episode_title=get_str(data, "episode_title"),
            posted_at=get_timestamp(data, "posted_at"),
            sponsors=parse_items(data.get("sponsors"), EpisodeSponsor.from_dict),
        )


@dataclass(frozen=True)
class EpisodeEntity:
    """A linked entity (en_...) on an episode. url is set for organizations."""

    entity_id: str
    name: str | None = None
    entity_type: str | None = None
    company: str | None = None
    industry: str | None = None
    occupation: str | None = None
    url: str | None = None
    speaker_label: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EpisodeEntity":
        metadata = as_dict(data.get("metadata"))
        return cls(
            entity_id=get_str(data, "id") or get_str(data, "entity_id") or "",
            name=get_str(data, "name"),
            entity_type=get_str(data, "type"),
            company=get_str(metadata, "company"),
            industry=get_str(metadata, "industry"),
            occupation=get_str(metadata, "occupation"),
            url=get_str(metadata, "url"),
            speaker_label=get_str(metadata, "speaker_label"),
            raw=data,
        )


@dataclass(frozen=True)
class EpisodeEntities:
    """GET /episodes/{episode}/entities, grouped by role."""

    episode_id: str
    hosts: list[EpisodeEntity] = field(default_factory=list)
    guests: list[EpisodeEntity] = field(default_factory=list)
    sponsors: list[EpisodeEntity] = field(default_factory=list)
    producers: list[EpisodeEntity] = field(default_factory=list)
    mentions: list[EpisodeEntity] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EpisodeEntities":
        groups = as_dict(data.get("entities"))
        return cls(
            episode_id=get_str(data, "episode_id") or "",
            hosts=parse_items(groups.get("hosts"), EpisodeEntity.from_dict),
            guests=parse_items(groups.get("guests"), EpisodeEntity.from_dict),
            sponsors=parse_items(groups.get("sponsors"), EpisodeEntity.from_dict),
            producers=parse_items(groups.get("producers"), EpisodeEntity.from_dict),
            mentions=parse_items(groups.get("mentions"), EpisodeEntity.from_dict),
        )
