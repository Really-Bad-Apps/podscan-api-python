"""Episode lookups by enclosure URL, feed + GUID and feed + date, HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

FIXTURES = Path(__file__).parent / "fixtures"
FEED = "https://feeds.hubhopper.com/8f8a4d8d2b6db48f3876a303447d3786.rss"
GUID = "https://hubhopper.com/episode/artificial-intelligence-1571131286"
AUDIO = "https://play.hubhopper.com/d462bd961d2718594e5db68e2d0fc063.mp3?s=rss-feed"
POSTED_AT = 1571131286  # 2019-10-15 09:21:26 UTC


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def test_find_by_single_enclosure_url(make_client) -> None:
    client, handler = make_client([ok(fixture("lookup_enclosure"))])
    result = client.episodes.find_by_enclosure_urls([AUDIO])
    query = handler.requests[0].url.params
    assert query["enclosure_url"] == AUDIO
    assert "fuzzy_match" not in query
    assert result.episodes[0].episode_id == "ep_naq7xlqewwvrm6eg"
    assert result.skipped_inputs == 0
    assert result.suggested_enclosures == 0


def test_find_by_several_enclosure_urls(make_client) -> None:
    client, handler = make_client([ok(fixture("lookup_enclosure"))])
    client.episodes.find_by_enclosure_urls(["https://a.example/1.mp3", AUDIO], fuzzy_match=False)
    query = handler.requests[0].url.params
    assert query["enclosure_urls"] == f"https://a.example/1.mp3,{AUDIO}"
    assert query["fuzzy_match"] == "false"


def test_enclosure_batch_limits(make_client) -> None:
    client, _ = make_client([])
    with pytest.raises(ValueError):
        client.episodes.find_by_enclosure_urls([])
    with pytest.raises(ValueError):
        client.episodes.find_by_enclosure_urls([f"https://a.example/{i}.mp3" for i in range(51)])


def test_find_by_feed_and_guid(make_client) -> None:
    client, handler = make_client([ok(fixture("lookup_feed_guid"))])
    result = client.episodes.find_by_feed_and_guid(FEED, GUID)
    query = handler.requests[0].url.params
    assert query["rss_feed"] == FEED
    assert query["guid"] == GUID
    assert result.podcast is not None
    assert result.podcast.podcast_id == "pd_pmk29na3pya5ev8n"
    assert result.podcast.reach.email == "contact@example.com"
    assert result.episodes[0].episode_id == "ep_naq7xlqewwvrm6eg"
    assert result.suggested_feed is False


def test_find_by_feed_and_date_returns_all_candidates(make_client) -> None:
    client, handler = make_client([ok(fixture("lookup_feed_date"))])
    result = client.episodes.find_by_feed_and_date(FEED, POSTED_AT, tolerance_hours=24)
    query = handler.requests[0].url.params
    assert query["posted_at"] == "2019-10-15 09:21:26"
    assert query["tolerance_hours"] == "24"
    # Two episodes released 24 seconds apart both match.
    assert [e.episode_id for e in result.episodes] == [
        "ep_naq7xlqewwvrm6eg",
        "ep_6anlxez32kdxbvwo",
    ]


def test_feed_and_date_rejects_bad_tolerance(make_client) -> None:
    client, _ = make_client([])
    with pytest.raises(ValueError):
        client.episodes.find_by_feed_and_date(FEED, POSTED_AT, tolerance_hours=169)


def test_lookup_404_is_empty(make_client) -> None:
    client, _ = make_client([httpx.Response(404, json={"message": "Not found"})])
    result = client.episodes.find_by_feed_and_guid(FEED, "missing")
    assert result.episodes == []
    assert result.podcast is None
