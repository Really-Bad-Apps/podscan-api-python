"""Results of matching known RSS data (enclosure URL, feed + GUID, feed + date) to Podscan."""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import as_dict, get_bool, get_int, get_str, get_timestamp
from podscan_api.models.common import parse_items
from podscan_api.models.episode import Episode
from podscan_api.models.podcast import Podcast


@dataclass(frozen=True)
class EnclosureLookup:
    """GET /episodes/search/by/enclosure-url. skipped_inputs counts URLs that could
    not be used; suggested_enclosures counts URLs Podscan queued for ingestion."""

    episodes: list[Episode] = field(default_factory=list)
    skipped_inputs: int | None = None
    suggested_enclosures: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EnclosureLookup":
        return cls(
            episodes=parse_items(data.get("episodes"), Episode.from_dict),
            skipped_inputs=get_int(data, "skipped_inputs"),
            suggested_enclosures=get_int(data, "suggested_enclosures"),
        )


@dataclass(frozen=True)
class FeedLookup:
    """GET /episodes/search/by/feed-and-guid or feed-and-date.

    podcast is the feed's podcast when Podscan knows the feed. suggested_feed is
    True when the feed was unknown and Podscan queued it for ingestion.
    """

    podcast: Podcast | None = None
    episodes: list[Episode] = field(default_factory=list)
    suggested_feed: bool | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FeedLookup":
        podcast = as_dict(data.get("podcast"))
        return cls(
            podcast=Podcast.from_dict(podcast) if podcast else None,
            episodes=parse_items(data.get("episodes"), Episode.from_dict),
            suggested_feed=get_bool(data, "suggested_feed"),
        )


@dataclass(frozen=True)
class FeedBatchResult:
    """One row of a batch feed lookup: the input echoed back (guid for the GUID
    lookup, posted_at as a Unix timestamp for the date lookup) and what matched.
    A row with no match has an empty lookup.episodes."""

    rss_feed: str | None
    guid: str | None = None
    posted_at: int | None = None
    lookup: FeedLookup = field(default_factory=FeedLookup)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FeedBatchResult":
        return cls(
            rss_feed=get_str(data, "rss_feed"),
            guid=get_str(data, "guid"),
            posted_at=get_timestamp(data, "posted_at"),
            lookup=FeedLookup.from_dict(data),
        )
