"""Apple and Spotify podcast charts."""

from podscan_api.models._parse import as_dict
from podscan_api.models.common import parse_items
from podscan_api.models.discovery import (
    ChartCategory,
    ChartShow,
    Country,
    parse_chart_categories,
)
from podscan_api.resources._base import Resource, path_segment, unwrap

PLATFORMS = ("apple", "spotify")


def _check_platform(platform: str) -> None:
    if platform not in PLATFORMS:
        raise ValueError(f"platform must be one of {PLATFORMS}")


class ChartsResource(Resource):
    def available_countries(self) -> list[Country]:
        """GET /charts/countries/available: countries that have chart data."""
        response = self._get("/charts/countries/available")
        countries: list[Country] = []
        for code, name in as_dict(response.data).items():
            countries.append(Country(code=str(code), name=str(name)))
        return countries

    def categories(self, platform: str, country: str) -> list[ChartCategory]:
        """GET /charts/{platform}/{country}/categories (platform: apple | spotify)."""
        _check_platform(platform)
        response = self._get(f"/charts/{path_segment(platform)}/{path_segment(country)}/categories")
        return parse_chart_categories(unwrap(response.data, "categories"))

    def chart(self, platform: str, country: str, category: str = "all") -> list[ChartShow]:
        """GET /charts/{platform}/{country}/{category}: the ranked shows in one chart."""
        _check_platform(platform)
        response = self._get(
            f"/charts/{path_segment(platform)}/{path_segment(country)}/{path_segment(category)}"
        )
        return parse_items(unwrap(response.data, "shows"), ChartShow.from_dict)

    def trending(self, country: str) -> list[ChartShow]:
        """GET /charts/countries/{country}/trending: fastest-rising shows across platforms."""
        response = self._get(f"/charts/countries/{path_segment(country)}/trending")
        return parse_items(unwrap(response.data, "shows"), ChartShow.from_dict)
