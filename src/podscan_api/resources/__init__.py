"""Endpoint groups exposed as attributes of PodscanClient."""

from podscan_api.resources.catalog import CategoriesResource, TeamsResource
from podscan_api.resources.episodes import BulkEpisodesResult, EpisodesResource
from podscan_api.resources.podcasts import PodcastsResource

__all__ = [
    "BulkEpisodesResult",
    "CategoriesResource",
    "EpisodesResource",
    "PodcastsResource",
    "TeamsResource",
]
