"""Discovery drill-downs (publisher/sponsor podcasts, trends, timeseries, related), HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx

from podscan_api import PageParams, SponsorPodcastsParams
from podscan_api.models import Pagination

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def test_publisher_podcasts(make_client) -> None:
    client, handler = make_client([ok(fixture("publisher_podcasts"))])
    page = client.publishers.podcasts("pb_d7xne6g38d5zjybp", PageParams(per_page=2))
    assert handler.requests[0].url.path.endswith("/publishers/pb_d7xne6g38d5zjybp/podcasts")
    podcast = page.items[0]
    assert podcast.podcast_id == "pd_3ymxjxnnlqw9b8v6"
    assert podcast.episode_count == 601
    # audience_size sits at the top level here, not under reach.
    assert podcast.reach.audience_size == 100
    assert page.pagination.total == 152
    assert page.pagination.has_more


def test_sponsor_podcasts_use_pd_ids(make_client) -> None:
    client, handler = make_client([ok(fixture("sponsor_podcasts"))])
    page = client.sponsors.podcasts("en_mjr6x5geeagly29w", SponsorPodcastsParams(per_page=2))
    assert handler.requests[0].url.params["per_page"] == "2"
    sponsored = page.items[0]
    assert sponsored.podcast_id == "pd_ka86x53k3vjwgdvq"
    assert sponsored.name == "The Charlie Kirk Show"
    assert sponsored.prs_score == 100
    assert sponsored.episode_count == 12
    assert sponsored.first_sponsored == 1747083570  # 2025-05-12 20:59:30 UTC
    assert sponsored.is_active is False
    # This endpoint pages with total_pages / has_more instead of last_page.
    assert page.pagination.last_page == 2477
    assert page.pagination.has_more


def test_pagination_accepts_total_pages() -> None:
    pagination = Pagination.from_dict({"current_page": 3, "total_pages": 3})
    assert pagination.last_page == 3
    assert not pagination.has_more


def test_sponsor_trend(make_client) -> None:
    client, handler = make_client([ok(fixture("sponsor_trend"))])
    trend = client.sponsors.trend("en_mjr6x5geeagly29w")
    assert "period" not in handler.requests[0].url.params
    assert trend.sponsor_id == "en_mjr6x5geeagly29w"
    assert trend.period == "30d"
    assert trend.points[0].label == "Nov 10"
    assert trend.points[0].episode_count == 85
    assert trend.points[0].podcast_count == 54


def test_company_mentions_timeseries(make_client) -> None:
    client, _ = make_client([ok(fixture("company_timeseries"))])
    series = client.companies.mentions_timeseries("co_nb6vkr7xo7w285gx")
    assert series.start == 1789084800  # 2026-09-11
    assert series.end == 1796860800  # 2026-12-10
    point = series.points[0]
    assert point.date == 1789084800
    assert point.mention_count == 37
    assert point.episode_count == 15


def test_similar_entities_can_be_empty(make_client) -> None:
    client, handler = make_client([ok(fixture("similar_entities_empty"))])
    assert client.entities.similar("en_yep6jgjwnmxdr498", limit=5) == []
    assert handler.requests[0].url.params["limit"] == "5"


def test_related_topics_keyed_object(make_client) -> None:
    client, _ = make_client([ok(fixture("related_topics"))])
    related = client.topics.related("tp_78kw3n4k5o4epgrm", limit=3)
    assert [topic.topic_id for topic in related] == [
        "tp_p96mn69v496gn3ad",
        "tp_rg34bx5y66roeo8k",
        "tp_vj58n7dpj7j4nxay",
    ]
    assert related[0].name == "nvidia congressional testimony"
