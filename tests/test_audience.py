"""Demographics and brand safety for podcasts and episodes, HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx

from podscan_api.models import AgeGenderShare, RiskCount, Share

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def not_found(message: str) -> httpx.Response:
    return httpx.Response(404, json={"error": message})


def test_podcast_demographics(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast_demographics"))])
    demographics = client.podcasts.demographics("pd_ymlwx562bdyj8aop")
    assert handler.requests[0].url.path.endswith("/podcasts/pd_ymlwx562bdyj8aop/demographics")
    assert demographics is not None
    assert demographics.age == "35-44"
    assert demographics.gender_skew == "mostly_male"
    assert demographics.episodes_analyzed == 12
    assert demographics.total_episodes == 12
    assert demographics.age_distribution[3] == Share(label="35-44", percentage=43.2)
    assert demographics.age_gender_distribution[0] == AgeGenderShare(
        age="0-18", gender="male", percentage=0.7
    )
    assert demographics.geographic_distribution[0] == Share(label="North America", percentage=70.6)
    assert demographics.professional_industry[0].label == "Skateboarding and Action Sports"
    assert len(demographics.family_status_distribution) == 5
    assert demographics.technology_adoption.profile == "early_majority"
    assert demographics.living_environment.suburban == 47
    assert demographics.brand_relationship.loyalty_level == "high"
    assert "Spotify" in demographics.content_habits.primary_platforms
    # Podcast-level demographics carry no per-field reasons.
    assert demographics.reasons.age is None


def test_episode_demographics_unwraps_and_keeps_reasons(make_client) -> None:
    client, handler = make_client([ok(fixture("episode_demographics"))])
    demographics = client.episodes.demographics("ep_dm5bxopg3ygljg2k")
    assert handler.requests[0].url.path.endswith("/episodes/ep_dm5bxopg3ygljg2k/demographics")
    assert demographics is not None
    assert demographics.age == "35-44"
    assert demographics.reasons.age is not None
    assert demographics.reasons.age.startswith("The career, entrepreneurship")
    assert demographics.living_environment.suburban == 49
    assert demographics.family_status_distribution[0] == Share(
        label="single_no_children", percentage=16
    )
    assert demographics.episodes_analyzed is None


def test_podcast_brand_safety(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast_brand_safety"))])
    safety = client.podcasts.brand_safety("pd_ymlwx562bdyj8aop")
    assert handler.requests[0].url.path.endswith("/podcasts/pd_ymlwx562bdyj8aop/brand-safety")
    assert safety is not None
    assert safety.podcast_name == "Jocko Podcast"
    assert safety.framework == "GARM"
    assert safety.aggregation.episode_count == 10
    assert safety.aggregation.most_common_recommendation == "safe_with_caution"
    assert RiskCount(risk_level="low", episode_count=4) in safety.aggregation.risk_distribution
    assert safety.note is not None
    # evidence arrives as [] when empty and as an object when present.
    assert safety.categories[0].excerpts == []
    crime = safety.categories[2]
    assert crime.risk_level == "medium"
    assert crime.excerpts == ["Excerpt 1", "Excerpt 2"]
    assert crime.timestamps == ["01:16:11", "04:14:41"]


def test_episode_brand_safety(make_client) -> None:
    client, _ = make_client([ok(fixture("episode_brand_safety"))])
    safety = client.episodes.brand_safety("ep_dm5bxopg3ygljg2k")
    assert safety is not None
    assert safety.episode_id == "ep_dm5bxopg3ygljg2k"
    assert safety.podcast_id == "pd_ymlwx562bdyj8aop"
    assert safety.overall.risk_level == "medium"
    assert safety.overall.advertiser_recommendation == "safe_with_caution"
    assert safety.assessed_at == 1796199341  # 2026-12-02T08:15:41Z
    assert safety.categories[3].timestamps == ["00:49:05", "00:50:30", "00:56:11"]


def test_missing_data_returns_none(make_client) -> None:
    client, _ = make_client(
        [
            not_found("No demographics data available for this podcast"),
            not_found("No brand safety data available for this podcast"),
            not_found("No extraction data available for this episode"),
            not_found("No brand safety data available for this episode"),
        ]
    )
    assert client.podcasts.demographics("pd_x") is None
    assert client.podcasts.brand_safety("pd_x") is None
    assert client.episodes.demographics("ep_x") is None
    assert client.episodes.brand_safety("ep_x") is None
