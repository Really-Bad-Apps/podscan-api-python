"""Podcast endpoints."""

from typing import Any

from podscan_api.exceptions import NotFoundError
from podscan_api.models._parse import as_dict
from podscan_api.models.common import Page, parse_items
from podscan_api.models.charts import ChartHistory, Discovery
from podscan_api.models.audience import Demographics, PodcastBrandSafety
from podscan_api.models.episode import Episode
from podscan_api.models.overlap import AudienceOverlap, PodcastRankings
from podscan_api.models.people import LatestGuests, LatestSponsors, PodcastAnalysis
from podscan_api.models.podcast import Podcast
from podscan_api.params import (
    DiscoverParams,
    RankingsParams,
    AudienceOverlapParams,
    PodcastEpisodesParams,
    PodcastSearchParams,
    TranscriptOptions,
)
from podscan_api.resources._base import Resource, path_segment, unwrap, unwrap_object
from podscan_api.responses import ApiResponse
from podscan_api.transport import RequestSpec

MAX_RSS_BATCH = 50
RANKINGS_TIMEOUT_SECONDS = 120.0


class PodcastsResource(Resource):
    def get(self, podcast_id: str) -> Podcast:
        """GET /podcasts/{podcast}. A merged ID resolves to the surviving podcast;
        check client.last_response.aliases_followed to store the new ID."""
        response = self._get(f"/podcasts/{path_segment(podcast_id)}")
        return Podcast.from_dict(unwrap_object(response.data, "podcast") or {})

    def search(self, params: PodcastSearchParams) -> Page[Podcast]:
        """GET /podcasts/search: full-text search (supports AND/OR/NOT, "phrases", word*)."""
        response = self._get("/podcasts/search", params.to_params())
        return self._page(response, "podcasts", Podcast.from_dict)

    def episodes(
        self, podcast_id: str, params: PodcastEpisodesParams | None = None
    ) -> Page[Episode]:
        """GET /podcasts/{podcast}/episodes."""
        query = (params or PodcastEpisodesParams()).to_params()
        response = self._get(f"/podcasts/{path_segment(podcast_id)}/episodes", query)
        return self._page(response, "episodes", Episode.from_dict)

    def latest_episode(
        self, podcast_id: str, transcript: TranscriptOptions | None = None
    ) -> Episode | None:
        """GET /podcasts/{podcast}/latest/episode (cached ~30s by Podscan)."""
        query = (transcript or TranscriptOptions()).to_params()
        response = self._get(f"/podcasts/{path_segment(podcast_id)}/latest/episode", query)
        data = unwrap_object(response.data, "episode")
        return Episode.from_dict(data) if data else None

    def rankings(
        self,
        params: RankingsParams | None = None,
        timeout_seconds: float = RANKINGS_TIMEOUT_SECONDS,
    ) -> PodcastRankings:
        """GET /podcasts/rankings: podcasts ordered by Reach Score.

        Slow on Podscan's side (over 30s observed even for limit=5), so this call
        waits up to timeout_seconds (120 by default) instead of the client default.
        """
        spec = RequestSpec(
            method="GET",
            path="/podcasts/rankings",
            params=(params or RankingsParams()).to_params(),
            timeout_seconds=timeout_seconds,
        )
        response = self._client.request(spec)
        return PodcastRankings.from_dict(as_dict(response.data))

    def related(self, podcast_id: str, similarity_source: str | None = None) -> list[Podcast]:
        """GET /podcasts/{podcast}/related_podcasts: similar shows as full podcast records
        (no similarity score is returned; order is Podscan's)."""
        params = {"similarity_source": similarity_source}
        response = self._get(f"/podcasts/{path_segment(podcast_id)}/related_podcasts", params)
        return parse_items(unwrap(response.data, "related_podcasts"), Podcast.from_dict)

    def audience_overlap(
        self, podcast_id: str, params: AudienceOverlapParams | None = None
    ) -> AudienceOverlap:
        """GET /podcasts/{podcast}/audience-overlap: shows that share listeners, from
        Podscan's analytics sample. Empty results with source.reason set when there
        is not enough listener data (e.g. insufficient_listener_data)."""
        query = (params or AudienceOverlapParams()).to_params()
        response = self._get(f"/podcasts/{path_segment(podcast_id)}/audience-overlap", query)
        return AudienceOverlap.from_dict(as_dict(response.data))

    def analysis(self, podcast_id: str) -> PodcastAnalysis:
        """GET /podcasts/{podcast}/analysis: guests, hosts and sponsors across recent
        episodes (with episode counts), plus a summary of the latest episode."""
        response = self._get(f"/podcasts/{path_segment(podcast_id)}/analysis")
        return PodcastAnalysis.from_dict(unwrap_object(response.data, "analysis") or {})

    def latest_guests(self, podcast_id: str) -> LatestGuests | None:
        """GET /podcasts/{podcast}/latest/guest: guests of the newest episode that had any.
        None when the podcast has no episode with guests."""
        data = self._optional(f"/podcasts/{path_segment(podcast_id)}/latest/guest")
        return LatestGuests.from_dict(data) if data else None

    def latest_sponsors(self, podcast_id: str) -> LatestSponsors | None:
        """GET /podcasts/{podcast}/latest/sponsor: sponsors of the newest sponsored episode.
        None when the podcast has no sponsored episode."""
        data = self._optional(f"/podcasts/{path_segment(podcast_id)}/latest/sponsor")
        return LatestSponsors.from_dict(data) if data else None

    def demographics(self, podcast_id: str) -> Demographics | None:
        """GET /podcasts/{podcast}/demographics: estimated audience profile across
        recent episodes. None when Podscan has no demographics for the show (404)."""
        data = self._get_object(f"/podcasts/{path_segment(podcast_id)}/demographics")
        return Demographics.from_dict(data) if data else None

    def brand_safety(self, podcast_id: str) -> PodcastBrandSafety | None:
        """GET /podcasts/{podcast}/brand-safety: GARM categories from the latest
        assessed episode, plus a risk summary over the last 10. None on 404."""
        data = self._get_object(f"/podcasts/{path_segment(podcast_id)}/brand-safety")
        return PodcastBrandSafety.from_dict(data) if data else None

    def chart_history(self, podcast_id: str, days: int | None = None) -> ChartHistory:
        """GET /podcasts/{podcast}/chart-history: daily ranks on every chart the show
        appears in, plus trend per chart. days 7-30 (Podscan's default when None)."""
        response = self._get(f"/podcasts/{path_segment(podcast_id)}/chart-history", {"days": days})
        return ChartHistory.from_dict(as_dict(response.data))

    def discover(self, podcast_id: str, params: DiscoverParams | None = None) -> Discovery:
        """GET /podcasts/{podcast}/discover: similar shows from Podscan's vector
        indices, each with a 0-1 similarity_score, closest first."""
        query = (params or DiscoverParams()).to_params()
        response = self._get(f"/podcasts/{path_segment(podcast_id)}/discover", query)
        return Discovery.from_dict(as_dict(response.data))

    def _optional(self, path: str) -> dict[str, Any] | None:
        """A flat object, or None on 404 or when the payload names no episode."""
        try:
            response = self._get(path)
        except NotFoundError:
            return None
        data = response.data
        if isinstance(data, dict) and data.get("episode_id"):
            return data
        return None

    def find_by_itunes_id(self, itunes_id: str) -> Podcast | None:
        """GET /podcasts/search/by/itunesid; None when not found."""
        return self._find_one("/podcasts/search/by/itunesid", "itunes_id", itunes_id)

    def find_by_spotify_id(self, spotify_id: str) -> Podcast | None:
        """GET /podcasts/search/by/spotifyid; None when not found."""
        return self._find_one("/podcasts/search/by/spotifyid", "spotify_id", spotify_id)

    def find_by_guid(self, guid: str) -> Podcast | None:
        """GET /podcasts/search/by/guid (podcast:guid); None when not found."""
        return self._find_one("/podcasts/search/by/guid", "guid", guid)

    def find_by_rss(self, feed_urls: list[str], fuzzy_match: bool | None = None) -> list[Podcast]:
        """GET /podcasts/search/by/rss for up to 50 feed URLs.

        Each result carries rss_url / rss_url_normalized for matching back to input.
        """
        if not feed_urls or len(feed_urls) > MAX_RSS_BATCH:
            raise ValueError(f"feed_urls must contain 1 to {MAX_RSS_BATCH} URLs")
        params = {"rss_feeds": feed_urls, "fuzzy_match": fuzzy_match}
        response = self._get("/podcasts/search/by/rss", params)
        return parse_items(unwrap(response.data, "podcasts"), Podcast.from_dict)

    def _find_one(self, path: str, param: str, value: str) -> Podcast | None:
        try:
            response: ApiResponse = self._get(path, {param: value})
        except NotFoundError:
            return None
        data = unwrap_object(response.data, "podcast")
        if data is None:
            data = unwrap_object(response.data, "podcasts")
        return Podcast.from_dict(data) if data else None
