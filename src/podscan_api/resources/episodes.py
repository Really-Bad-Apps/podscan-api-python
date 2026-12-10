"""Episode endpoints."""

from dataclasses import dataclass, field

from podscan_api.models._parse import as_dict, get_str_list
from podscan_api.models.common import Page, parse_items
from podscan_api.models.episode import Episode
from podscan_api.models.people import EpisodeEntities
from podscan_api.params import EpisodeSearchParams, RecentEpisodesParams, TranscriptOptions
from podscan_api.resources._base import Resource, unwrap, unwrap_object

MAX_BULK_IDS = 250
MAX_BULK_IDS_WITH_WORD_TIMESTAMPS = 25
MAX_GUID_BATCH = 50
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
        response = self._get(f"/episodes/{episode_id}", query)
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
        if not episode_ids or len(set(episode_ids)) > limit:
            raise ValueError(f"episode_ids must contain 1 to {limit} unique IDs")
        body: dict[str, object] = {"episode_ids": episode_ids}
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
        response = self._get(f"/episodes/{episode_id}/entities", {"role": role})
        return EpisodeEntities.from_dict(as_dict(response.data))

    def download_transcript(self, episode_id: str, file_format: str = "txt") -> str:
        """GET /episodes/{episode}/transcript/download as txt, srt or vtt text."""
        if file_format not in TRANSCRIPT_FORMATS:
            raise ValueError(f"file_format must be one of {TRANSCRIPT_FORMATS}")
        response = self._get(f"/episodes/{episode_id}/transcript/download", {"format": file_format})
        return response.data if isinstance(response.data, str) else ""
