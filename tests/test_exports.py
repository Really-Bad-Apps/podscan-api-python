"""Export listings and deliveries, HTTP mocked."""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from podscan_api import PermissionDeniedError
from podscan_api.models import ExportFormat

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def ok(body: Any) -> httpx.Response:
    return httpx.Response(200, json=body)


def test_episode_exports(make_client) -> None:
    client, handler = make_client([ok(fixture("episode_exports"))])
    listing = client.exports.episodes()
    assert handler.requests[0].url.path.endswith("/exports/episodes")
    assert listing.lookback_days == 30
    export = listing.exports[0]
    assert export.export_date == 1796774400  # 2026-12-09
    assert export.created_at == 1796868625  # 2026-12-10T02:10:25Z
    assert export.export_id == "export_2026-12-09_6b19f4317a67f"
    assert export.episode_count == 159062
    assert export.skipped_episode_count == 1
    assert export.file_size == 7294968367
    assert export.download_url is not None
    assert export.download_url.startswith("https://")
    assert len(export.formats) == 8


def test_export_formats(make_client) -> None:
    client, _ = make_client([ok(fixture("episode_exports"))])
    export = client.exports.episodes().exports[0]
    ready = export.ready_formats()
    assert [item.name for item in ready] == ["jsonl", "jsonl.gz"]
    assert ready[1].size_bytes == 2185025382
    parquet_topics = next(item for item in export.formats if item.name == "parquet:topics")
    assert parquet_topics == ExportFormat(
        name="parquet:topics", status="none", variant="topics", requestable=True
    )


def test_download_url_hidden_from_repr(make_client) -> None:
    client, _ = make_client([ok(fixture("episode_exports"))])
    export = client.exports.episodes().exports[0]
    assert "signature" not in repr(export)


def test_deliveries_empty(make_client) -> None:
    client, handler = make_client([ok(fixture("deliveries_empty"))])
    page = client.exports.deliveries(limit=3)
    assert handler.requests[0].url.params["limit"] == "3"
    assert page.items == []
    assert page.next_cursor is None
    assert not page.has_more


def test_deliveries_cursor_and_items(make_client) -> None:
    body = {
        "data": [{"id": "dl_1", "status": "delivered", "created_at": "2026-12-09T00:00:00Z"}],
        "meta": {"next_cursor": "dl_1", "has_more": True, "limit": 1},
    }
    client, handler = make_client([ok(body)])
    page = client.exports.deliveries(cursor="dl_0")
    assert handler.requests[0].url.params["cursor"] == "dl_0"
    assert page.items[0].delivery_id == "dl_1"
    assert page.items[0].created_at == 1796774400
    assert page.has_more
    assert page.next_cursor == "dl_1"


def test_podcast_catalog_export_needs_add_on(make_client) -> None:
    forbidden = httpx.Response(
        403, json={"error": "Podcast catalog exports require the Full Data Export add-on."}
    )
    client, _ = make_client([forbidden])
    with pytest.raises(PermissionDeniedError):
        client.get("/exports/podcasts")
