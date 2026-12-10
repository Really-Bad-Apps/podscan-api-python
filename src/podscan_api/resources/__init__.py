"""Endpoint groups exposed as attributes of PodscanClient."""

from podscan_api.resources.catalog import CategoriesResource, TeamsResource
from podscan_api.resources.charts import ChartsResource
from podscan_api.resources.discovery import (
    CompaniesResource,
    EntitiesResource,
    PublishersResource,
    SponsorsResource,
    TopicsResource,
)
from podscan_api.resources.episodes import BulkEpisodesResult, EpisodesResource
from podscan_api.resources.exports import ExportsResource
from podscan_api.resources.platform import IdentityChangesResource, StatsResource
from podscan_api.resources.podcasts import PodcastsResource
from podscan_api.resources.team import TeamResource

__all__ = [
    "BulkEpisodesResult",
    "CategoriesResource",
    "ChartsResource",
    "CompaniesResource",
    "EntitiesResource",
    "EpisodesResource",
    "ExportsResource",
    "IdentityChangesResource",
    "PodcastsResource",
    "PublishersResource",
    "SponsorsResource",
    "StatsResource",
    "TeamResource",
    "TeamsResource",
    "TopicsResource",
]
