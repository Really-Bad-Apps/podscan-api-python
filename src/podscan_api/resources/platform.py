"""Podscan-wide endpoints: catalogue statistics and the identity-change log."""

from collections.abc import Iterator

from podscan_api.models._parse import as_dict, get_bool, get_str
from podscan_api.models.common import parse_items
from podscan_api.models.platform import CursorPage, IdentityChange, PlatformStats
from podscan_api.resources._base import Resource, path_segment, unwrap, unwrap_object


class StatsResource(Resource):
    def get(self) -> PlatformStats:
        """GET /stats: totals and top-20 breakdowns for Podscan's whole catalogue.
        May answer 503 + Retry-After while being prepared; the client retries."""
        response = self._get("/stats")
        return PlatformStats.from_dict(unwrap_object(response.data, "stats") or {})


class IdentityChangesResource(Resource):
    def list(
        self, cursor: str | None = None, per_page: int | None = None
    ) -> CursorPage[IdentityChange]:
        """GET /identity-changes: one page of the change log, oldest first.
        per_page defaults to 100 on Podscan's side; Podscan ignores limit and
        unknown filters, so none are offered here."""
        response = self._get("/identity-changes", {"cursor": cursor, "per_page": per_page})
        data = as_dict(response.data)
        return CursorPage(
            items=parse_items(unwrap(response.data, "changes"), IdentityChange.from_dict),
            next_cursor=get_str(data, "next_cursor"),
            has_more=bool(get_bool(data, "has_more")),
        )

    def iterate(
        self, cursor: str | None = None, per_page: int | None = None
    ) -> Iterator[IdentityChange]:
        """Every change from cursor onwards, fetching pages lazily. Each page is one
        API request, so stop iterating when you have what you need."""
        while True:
            page = self.list(cursor, per_page)
            yield from page.items
            if not page.has_more or not page.next_cursor:
                return
            cursor = page.next_cursor

    def get(self, change_id: str) -> IdentityChange:
        """GET /identity-changes/{change}: one change by its ix_ ID."""
        response = self._get(f"/identity-changes/{path_segment(change_id)}")
        return IdentityChange.from_dict(unwrap_object(response.data, "change") or {})
