"""Batch feed lookups (items[] form of feed-and-guid / feed-and-date), HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from podscan_api import FeedDateQuery, FeedGuidQuery

FIXTURES = Path(__file__).parent / "fixtures"
FEED = "https://feeds.hubhopper.com/8f8a4d8d2b6db48f3876a303447d3786.rss"
GUID = "https://hubhopper.com/episode/artificial-intelligence-1571131286"
POSTED = 1571131286  # 2019-10-15T09:21:26Z
YEAR_2001 = 978307200


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def test_batch_guid_sends_indexed_items(make_client) -> None:
    client, handler = make_client([ok(fixture("lookup_batch_guid"))])
    queries = [FeedGuidQuery(FEED, GUID), FeedGuidQuery(FEED, "no-such-guid-12345")]
    client.episodes.find_by_feed_and_guids(queries)
    params = handler.requests[0].url.params
    assert handler.requests[0].url.path.endswith("/episodes/search/by/feed-and-guid")
    assert params["items[0][rss_feed]"] == FEED
    assert params["items[0][guid]"] == GUID
    assert params["items[1][guid]"] == "no-such-guid-12345"


def test_batch_guid_results_in_order(make_client) -> None:
    client, _ = make_client([ok(fixture("lookup_batch_guid"))])
    queries = [FeedGuidQuery(FEED, GUID), FeedGuidQuery(FEED, "no-such-guid-12345")]
    results = client.episodes.find_by_feed_and_guids(queries)
    assert [result.guid for result in results] == [GUID, "no-such-guid-12345"]
    hit, miss = results
    assert hit.rss_feed == FEED
    assert hit.lookup.episodes[0].episode_id == "ep_naq7xlqewwvrm6eg"
    assert hit.lookup.podcast is not None
    assert hit.lookup.podcast.podcast_id == "pd_pmk29na3pya5ev8n"
    assert miss.lookup.episodes == []
    assert miss.lookup.suggested_feed is False


def test_batch_date_formats_dates_and_shared_tolerance(make_client) -> None:
    client, handler = make_client([ok(fixture("lookup_batch_date"))])
    queries = [FeedDateQuery(FEED, POSTED), FeedDateQuery(FEED, YEAR_2001)]
    results = client.episodes.find_by_feed_and_dates(queries, tolerance_hours=24)
    params = handler.requests[0].url.params
    assert params["tolerance_hours"] == "24"
    assert params["items[0][posted_at]"] == "2019-10-15 09:21:26"
    assert params["items[1][posted_at]"] == "2001-01-01 00:00:00"
    assert results[0].posted_at == POSTED
    # Two episodes released seconds apart both match the first row.
    assert len(results[0].lookup.episodes) == 2
    assert results[1].posted_at == YEAR_2001
    assert results[1].lookup.episodes == []


def test_batch_limits(make_client) -> None:
    client, handler = make_client([])
    with pytest.raises(ValueError):
        client.episodes.find_by_feed_and_guids([])
    with pytest.raises(ValueError):
        client.episodes.find_by_feed_and_guids([FeedGuidQuery(FEED, GUID)] * 51)
    with pytest.raises(ValueError):
        client.episodes.find_by_feed_and_dates([FeedDateQuery(FEED, POSTED)], tolerance_hours=169)
    assert handler.requests == []


def test_batch_not_found_is_empty(make_client) -> None:
    client, _ = make_client([httpx.Response(404, json={"error": "not found"})])
    assert client.episodes.find_by_feed_and_guids([FeedGuidQuery(FEED, GUID)]) == []
