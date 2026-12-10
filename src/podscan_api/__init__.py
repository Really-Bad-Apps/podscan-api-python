"""
Typed Python client for the Podscan.fm REST API
"""

from podscan_api._version import __version__
from podscan_api.client import PodscanClient
from podscan_api.config import PodscanConfig
from podscan_api.exceptions import (
    ActionLimitError,
    APIErrorDetails,
    AuthenticationError,
    ConcurrencyLimitError,
    ConflictError,
    DailyLimitError,
    InvalidRequestError,
    NotFoundError,
    PerMinuteLimitError,
    PermissionDeniedError,
    PodscanAPIError,
    PodscanConfigError,
    PodscanError,
    PodscanTransportError,
    RateLimitError,
    ServerError,
    ServiceUnavailableError,
)
from podscan_api.params import (
    AudienceOverlapParams,
    DiscoverParams,
    EntitySearchParams,
    EpisodeSearchParams,
    FeedDateQuery,
    FeedGuidQuery,
    PageParams,
    PodcastEpisodesParams,
    PodcastSearchParams,
    RankingsParams,
    RecentEpisodesParams,
    SearchParams,
    SponsorPodcastsParams,
    TranscriptOptions,
)
from podscan_api.resources import BulkEpisodesResult
from podscan_api.responses import AliasFollowed, ApiResponse, RateLimitInfo
from podscan_api.transport import RequestSpec

__all__ = [
    "__version__",
    "ActionLimitError",
    "AliasFollowed",
    "APIErrorDetails",
    "ApiResponse",
    "AudienceOverlapParams",
    "DiscoverParams",
    "AuthenticationError",
    "BulkEpisodesResult",
    "ConcurrencyLimitError",
    "ConflictError",
    "DailyLimitError",
    "EntitySearchParams",
    "EpisodeSearchParams",
    "FeedDateQuery",
    "FeedGuidQuery",
    "InvalidRequestError",
    "NotFoundError",
    "PageParams",
    "PerMinuteLimitError",
    "PermissionDeniedError",
    "PodscanAPIError",
    "PodcastEpisodesParams",
    "PodcastSearchParams",
    "PodscanClient",
    "PodscanConfig",
    "PodscanConfigError",
    "PodscanError",
    "PodscanTransportError",
    "RateLimitError",
    "RankingsParams",
    "RateLimitInfo",
    "RecentEpisodesParams",
    "RequestSpec",
    "SearchParams",
    "ServerError",
    "ServiceUnavailableError",
    "SponsorPodcastsParams",
    "TranscriptOptions",
]
