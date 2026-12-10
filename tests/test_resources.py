"""Endpoint groups against sanitized real responses (tests/fixtures), HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from podscan_api.models import Episode, Podcast
from podscan_api.params import (
    EpisodeSearchParams,
    PodcastEpisodesParams,
    PodcastSearchParams,
    RecentEpisodesParams,
    TranscriptOptions,
)

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any, headers: dict[str, str] | None = None) -> httpx.Response:
    return httpx.Response(200, json=body, headers=headers)


def test_get_podcast(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast"))])
    podcast = client.podcasts.get("pd_pmk29na3pya5ev8n")
    assert str(handler.requests[0].url).endswith("/podcasts/pd_pmk29na3pya5ev8n")
    assert podcast.podcast_id == "pd_pmk29na3pya5ev8n"
    assert podcast.podcast_name == "artificial intelligence"
    assert podcast.language == "en"
    assert podcast.episode_count == 2
    assert podcast.avg_episode_duration == 189
    assert podcast.last_posted_at == 1571131286  # 2019-10-15T09:21:26+00:00
    assert podcast.categories[0].category_id == "ct_akrev35bm4w4ypql"
    assert podcast.reach.audience_size == 100
    assert podcast.reach.email == "contact@example.com"
    # Empty itunes/spotify blocks arrive as [] and become None.
    assert podcast.reach.itunes is None
    assert podcast.raw["podcast_id"] == podcast.podcast_id


def test_get_podcast_reports_followed_alias(make_client) -> None:
    headers = {"X-Podscan-Alias-Followed": "pd_old=pd_pmk29na3pya5ev8n"}
    client, _ = make_client([ok(fixture("podcast"), headers)])
    client.podcasts.get("pd_old")
    assert client.last_response is not None
    assert client.last_response.aliases_followed[0].merged_into == "pd_pmk29na3pya5ev8n"


def test_populated_reach_ratings_are_parsed() -> None:
    data = fixture("podcast")["podcast"]
    data["reach"]["itunes"] = {
        "itunes_rating_average": "4.7",
        "itunes_rating_count": 1234,
        "itunes_rating_count_bracket": "1K+",
    }
    data["reach"]["social_links"] = [{"platform": "x", "url": "https://x.com/example"}]
    reach = Podcast.from_dict(data).reach
    assert reach.itunes is not None
    assert reach.itunes.rating_average == 4.7
    assert reach.itunes.rating_count == 1234
    assert reach.social_links[0].platform == "x"


def test_search_podcasts(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast_search"))])
    params = PodcastSearchParams(
        query='"artificial intelligence"',
        per_page=1,
        has_guests=True,
        category_ids=["ct_1", "ct_2"],
    )
    page = client.podcasts.search(params)
    query = handler.requests[0].url.params
    assert query["query"] == '"artificial intelligence"'
    assert query["per_page"] == "1"
    assert query["has_guests"] == "true"
    assert query["category_ids"] == "ct_1,ct_2"
    assert "region" not in query
    assert len(page.items) == 1
    assert page.pagination.total == 10000
    assert page.pagination.has_more


def test_podcast_episodes(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast_episodes"))])
    params = PodcastEpisodesParams(
        per_page=10, since=1720021465, transcript=TranscriptOptions(exclude_transcript=True)
    )
    page = client.podcasts.episodes("pd_pmk29na3pya5ev8n", params)
    query = handler.requests[0].url.params
    assert query["since"] == "2024-07-03 15:44:25"
    assert query["exclude_transcript"] == "true"
    episode = page.items[0]
    assert episode.episode_id == "ep_naq7xlqewwvrm6eg"
    assert episode.podcast is not None
    assert episode.podcast.podcast_id == "pd_pmk29na3pya5ev8n"
    assert episode.podcast_full is None
    assert episode.metadata is None
    assert not page.pagination.has_more


def test_get_episode(make_client) -> None:
    client, _ = make_client([ok(fixture("episode"))])
    episode = client.episodes.get("ep_naq7xlqewwvrm6eg")
    assert episode.processing_status == "processed"
    assert episode.transcript_version == 1
    assert episode.duration_seconds == 324
    assert episode.word_count == 739
    assert episode.posted_at == 1571131286
    assert episode.transcript is None


def test_search_episodes_parses_analysis(make_client) -> None:
    client, handler = make_client([ok(fixture("episode_search"))])
    page = client.episodes.search(
        EpisodeSearchParams(query="ai", search_fields=["title", "transcription"])
    )
    assert handler.requests[0].url.params["search_fields"] == "title,transcription"
    episode = page.items[0]
    assert episode.analysis_status == "done"
    assert episode.iab_category is not None
    assert episode.iab_category.confidence == pytest.approx(0.82)
    assert episode.metadata is not None
    assert episode.metadata.summary_short
    assert episode.metadata.hosts[0].name == "Miguel"
    assert episode.metadata.hosts[0].speaker_label == "SPEAKER_01"
    assert episode.topics[0].topic_id.startswith("tp_")
    assert episode.topics[0].sentiment_label is not None
    assert episode.podcast is not None
    assert episode.podcast.podcast_reach_score == 33


def test_full_podcast_block_is_parsed() -> None:
    data = fixture("episode")["episode"]
    data["podcast"] = fixture("podcast")["podcast"]
    episode = Episode.from_dict(data)
    assert episode.podcast_full is not None
    assert episode.podcast_full.rss_url is not None


def test_recent_episodes(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast_episodes"))])
    episodes = client.episodes.recent(RecentEpisodesParams(limit=5, podcast_ids=["pd_1"]))
    assert handler.requests[0].url.params["podcast_ids"] == "pd_1"
    assert len(episodes) == 1


def test_bulk_episodes(make_client) -> None:
    body = fixture("podcast_episodes")
    body["invalid_ids"] = ["nope"]
    body["not_found_ids"] = ["ep_missing"]
    client, handler = make_client([ok(body)])
    result = client.episodes.bulk(
        ["ep_naq7xlqewwvrm6eg", "nope", "ep_missing"], TranscriptOptions(exclude_transcript=True)
    )
    sent = json.loads(handler.requests[0].content)
    assert handler.requests[0].method == "POST"
    assert sent == {
        "episode_ids": ["ep_naq7xlqewwvrm6eg", "nope", "ep_missing"],
        "exclude_transcript": True,
    }
    assert len(result.episodes) == 1
    assert result.invalid_ids == ["nope"]
    assert result.not_found_ids == ["ep_missing"]


def test_bulk_rejects_too_many_ids(make_client) -> None:
    client, _ = make_client([])
    with pytest.raises(ValueError):
        client.episodes.bulk([f"ep_{i}" for i in range(251)])
    with pytest.raises(ValueError):
        client.episodes.bulk(
            [f"ep_{i}" for i in range(26)], TranscriptOptions(word_level_timestamps=True)
        )


def test_bulk_sends_each_id_once(make_client) -> None:
    client, handler = make_client([ok({"episodes": []})])
    client.episodes.bulk(["ep_1", "ep_2", "ep_1", "ep_1"])
    sent = json.loads(handler.requests[0].content)
    assert sent["episode_ids"] == ["ep_1", "ep_2"]


def test_find_podcast_returns_none_on_404(make_client) -> None:
    client, _ = make_client([httpx.Response(404, json={"message": "Not found"})])
    assert client.podcasts.find_by_itunes_id("123") is None


def test_find_podcast_by_itunes_id(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast"))])
    podcast = client.podcasts.find_by_itunes_id("123")
    assert handler.requests[0].url.params["itunes_id"] == "123"
    assert podcast is not None and podcast.podcast_id == "pd_pmk29na3pya5ev8n"


def test_find_by_rss_batches(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast_search"))])
    podcasts = client.podcasts.find_by_rss(["https://a.example/feed", "https://b.example/feed"])
    assert handler.requests[0].url.params["rss_feeds"] == (
        "https://a.example/feed,https://b.example/feed"
    )
    assert len(podcasts) == 1


def test_download_transcript_returns_text(make_client) -> None:
    vtt = httpx.Response(200, text="WEBVTT\n\n00:00.000 --> 00:02.000\nHello\n")
    client, handler = make_client([vtt])
    assert client.episodes.download_transcript("ep_1", "vtt").startswith("WEBVTT")
    assert handler.requests[0].url.params["format"] == "vtt"
    with pytest.raises(ValueError):
        client.episodes.download_transcript("ep_1", "pdf")


def test_categories_and_teams(make_client) -> None:
    client, _ = make_client([ok(fixture("categories")), ok(fixture("teams"))])
    categories = client.categories.list()
    assert categories[0].display_name == "Arts"
    teams = client.teams.list()
    assert teams[0].team_id == "te_exampleteam0001"
    assert teams[0].created_at is not None
