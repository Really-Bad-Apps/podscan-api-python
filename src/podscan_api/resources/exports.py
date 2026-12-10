"""Bulk data exports: listings only. The files themselves are fetched from the
presigned download_url on each export, outside this client."""

from podscan_api.models._parse import as_dict, get_bool, get_str
from podscan_api.models.common import parse_items
from podscan_api.models.exports import EpisodeExports, ExportDelivery
from podscan_api.models.platform import CursorPage
from podscan_api.resources._base import Resource, path_segment, unwrap, unwrap_object


class ExportsResource(Resource):
    def episodes(self) -> EpisodeExports:
        """GET /exports/episodes: daily episode exports in the plan's lookback window
        (30 days on ours), newest first. Each file is several GB."""
        response = self._get("/exports/episodes")
        return EpisodeExports.from_dict(as_dict(response.data))

    def deliveries(
        self, cursor: str | None = None, limit: int | None = None
    ) -> CursorPage[ExportDelivery]:
        """GET /exports/deliveries: exports delivered to the team, paged by cursor
        (Podscan's default page size is 25)."""
        response = self._get("/exports/deliveries", {"cursor": cursor, "limit": limit})
        meta = as_dict(as_dict(response.data).get("meta"))
        return CursorPage(
            items=parse_items(unwrap(response.data, "data"), ExportDelivery.from_dict),
            next_cursor=get_str(meta, "next_cursor"),
            has_more=bool(get_bool(meta, "has_more")),
        )

    def delivery(self, delivery_id: str) -> ExportDelivery:
        """GET /exports/deliveries/{id}: one delivery."""
        response = self._get(f"/exports/deliveries/{path_segment(delivery_id)}")
        data = unwrap_object(response.data, "data") or as_dict(response.data)
        return ExportDelivery.from_dict(data)
