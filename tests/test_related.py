"""Related podcasts and audience overlap, HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from podscan_api import AudienceOverlapParams, RankingsParams
from podscan_api.models import AudienceOverlap

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def test_related_podcasts_are_full_records(make_client) -> None:
    client, handler = make_client([ok(fixture("related_podcasts"))])
    related = client.podcasts.related("pd_ely658mwxqojq7ng", similarity_source="content")
    url = handler.requests[0].url
    assert url.path.endswith("/podcasts/pd_ely658mwxqojq7ng/related_podcasts")
    assert url.params["similarity_source"] == "content"
    assert [p.podcast_id for p in related] == ["pd_ym7vj48gelm543wp", "pd_a3do5baq8dejkxyr"]
    assert related[0].episode_count == 113
    assert related[0].language == "en"
    assert related[0].reach.email == "contact@example.com, contact@example.com"


def test_related_omits_unset_similarity_source(make_client) -> None:
    client, handler = make_client([ok({"related_podcasts": []})])
    assert client.podcasts.related("pd_1") == []
    assert "similarity_source" not in handler.requests[0].url.params


def test_audience_overlap_without_enough_data(make_client) -> None:
    client, handler = make_client([ok(fixture("audience_overlap_empty"))])
    overlap = client.podcasts.audience_overlap(
        "pd_ely658mwxqojq7ng", AudienceOverlapParams(limit=5)
    )
    assert handler.requests[0].url.params["limit"] == "5"
    assert overlap.results == []
    assert overlap.source.reason == "insufficient_listener_data"
    assert overlap.source.window == "90d"
    assert overlap.source.distinct_listeners == 0
    assert overlap.data_basis is not None


def test_audience_overlap_results() -> None:
    body = fixture("audience_overlap_empty")
    body["source"]["reason"] = None
    body["results"] = [
        {
            "podcast_id": "pd_other",
            "title": "Other Show",
            "shared_listeners": 40,
            "source_overlap_pct": "12.5",
            "target_overlap_pct": 3.2,
            "jaccard": 0.021,
            "lift": 4.7,
        }
    ]
    result = AudienceOverlap.from_dict(body).results[0]
    assert result.podcast_id == "pd_other"
    assert result.shared_listeners == 40
    assert result.source_overlap_pct == pytest.approx(12.5)
    assert result.lift == pytest.approx(4.7)


def test_rankings_use_long_timeout(make_client) -> None:
    client, handler = make_client([ok(fixture("podcast_rankings"))])
    rankings = client.podcasts.rankings(RankingsParams(min_score=90, limit=2))
    request = handler.requests[0]
    assert request.url.params["min_score"] == "90"
    assert request.url.params["format"] == "json"
    assert request.extensions["timeout"]["read"] == 120.0
    assert rankings.total_count == 1365644
    assert rankings.average_score == pytest.approx(21.15)
    top = rankings.podcasts[0]
    assert top.podcast_id == "pd_ndbka5244gxj2gez"
    assert top.podcast_name == "Club Shay Shay"
    assert top.reach_score == 100
    assert top.last_posted_at == 1796882673


def test_other_calls_keep_default_timeout(make_client) -> None:
    client, handler = make_client([ok({"related_podcasts": []})])
    client.podcasts.related("pd_1")
    # Falls back to the HTTP client's own timeout (PodscanConfig.timeout_seconds in real use).
    expected = client._transport._http.timeout.read
    assert handler.requests[0].extensions["timeout"]["read"] == expected != 120.0
