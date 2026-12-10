"""Discovery, chart and team endpoint groups against sanitized responses, HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from podscan_api import EntitySearchParams, PageParams, PodscanConfigError, SearchParams

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def test_trending_topics(make_client) -> None:
    client, handler = make_client([ok(fixture("topics_trending"))])
    topics = client.topics.trending("daily", limit=1)
    assert handler.requests[0].url.params["timeframe"] == "daily"
    topic = topics[0]
    assert topic.topic_id == "tp_78kw3n4k5o4epgrm"
    assert topic.occurrences == 9456
    assert topic.momentum is not None and topic.momentum.is_trending is False
    assert len(topic.related_topics) == 5


def test_topic_search_and_details(make_client) -> None:
    client, handler = make_client([ok(fixture("topics_search")), ok(fixture("topic"))])
    page = client.topics.search(SearchParams(query="artificial intelligence", per_page=1))
    assert handler.requests[0].url.params["query"] == "artificial intelligence"
    assert page.items[0].occurrences == 1
    assert page.items[0].latest_occurrence == 1796925792  # 2026-12-10T18:03:12.000000Z
    topic = client.topics.get("tp_g6p3njrzy2lpbaz9")
    assert topic.recent_occurrences[0].episode_id == "ep_9lmar2op27zbx2nw"
    assert topic.recent_occurrences[0].sentiment_label == "Neutral"
    assert topic.momentum is not None and topic.momentum.occurrences_last_day == 1


def test_topic_episodes_include_company_mentions(make_client) -> None:
    client, handler = make_client([ok(fixture("topic_episodes"))])
    page = client.topics.episodes("tp_1", PageParams(per_page=1))
    assert handler.requests[0].url.params["per_page"] == "1"
    episode = page.items[0]
    assert episode.episode_id == "ep_9lmar2op27zbx2nw"
    assert episode.companies[0].company_id == "co_nb6vkr7xo7w285gx"
    assert episode.iab_category is not None
    assert episode.iab_category.confidence == pytest.approx(0.91)


def test_entity_search(make_client) -> None:
    client, handler = make_client([ok(fixture("entities_search"))])
    params = EntitySearchParams(query="Sam Altman", entity_type="person", role="guest")
    page = client.entities.search(params)
    query = handler.requests[0].url.params
    assert query["type"] == "person"
    assert query["role"] == "guest"
    entity = page.items[0]
    assert entity.entity_id == "en_yep6jgjwnmxdr498"
    assert entity.name == "Sam Altman"
    assert entity.company == "OpenAI"
    assert entity.appearance_counts is not None
    assert entity.appearance_counts.guests == 141
    assert entity.social_links[0].url == "https://x.com/sama"
    assert page.pagination.total == 31


def test_entity_appearances(make_client) -> None:
    client, _ = make_client([ok(fixture("entity_appearances"))])
    page = client.entities.appearances("en_yep6jgjwnmxdr498")
    appearance = page.items[0]
    assert appearance.appearance_id == "ap_zkvogjjw55x7g82e"
    assert appearance.role == "guest"
    assert appearance.speaker_label == "SPEAKER_02"
    assert appearance.industry == "Artificial Intelligence"
    assert appearance.episode is not None
    assert appearance.episode.episode_id == "ep_dmnpjzw4yp7vj8oe"
    assert appearance.episode.sponsor_segments


def test_top_sponsors_use_encoded_id(make_client) -> None:
    client, handler = make_client([ok(fixture("sponsors"))])
    sponsors = client.sponsors.top(limit=1)
    assert handler.requests[0].url.params["sort"] == "reach"
    sponsor = sponsors[0]
    # The list sends a numeric entity_id and the en_ id as api_id; the en_ id is the one to use.
    assert sponsor.sponsor_id == "en_mjr6x5geeagly29w"
    assert sponsor.name == "Shopify"
    assert sponsor.reach_score == 11279536
    assert sponsor.last_seen is not None


def test_trending_companies(make_client) -> None:
    client, _ = make_client([ok(fixture("companies_trending"))])
    company = client.companies.trending(limit=1)[0]
    assert company.company_id == "co_a2ejr7w9mawq35pn"
    assert company.ticker == "BN"
    assert company.mentions == 424
    assert company.editorial_mentions == 424
    assert company.ad_mentions == 0
    assert company.momentum is None


def test_company_episodes(make_client) -> None:
    client, _ = make_client([ok(fixture("company_episodes"))])
    page = client.companies.episodes("co_nb6vkr7xo7w285gx", PageParams(per_page=2))
    row = page.items[0]
    assert row.mention.mention_id == "cm_5rq8wm58m8zban2l"
    assert row.mention.mention_count == 13
    assert row.mention.sentiment == "negative"
    assert row.mention.editorial_mention_count == 13
    assert row.mention.ad_mention_count == 0
    assert row.mention.is_within_ad_read is False
    assert row.mention.mentioned_as == "NVIDIA"
    assert row.episode_id == "ep_ob23xbqygezkxn6l"
    assert row.episode is not None
    assert row.episode.podcast is not None
    assert row.episode.podcast.podcast_id == "pd_z3od9wwr6le9vxa8"


def test_publisher_search(make_client) -> None:
    client, _ = make_client([ok(fixture("publishers_search"))])
    publisher = client.publishers.search(SearchParams(query="NPR")).items[0]
    assert publisher.publisher_id == "pb_d7xne6g38d5zjybp"
    assert publisher.name == "NPR"
    assert publisher.audience == 13035500
    assert publisher.verified is False


def test_charts(make_client) -> None:
    responses = [
        ok(fixture("charts_available")),
        ok(fixture("charts_categories")),
        ok(fixture("charts_trending")),
    ]
    client, handler = make_client(responses)
    countries = client.charts.available_countries()
    assert [country.code for country in countries] == ["us", "gb", "de"]
    categories = client.charts.categories("apple", "us")
    assert str(handler.requests[1].url).endswith("/charts/apple/us/categories")
    assert categories[0].slug == "all"
    assert categories[1].subcategories[0].slug == "books"
    shows = client.charts.trending("us")
    assert shows[0].rank == 1
    assert shows[0].movement == "UP"
    assert shows[0].podcast_id == "pd_ymlwx562bdyj8aop"
    assert shows[0].best_category == "management"


def test_chart_rejects_unknown_platform(make_client) -> None:
    client, _ = make_client([])
    with pytest.raises(ValueError):
        client.charts.chart("youtube", "us")


def test_team_alerts_use_configured_team(make_client) -> None:
    client, handler = make_client([ok(fixture("alerts_empty"))])
    page = client.team.alerts(PageParams(per_page=2))
    assert str(handler.requests[0].url.copy_with(query=None)).endswith("/teams/te_test/alerts")
    assert page.items == []
    assert not page.pagination.has_more


def test_team_endpoints_need_team_id(make_client) -> None:
    client, _ = make_client([], team_id=None)
    with pytest.raises(PodscanConfigError):
        client.team.lists()


def test_team_models_parse_documented_fields(make_client) -> None:
    alerts = {
        "alerts": [
            {
                "alert_id": "al_1",
                "alert_name": "Brand watch",
                "alert_enabled": True,
                "prompt_filters": ["acme", '"acme corp"'],
                "created_at": "2026-12-01T00:00:00+00:00",
            }
        ],
        "pagination": {"total": 1, "per_page": 25, "current_page": 1, "last_page": 1},
    }
    mentions = {
        "mentions": [{"mention_id": "mn_1", "episode": {"episode_id": "ep_1"}}],
        "pagination": {"total": 1, "per_page": 25, "current_page": 1, "last_page": 1},
    }
    status = {"report_id": "rp_1", "status": "completed", "is_ready": True, "positive_matches": 4}
    client, _ = make_client([ok(alerts), ok(mentions), ok(status)])
    alert = client.team.alerts().items[0]
    assert alert.name == "Brand watch"
    assert alert.enabled is True
    assert alert.prompt_filters == ["acme", '"acme corp"']
    assert alert.created_at == 1796083200
    mention = client.team.alert_mentions("al_1").items[0]
    assert mention.episode_id == "ep_1"
    report_status = client.team.report_status("rp_1")
    assert report_status.is_ready is True
    assert report_status.positive_matches == 4
