"""Podcast people endpoints (analysis, latest guest/sponsor, episode entities), HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def test_podcast_analysis(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast_analysis"))])
    analysis = client.podcasts.analysis("pd_ely658mwxqojq7ng")
    assert str(handler.requests[0].url).endswith("/podcasts/pd_ely658mwxqojq7ng/analysis")
    assert analysis.podcast_name == "AI Explained"
    assert analysis.episodes_analyzed == 100
    assert analysis.guests[0].name == "Sam Altman"
    assert analysis.guests[0].episode_count == 6
    assert analysis.hosts[0].episode_count == 35
    assert analysis.sponsors[0].name == "Weights and Biases"
    assert analysis.sponsors[0].product_mentioned == "Weave and AI Academy"
    summary = analysis.catchup_summary
    assert summary is not None
    assert summary.episode_id == "ep_eb98jy49pz2ljmga"
    assert summary.posted_at == 1795919400  # 2026-11-29 02:30:00 UTC
    assert len(summary.summary_keywords) == 3


def test_latest_guests(make_client) -> None:
    client, _ = make_client([ok(fixture("latest_guest"))])
    latest = client.podcasts.latest_guests("pd_ely658mwxqojq7ng")
    assert latest is not None
    assert latest.episode_id == "ep_6anlxevdzv5drbvw"
    assert latest.posted_at == 1795907640
    guest = latest.guests[0]
    assert guest.name == "François Chollet"
    assert guest.company is None
    assert guest.industry == "Artificial Intelligence"
    assert guest.speaker_label == "SPEAKER_03"


def test_latest_sponsors(make_client) -> None:
    client, _ = make_client([ok(fixture("latest_sponsor"))])
    latest = client.podcasts.latest_sponsors("pd_ely658mwxqojq7ng")
    assert latest is not None
    sponsor = latest.sponsors[0]
    assert sponsor.name == "Weights and Biases"
    assert sponsor.url == "https://wandb.me/ai_explained"
    assert sponsor.is_commercial is True
    assert sponsor.speaker_label is None


def test_latest_returns_none_when_missing(make_client) -> None:
    responses = [httpx.Response(404, json={"message": "Not found"}), ok({"guests": []})]
    client, _ = make_client(responses)
    assert client.podcasts.latest_sponsors("pd_1") is None
    assert client.podcasts.latest_guests("pd_1") is None


def test_episode_entities(make_client) -> None:
    client, handler = make_client([ok(fixture("episode_entities"))])
    entities = client.episodes.entities("ep_dmnpjzw4yp7vj8oe")
    assert "role" not in handler.requests[0].url.params
    assert entities.episode_id == "ep_dmnpjzw4yp7vj8oe"
    host = entities.hosts[0]
    assert host.entity_id == "en_o7bez6b2325d4v5l"
    assert host.speaker_label == "SPEAKER_00"
    guest = entities.guests[0]
    assert guest.entity_id == "en_yep6jgjwnmxdr498"
    assert guest.occupation == "CEO"
    assert guest.entity_type == "person"
    assert [g.name for g in entities.guests] == ["Sam Altman", "Greg Brockman"]
    sponsor = entities.sponsors[0]
    assert sponsor.entity_type == "organization"
    assert sponsor.url == "https://80000hours.org/aiexplained"
    assert entities.producers == []


def test_episode_entities_role_filter(make_client) -> None:
    body = fixture("episode_entities")
    body["entities"]["hosts"] = []
    body["entities"]["sponsors"] = []
    client, handler = make_client([ok(body)])
    entities = client.episodes.entities("ep_1", role="guest")
    assert handler.requests[0].url.params["role"] == "guest"
    assert entities.hosts == []
    assert len(entities.guests) == 2
