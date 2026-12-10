"""IDs are percent-encoded into URL paths so they cannot reach another endpoint."""

import httpx
import pytest

from podscan_api.resources._base import path_segment


def ok(body: object) -> httpx.Response:
    return httpx.Response(200, json=body)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("pd_abc123", "pd_abc123"),
        ("a/b", "a%2Fb"),
        ("x?y=1#z", "x%3Fy%3D1%23z"),
        ("../teams", "..%2Fteams"),
        ("all", "all"),
    ],
)
def test_path_segment_encoding(value: str, expected: str) -> None:
    assert path_segment(value) == expected


@pytest.mark.parametrize("value", ["", ".", ".."])
def test_path_segment_rejects_dot_segments(value: str) -> None:
    with pytest.raises(ValueError):
        path_segment(value)


def test_encoded_id_stays_one_segment_on_the_wire(make_client) -> None:
    client, handler = make_client([ok({"podcast": {"podcast_id": "pd_1"}})])
    client.podcasts.get("../teams/te_x/alerts?x=1")
    request = handler.requests[0]
    assert request.url.raw_path.decode() == "/api/v1/podcasts/..%2Fteams%2Fte_x%2Falerts%3Fx%3D1"
    assert "x" not in request.url.params


def test_dot_segment_id_is_refused_before_sending(make_client) -> None:
    client, handler = make_client([])
    with pytest.raises(ValueError):
        client.episodes.get("..")
    assert handler.requests == []


def test_team_id_is_encoded(make_client) -> None:
    client, handler = make_client([ok({"lists": []})], team_id="te_a/b")
    client.team.lists()
    assert handler.requests[0].url.raw_path.decode() == "/api/v1/teams/te_a%2Fb/lists"
