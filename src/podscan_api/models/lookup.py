"""Results of matching known RSS data (enclosure URL, feed + GUID, feed + date) to Podscan."""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import as_dict, get_bool, get_int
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
