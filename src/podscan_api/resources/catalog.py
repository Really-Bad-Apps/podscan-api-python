"""Reference data: categories and teams."""

from podscan_api.models.common import Category, Team, parse_items
from podscan_api.resources._base import Resource, unwrap


class CategoriesResource(Resource):
    def list(self) -> list[Category]:
        """GET /categories: every podcast genre category (cached 15 min by Podscan)."""
        response = self._get("/categories")
        return parse_items(unwrap(response.data, "categories"), Category.from_dict)


class TeamsResource(Resource):
    def list(self) -> list[Team]:
        """GET /teams: the teams this API key can act for."""
        response = self._get("/teams")
        return parse_items(unwrap(response.data, "teams"), Team.from_dict)
