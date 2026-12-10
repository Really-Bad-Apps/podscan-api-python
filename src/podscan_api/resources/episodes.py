"""Episode endpoints."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import as_dict, get_str_list
from podscan_api.models.common import Page, parse_items
from podscan_api.exceptions import NotFoundError
from podscan_api.models.audience import Demographics, EpisodeBrandSafety
from podscan_api.models.episode import Episode
from podscan_api.models.lookup import EnclosureLookup, FeedBatchResult, FeedLookup
from podscan_api.models.people import EpisodeEntities
from podscan_api.params import (
    EpisodeSearchParams,
    FeedDateQuery,
    FeedGuidQuery,
    RecentEpisodesParams,
    TranscriptOptions,
)
from podscan_api.resources._base import Resource, path_segment, unwrap, unwrap_object
from podscan_api.responses import ApiResponse
from podscan_api.timeutil import format_datetime

MAX_BULK_IDS = 250
MAX_BULK_IDS_WITH_WORD_TIMESTAMPS = 25
MAX_GUID_BATCH = 50
MAX_ENCLOSURE_BATCH = 50
MAX_TOLERANCE_HOURS = 168
MAX_FEED_BATCH = 50
TRANSCRIPT_FORMATS = ("txt", "srt", "vtt")


@dataclass(frozen=True)
class BulkEpisodesResult:
    """POST /episodes/bulk: found episodes plus the IDs that were not."""

    episodes: list[Episode]
    invalid_ids: list[str] = field(default_factory=list)
    not_found_ids: list[str] = field(default_factory=list)


class EpisodesResource(Resource):
    def get(self, episode_id: str, transcript: TranscriptOptions | None = None) -> Episode:
        """GET /episodes/{episode}."""
        query = (transcript or TranscriptOptions()).to_params()
        response = self._get(f"/episodes/{path_segment(episode_id)}", query)
        return Episode.from_dict(unwrap_object(response.data, "episode") or {})

    def search(self, params: EpisodeSearchParams) -> Page[Episode]:
        """GET /episodes/search: full-text search over transcripts, titles, descriptions."""
        response = self._get("/episodes/search", params.to_params())
        return self._page(response, "episodes", Episode.from_dict)

    def recent(self, params: RecentEpisodesParams | None = None) -> list[Episode]:
        """GET /episodes/recent: most recently ingested and transcribed episodes."""
        query = (params or RecentEpisodesParams()).to_params()
        response = self._get("/episodes/recent", query)
        return parse_items(unwrap(response.data, "episodes"), Episode.from_dict)

    def bulk(
        self, episode_ids: list[str], transcript: TranscriptOptions | None = None
    ) -> BulkEpisodesResult:
        """POST /episodes/bulk: up to 250 episodes in one request (25 with word timestamps).

        Counts as one request against the rate limit whatever the number of IDs.
        """
        options = transcript or TranscriptOptions()
        limit = MAX_BULK_IDS_WITH_WORD_TIMESTAMPS if options.word_level_timestamps else MAX_BULK_IDS
        unique_ids = list(dict.fromkeys(episode_ids))
        if not unique_ids or len(unique_ids) > limit:
            raise ValueError(f"episode_ids must contain 1 to {limit} unique IDs")
        body: dict[str, object] = {"episode_ids": unique_ids}
        for key, value in options.to_params().items():
            if value is not None:
                body[key] = value
        response = self._post("/episodes/bulk", body, idempotent=True)
        data = as_dict(response.data)
        return BulkEpisodesResult(
            episodes=parse_items(data.get("episodes"), Episode.from_dict),
            invalid_ids=get_str_list(data, "invalid_ids"),
            not_found_ids=get_str_list(data, "not_found_ids"),
        )

    def find_by_guid(
        self, guids: list[str], transcript: TranscriptOptions | None = None
    ) -> list[Episode]:
        """GET /episodes/search/by/guid for up to 50 RSS <guid> values."""
        if not guids or len(guids) > MAX_GUID_BATCH:
            raise ValueError(f"guids must contain 1 to {MAX_GUID_BATCH} values")
        query = (transcript or TranscriptOptions()).to_params()
        query["guids"] = guids
        response = self._get("/episodes/search/by/guid", query)
        return parse_items(unwrap(response.data, "episodes"), Episode.from_dict)

    def entities(self, episode_id: str, role: str | None = None) -> EpisodeEntities:
        """GET /episodes/{episode}/entities: linked hosts, guests, sponsors, producers
        and mentions (en_ IDs, usable with client.entities). role narrows to one group,
        e.g. "guest"; the other groups then come back empty."""
        response = self._get(f"/episodes/{path_segment(episode_id)}/entities", {"role": role})
        return EpisodeEntities.from_dict(as_dict(response.data))

    def demographics(self, episode_id: str) -> Demographics | None:
        """GET /episodes/{episode}/demographics: estimated audience for one episode,
        with a reason for each headline field. None when not analysed (404)."""
        data = self._get_object(f"/episodes/{path_segment(episode_id)}/demographics")
        if data is None:
            return None
        inner = unwrap_object(data, "demographics")
        return Demographics.from_dict(inner) if inner else None

    def brand_safety(self, episode_id: str) -> EpisodeBrandSafety | None:
        """GET /episodes/{episode}/brand-safety: GARM assessment of one episode.
        None when the episode has not been assessed (404)."""
        data = self._get_object(f"/episodes/{path_segment(episode_id)}/brand-safety")
        return EpisodeBrandSafety.from_dict(data) if data else None

    def find_by_enclosure_urls(
        self, enclosure_urls: list[str], fuzzy_match: bool | None = None
    ) -> EnclosureLookup:
        """GET /episodes/search/by/enclosure-url for up to 50 audio (enclosure) URLs.

        fuzzy_match (Podscan's default: on) ignores tracking prefixes and query noise.
        Results carry episode_audio_url for matching back to the input.
        """
        if not enclosure_urls or len(enclosure_urls) > MAX_ENCLOSURE_BATCH:
            raise ValueError(f"enclosure_urls must contain 1 to {MAX_ENCLOSURE_BATCH} URLs")
        key = "enclosure_url" if len(enclosure_urls) == 1 else "enclosure_urls"
        value: str | list[str] = enclosure_urls[0] if len(enclosure_urls) == 1 else enclosure_urls
        params = {key: value, "fuzzy_match": fuzzy_match}
        response = self._lookup("/episodes/search/by/enclosure-url", params)
        return EnclosureLookup.from_dict(as_dict(response.data if response else None))

    def find_by_feed_and_guid(self, rss_feed: str, guid: str) -> FeedLookup:
        """GET /episodes/search/by/feed-and-guid: the episode with this RSS <guid> in this feed."""
        params = {"rss_feed": rss_feed, "guid": guid}
        response = self._lookup("/episodes/search/by/feed-and-guid", params)
        return FeedLookup.from_dict(as_dict(response.data if response else None))

    def find_by_feed_and_date(
        self, rss_feed: str, posted_at: int, tolerance_hours: int | None = None
    ) -> FeedLookup:
        """GET /episodes/search/by/feed-and-date: episodes in this feed posted within
        tolerance_hours (max 168) of posted_at (Unix timestamp).

        Can return several candidates: episodes released together are often seconds
        apart, so confirm with the title or GUID when it matters.
        """
        _check_tolerance(tolerance_hours)
        params = {
            "rss_feed": rss_feed,
            "posted_at": format_datetime(posted_at),
            "tolerance_hours": tolerance_hours,
        }
        response = self._lookup("/episodes/search/by/feed-and-date", params)
        return FeedLookup.from_dict(as_dict(response.data if response else None))

    def find_by_feed_and_guids(self, queries: list[FeedGuidQuery]) -> list[FeedBatchResult]:
        """Batch form of find_by_feed_and_guid: up to 50 (feed, GUID) pairs in one
        request. One result per query, in order; unmatched rows have no episodes."""
        params: dict[str, Any] = {}
        for index, query in enumerate(_checked_batch(queries)):
            params[f"items[{index}][rss_feed]"] = query.rss_feed
            params[f"items[{index}][guid]"] = query.guid
        return self._batch("/episodes/search/by/feed-and-guid", params)

    def find_by_feed_and_dates(
        self, queries: list[FeedDateQuery], tolerance_hours: int | None = None
    ) -> list[FeedBatchResult]:
        """Batch form of find_by_feed_and_date: up to 50 (feed, posted_at) pairs.
        tolerance_hours (max 168) applies to every row. Rows can match several
        episodes, as with the single lookup."""
        _check_tolerance(tolerance_hours)
        params: dict[str, Any] = {"tolerance_hours": tolerance_hours}
        for index, query in enumerate(_checked_batch(queries)):
            params[f"items[{index}][rss_feed]"] = query.rss_feed
            params[f"items[{index}][posted_at]"] = format_datetime(query.posted_at)
        return self._batch("/episodes/search/by/feed-and-date", params)

    def _batch(self, path: str, params: Mapping[str, Any]) -> list[FeedBatchResult]:
        response = self._lookup(path, params)
        if response is None:
            return []
        return parse_items(unwrap(response.data, "results"), FeedBatchResult.from_dict)

    def _lookup(self, path: str, params: Mapping[str, Any]) -> ApiResponse | None:
        """A lookup that finds nothing may answer 404; treat that as an empty result."""
        try:
            return self._get(path, params)
        except NotFoundError:
            return None

    def download_transcript(self, episode_id: str, file_format: str = "txt") -> str:
        """GET /episodes/{episode}/transcript/download as txt, srt or vtt text."""
        if file_format not in TRANSCRIPT_FORMATS:
            raise ValueError(f"file_format must be one of {TRANSCRIPT_FORMATS}")
        response = self._get(
            f"/episodes/{path_segment(episode_id)}/transcript/download", {"format": file_format}
        )
        return response.data if isinstance(response.data, str) else ""


def _check_tolerance(tolerance_hours: int | None) -> None:
    if tolerance_hours is not None and not 0 <= tolerance_hours <= MAX_TOLERANCE_HOURS:
        raise ValueError(f"tolerance_hours must be 0 to {MAX_TOLERANCE_HOURS}")


def _checked_batch(queries: list[Any]) -> list[Any]:
    if not 1 <= len(queries) <= MAX_FEED_BATCH:
        raise ValueError(f"send 1 to {MAX_FEED_BATCH} queries per batch")
    return queries
