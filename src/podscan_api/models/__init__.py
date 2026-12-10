"""Typed response models. Every model keeps the original payload in raw where useful."""

from podscan_api.models.common import Category, IabCategory, Page, Pagination, Team
from podscan_api.models.episode import (
    CompanyMention,
    Episode,
    EpisodeMetadata,
    EpisodePerson,
    EpisodeTopic,
    SponsorSegment,
)
from podscan_api.models.podcast import (
    PlatformRating,
    Podcast,
    PodcastReach,
    PodcastRef,
    SocialLink,
)

__all__ = [
    "Category",
    "CompanyMention",
    "Episode",
    "EpisodeMetadata",
    "EpisodePerson",
    "EpisodeTopic",
    "IabCategory",
    "Page",
    "Pagination",
    "PlatformRating",
    "Podcast",
    "PodcastReach",
    "PodcastRef",
    "SocialLink",
    "SponsorSegment",
    "Team",
]
