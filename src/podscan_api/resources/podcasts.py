"""Podcast endpoints."""

from podscan_api.exceptions import NotFoundError
from podscan_api.models.common import Page, parse_items
from podscan_api.models.episode import Episode
from podscan_api.models.podcast import Podcast
from podscan_api.params import PodcastEpisodesParams, PodcastSearchParams, TranscriptOptions
from podscan_api.resources._base import Resource, unwrap, unwrap_object
from podscan_api.responses import ApiResponse

MAX_RSS_BATCH = 50


class PodcastsResource(Resource):
    def get(self, podcast_id: str) -> Podcast:
        """GET /podcasts/{podcast}. A merged ID resolves to the surviving podcast;
        check client.last_response.aliases_followed to store the new ID."""
        response = self._get(f"/podcasts/{podcast_id}")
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
        response = self._get(f"/podcasts/{podcast_id}/episodes", query)
        return self._page(response, "episodes", Episode.from_dict)

    def latest_episode(
        self, podcast_id: str, transcript: TranscriptOptions | None = None
    ) -> Episode | None:
        """GET /podcasts/{podcast}/latest/episode (cached ~30s by Podscan)."""
        query = (transcript or TranscriptOptions()).to_params()
        response = self._get(f"/podcasts/{podcast_id}/latest/episode", query)
        data = unwrap_object(response.data, "episode")
        return Episode.from_dict(data) if data else None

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
