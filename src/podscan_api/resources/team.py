"""Team-scoped read endpoints (/teams/{team}/...). Uses the configured team ID.

Only reads for now. Creating, changing and deleting alerts, lists and reports
is left to client.request() until typed, clearly named methods are added.
"""

from typing import Any

from podscan_api.models.common import Page, parse_items
from podscan_api.models.team import Alert, AlertMention, PodcastList, Report, ReportStatus
from podscan_api.params import PageParams
from podscan_api.resources._base import Resource, path_segment, unwrap, unwrap_object
from podscan_api.responses import ApiResponse


class TeamResource(Resource):
    def _team_get(self, path: str, params: dict[str, Any] | None = None) -> ApiResponse:
        return self._get(f"/teams/{path_segment(self._client.team_id())}{path}", params)

    def alerts(self, paging: PageParams | None = None) -> Page[Alert]:
        """GET /teams/{team}/alerts: keyword alerts."""
        response = self._team_get("/alerts", (paging or PageParams()).to_params())
        return self._page(response, "alerts", Alert.from_dict)

    def alert(self, alert_id: str) -> Alert:
        """GET /teams/{team}/alerts/{alert}."""
        response = self._team_get(f"/alerts/{path_segment(alert_id)}")
        return Alert.from_dict(unwrap_object(response.data, "alert") or {})

    def alert_mentions(self, alert_id: str, paging: PageParams | None = None) -> Page[AlertMention]:
        """GET /teams/{team}/alerts/{alert}/mentions: episodes that matched the alert."""
        query = (paging or PageParams()).to_params()
        response = self._team_get(f"/alerts/{path_segment(alert_id)}/mentions", query)
        return self._page(response, "mentions", AlertMention.from_dict)

    def lists(self) -> list[PodcastList]:
        """GET /teams/{team}/lists."""
        response = self._team_get("/lists")
        return parse_items(unwrap(response.data, "lists"), PodcastList.from_dict)

    def reports(self, paging: PageParams | None = None) -> Page[Report]:
        """GET /teams/{team}/reports."""
        response = self._team_get("/reports", (paging or PageParams()).to_params())
        return self._page(response, "reports", Report.from_dict)

    def report(self, report_id: str) -> Report:
        """GET /teams/{team}/reports/{report}."""
        response = self._team_get(f"/reports/{path_segment(report_id)}")
        return Report.from_dict(unwrap_object(response.data, "report") or {})

    def report_status(self, report_id: str) -> ReportStatus:
        """GET /teams/{team}/reports/{report}/status: poll until is_ready."""
        response = self._team_get(f"/reports/{path_segment(report_id)}/status")
        data = unwrap_object(response.data, "status") or unwrap_object(response.data, "report")
        return ReportStatus.from_dict(data or {})
