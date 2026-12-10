"""Catalogue statistics and the identity-change log, HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx

from podscan_api.models import NamedCount

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def test_stats(make_client) -> None:
    client, handler = make_client([ok(fixture("stats"))])
    stats = client.stats.get()
    assert handler.requests[0].url.path.endswith("/stats")
    assert stats.total_podcasts == 5082523
    assert stats.active_podcasts == 609367
    assert stats.active_window_days == 90
    assert stats.generated_at == 1796868605  # 2026-12-10T02:10:05Z
    # Sorted largest first, not in the payload's key order.
    assert stats.top_categories[0] == NamedCount(name="Society & Culture", count=1097005)
    assert stats.top_hosting_companies[0] == NamedCount(name="Anchor.fm", count=1866929)
    assert len(stats.top_languages_active) == 20


def test_identity_changes_page(make_client) -> None:
    client, handler = make_client([ok(fixture("identity_changes"))])
    page = client.identity_changes.list(per_page=3)
    params = handler.requests[0].url.params
    assert params["per_page"] == "3"
    assert "cursor" not in params
    assert page.has_more
    assert page.next_cursor == "ix_b8ldezj956pvng9a"
    change = page.items[0]
    assert change.change_id == "ix_eo53pn7xwj4gmdav"
    assert change.change_type == "publisher_assigned"
    assert change.subject_id == "pd_42yajrev2bn9p8ow"
    assert change.field_name == "publisher"
    assert change.before is None
    assert change.after == "pb_jmpw9ln2exxga8qd"
    assert change.occurred_at == 1794233530  # 2026-11-09T14:12:10Z
    assert page.items[2].field_name == "spotify_id"


def test_identity_changes_iterate_follows_cursor(make_client) -> None:
    client, handler = make_client(
        [ok(fixture("identity_changes")), ok(fixture("identity_changes_last"))]
    )
    changes = list(client.identity_changes.iterate(per_page=3))
    assert len(changes) == 5
    assert len(handler.requests) == 2
    assert handler.requests[1].url.params["cursor"] == "ix_b8ldezj956pvng9a"
    assert changes[3].change_id == "ix_v9m3dojzwjpk4a8e"


def test_identity_changes_iterate_is_lazy(make_client) -> None:
    client, handler = make_client([ok(fixture("identity_changes"))])
    first = next(client.identity_changes.iterate())
    assert first.change_id == "ix_eo53pn7xwj4gmdav"
    assert len(handler.requests) == 1


def test_identity_change_detail(make_client) -> None:
    client, handler = make_client([ok(fixture("identity_change"))])
    change = client.identity_changes.get("ix_eo53pn7xwj4gmdav")
    assert handler.requests[0].url.path.endswith("/identity-changes/ix_eo53pn7xwj4gmdav")
    assert change.change_id == "ix_eo53pn7xwj4gmdav"
    assert change.actor == "automated_pipeline"
