"""Topics, entities, sponsors, companies and publishers."""

from podscan_api.models.common import Page, parse_items
from podscan_api.models.discovery import (
    Company,
    CompanyEpisodeMention,
    Entity,
    EntityAppearance,
    Publisher,
    Sponsor,
    Topic,
)
from podscan_api.models.episode import Episode
from podscan_api.params import EntitySearchParams, PageParams, SearchParams, TranscriptOptions
from podscan_api.resources._base import Resource, unwrap, unwrap_object


class TopicsResource(Resource):
    def trending(self, timeframe: str = "weekly", limit: int | None = None) -> list[Topic]:
        """GET /topics/trending. timeframe: daily | weekly | monthly; limit up to 100."""
        response = self._get("/topics/trending", {"timeframe": timeframe, "limit": limit})
        return parse_items(unwrap(response.data, "topics"), Topic.from_dict)

    def search(self, params: SearchParams) -> Page[Topic]:
        """GET /topics/search."""
        response = self._get("/topics/search", params.to_params())
        return self._page(response, "topics", Topic.from_dict)

    def get(self, topic_id: str) -> Topic:
        """GET /topics/{topic}: momentum, recent occurrences, related topics."""
        response = self._get(f"/topics/{topic_id}")
        return Topic.from_dict(unwrap_object(response.data, "topic") or {})

    def episodes(
        self,
        topic_id: str,
        paging: PageParams | None = None,
        transcript: TranscriptOptions | None = None,
    ) -> Page[Episode]:
        """GET /topics/{topic}/episodes."""
        query = (paging or PageParams()).to_params()
        query.update((transcript or TranscriptOptions()).to_params())
        response = self._get(f"/topics/{topic_id}/episodes", query)
        return self._page(response, "episodes", Episode.from_dict)


class EntitiesResource(Resource):
    def search(self, params: EntitySearchParams) -> Page[Entity]:
        """GET /entities/search: people and organizations seen as hosts, guests, sponsors."""
        response = self._get("/entities/search", params.to_params())
        return self._page(response, "entities", Entity.from_dict)

    def get(self, entity_id: str) -> Entity:
        """GET /entities/{entity}."""
        response = self._get(f"/entities/{entity_id}")
        return Entity.from_dict(unwrap_object(response.data, "entity") or {})

    def appearances(
        self, entity_id: str, paging: PageParams | None = None
    ) -> Page[EntityAppearance]:
        """GET /entities/{entity}/appearances: each episode the entity appeared on, by role."""
        query = (paging or PageParams()).to_params()
        response = self._get(f"/entities/{entity_id}/appearances", query)
        return self._page(response, "appearances", EntityAppearance.from_dict)


class SponsorsResource(Resource):
    def top(self, sort: str = "reach", limit: int | None = None) -> list[Sponsor]:
        """GET /sponsors. sort: reach | podcast_count | rising."""
        response = self._get("/sponsors", {"sort": sort, "limit": limit})
        return parse_items(unwrap(response.data, "sponsors"), Sponsor.from_dict)

    def get(self, sponsor_id: str) -> Sponsor:
        """GET /sponsors/{sponsor}. Takes the en_... ID (Sponsor.sponsor_id), not the
        numeric entity ID; Podscan rejects that with HTTP 406."""
        response = self._get(f"/sponsors/{sponsor_id}")
        return Sponsor.from_dict(unwrap_object(response.data, "sponsor") or {})


class CompaniesResource(Resource):
    def trending(self, window: str = "weekly", limit: int | None = None) -> list[Company]:
        """GET /companies/trending: most-mentioned public companies. window: daily | weekly."""
        response = self._get("/companies/trending", {"window": window, "limit": limit})
        return parse_items(unwrap(response.data, "trending_companies"), Company.from_dict)

    def get(self, company_id: str) -> Company:
        """GET /companies/{company}."""
        response = self._get(f"/companies/{company_id}")
        return Company.from_dict(unwrap_object(response.data, "company") or {})

    def episodes(
        self, company_id: str, paging: PageParams | None = None
    ) -> Page[CompanyEpisodeMention]:
        """GET /companies/{company}/episodes: episodes that mention the company."""
        query = (paging or PageParams()).to_params()
        response = self._get(f"/companies/{company_id}/episodes", query)
        return self._page(response, "episodes", CompanyEpisodeMention.from_dict)


class PublishersResource(Resource):
    def search(self, params: SearchParams) -> Page[Publisher]:
        """GET /publishers/search."""
        response = self._get("/publishers/search", params.to_params())
        return self._page(response, "publishers", Publisher.from_dict)

    def get(self, publisher_id: str) -> Publisher:
        """GET /publishers/{publisher}."""
        response = self._get(f"/publishers/{publisher_id}")
        return Publisher.from_dict(unwrap_object(response.data, "publisher") or {})
