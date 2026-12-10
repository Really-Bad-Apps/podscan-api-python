"""PodscanClient: the entry point of the library."""

import time
from collections.abc import Mapping
from types import TracebackType
from typing import Any

import httpx

from podscan_api.config import PodscanConfig
from podscan_api.exceptions import PodscanConfigError
from podscan_api.resources import (
    CategoriesResource,
    ChartsResource,
    CompaniesResource,
    EntitiesResource,
    EpisodesResource,
    ExportsResource,
    IdentityChangesResource,
    PodcastsResource,
    PublishersResource,
    SponsorsResource,
    StatsResource,
    TeamResource,
    TeamsResource,
    TopicsResource,
)
from podscan_api.responses import ApiResponse, RateLimitInfo
from podscan_api.transport import RequestSpec, Sleeper, Transport


class PodscanClient:
    """Synchronous client for the Podscan REST API.

    Use as a context manager, or call close() when done:

        with PodscanClient(PodscanConfig.from_env()) as client:
            page = client.episodes.search(EpisodeSearchParams(query="openai"))

    Endpoint groups: podcasts, episodes, categories, teams, topics, entities,
    sponsors, companies, publishers, charts, stats, identity_changes, exports,
    and team (alerts, lists, reports for the configured team ID). Endpoints
    without a typed wrapper are reachable through get() / request().
    """

    def __init__(
        self,
        config: PodscanConfig,
        http_client: httpx.Client | None = None,
        sleeper: Sleeper = time.sleep,
    ) -> None:
        self.config = config
        self._transport = Transport(config, http_client=http_client, sleeper=sleeper)
        self.podcasts = PodcastsResource(self)
        self.episodes = EpisodesResource(self)
        self.categories = CategoriesResource(self)
        self.teams = TeamsResource(self)
        self.topics = TopicsResource(self)
        self.entities = EntitiesResource(self)
        self.sponsors = SponsorsResource(self)
        self.companies = CompaniesResource(self)
        self.publishers = PublishersResource(self)
        self.charts = ChartsResource(self)
        self.team = TeamResource(self)
        self.stats = StatsResource(self)
        self.identity_changes = IdentityChangesResource(self)
        self.exports = ExportsResource(self)

    @classmethod
    def from_env(cls) -> "PodscanClient":
        """Build a client from PODSCAN_API_KEY / PODSCAN_TEAM_ID / PODSCAN_BASE_URL."""
        return cls(PodscanConfig.from_env())

    def __enter__(self) -> "PodscanClient":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._transport.close()

    @property
    def last_rate_limit(self) -> RateLimitInfo:
        """Rate-limit headers from the most recent response."""
        return self._transport.last_rate_limit

    @property
    def last_response(self) -> ApiResponse | None:
        """The most recent successful response (rate limits, aliases_followed)."""
        return self._transport.last_response

    def team_id(self, team_id: str | None = None) -> str:
        """The given team ID, else the configured one; raises if neither is set."""
        resolved = team_id or self.config.team_id
        if not resolved:
            raise PodscanConfigError(
                "This endpoint needs a team ID: pass team_id or set PODSCAN_TEAM_ID"
            )
        return resolved

    def request(self, spec: RequestSpec) -> ApiResponse:
        """Send any request. Escape hatch for endpoints without a typed wrapper."""
        return self._transport.request(spec)

    def get(self, path: str, params: Mapping[str, Any] | None = None) -> ApiResponse:
        """GET a path relative to the base URL."""
        return self.request(RequestSpec(method="GET", path=path, params=params or {}))
