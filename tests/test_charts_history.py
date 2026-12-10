"""Podcast chart history and vector discovery, HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx

from podscan_api import DiscoverParams
from podscan_api.models import ChartPosition, IndexWeight

FIXTURES = Path(__file__).parent / "fixtures"

DEC_03 = 1796256000  # 2026-12-03 00:00 UTC
DEC_04 = 1796342400
DEC_10 = 1796860800


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def test_chart_history(make_client) -> None:
    client, handler = make_client([ok(fixture("chart_history"))])
    history = client.podcasts.chart_history("pd_ymlwx562bdyj8aop", days=7)
    request = handler.requests[0]
    assert request.url.path.endswith("/podcasts/pd_ymlwx562bdyj8aop/chart-history")
    assert request.url.params["days"] == "7"
    assert history.podcast_name == "Jocko Podcast"
    assert history.days == 7
    assert history.positions[1] == ChartPosition(
        date=DEC_10,
        rank=17,
        platform="spotify",
        country="us",
        category="business",
        movement="UP",
    )
    assert history.overall == "strongly_up"
    assert history.highest_rank == 1


def test_chart_history_trends_and_platforms(make_client) -> None:
    client, _ = make_client([ok(fixture("chart_history"))])
    history = client.podcasts.chart_history("pd_ymlwx562bdyj8aop")
    spotify = history.trends[1]
    assert spotify.platform == "spotify"
    assert (spotify.first_rank, spotify.last_rank, spotify.change) == (19, 17, 2)
    assert spotify.direction == "up"
    assert spotify.first_date == DEC_03
    assert spotify.highest_date == DEC_04
    platforms = {trend.platform: trend for trend in history.platforms}
    assert platforms["spotify"].up == 1
    assert platforms["apple"].categories == ["management"]


def test_chart_history_omits_days_by_default(make_client) -> None:
    client, handler = make_client([ok(fixture("chart_history"))])
    client.podcasts.chart_history("pd_ymlwx562bdyj8aop")
    assert "days" not in handler.requests[0].url.params


def test_discover(make_client) -> None:
    client, handler = make_client([ok(fixture("discover"))])
    result = client.podcasts.discover("pd_ymlwx562bdyj8aop", DiscoverParams(limit=2))
    assert handler.requests[0].url.path.endswith("/podcasts/pd_ymlwx562bdyj8aop/discover")
    assert result.podcast_id == "pd_ymlwx562bdyj8aop"
    assert result.indices == ["content"]
    assert result.weights == [IndexWeight(index="content", weight=1.0)]
    first = result.podcasts[0]
    assert first.similarity_score == 0.9059
    assert first.podcast.podcast_id == "pd_lz3od9wqeg29vxa8"
    assert first.podcast.podcast_name == "Business Wars"
    assert first.podcast.episode_count == 718


def test_discover_sends_repeated_index_params(make_client) -> None:
    client, handler = make_client([ok(fixture("discover"))])
    params = DiscoverParams(indices=["content", "audience"], weights=[0.7, 0.3], limit=5)
    client.podcasts.discover("pd_ymlwx562bdyj8aop", params)
    query = handler.requests[0].url.params
    assert query.get_list("indices[]") == ["content", "audience"]
    assert query.get_list("weights[]") == ["0.7", "0.3"]
    assert query["limit"] == "5"
