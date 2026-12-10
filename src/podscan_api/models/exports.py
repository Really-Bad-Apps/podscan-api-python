"""Bulk data exports (plan-gated).

GET /exports/episodes: the daily episode exports in the plan's lookback window,
newest first. Each has a presigned download_url that expires (2 hours when
observed) and a set of alternative formats Podscan can build on request.
GET /exports/deliveries: exports pushed to the team, paged by cursor.
"""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import as_dict, as_list, get_bool, get_int, get_str, get_timestamp


@dataclass(frozen=True)
class ExportFormat:
    """One downloadable format of an export, keyed like "jsonl.gz" or
    "parquet:topics". status is "ready" when built, "none" when not; requestable
    says whether Podscan will build it on request."""

    name: str
    status: str | None = None
    variant: str | None = None
    artifact_id: str | None = None
    size_bytes: int | None = None
    requestable: bool | None = None


def parse_formats(value: Any) -> list[ExportFormat]:
    formats: list[ExportFormat] = []
    entries = as_dict(value)
    for name in entries:
        values = as_dict(entries[name])
        formats.append(
            ExportFormat(
                name=name,
                status=get_str(values, "status"),
                variant=get_str(values, "variant"),
                artifact_id=get_str(values, "artifact_id"),
                size_bytes=get_int(values, "size_bytes"),
                requestable=get_bool(values, "requestable"),
            )
        )
    return formats


@dataclass(frozen=True)
class EpisodeExport:
    """One day's export of newly published episodes. export_date is that day at
    00:00 UTC. download_url is presigned and short-lived: fetch the listing again
    rather than storing it."""

    export_date: int | None
    created_at: int | None = None
    export_id: str | None = None
    file_path: str | None = None
    metadata_file: str | None = None
    episode_count: int | None = None
    expected_episode_count: int | None = None
    skipped_episode_count: int | None = None
    file_size: int | None = None
    download_url: str | None = field(default=None, repr=False)
    formats: list[ExportFormat] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EpisodeExport":
        publication = as_dict(data.get("managed_publication"))
        return cls(
            export_date=get_timestamp(data, "export_date"),
            created_at=get_timestamp(data, "created_at"),
            export_id=get_str(publication, "export_id"),
            file_path=get_str(data, "export_file_path"),
            metadata_file=get_str(data, "metadata_file"),
            episode_count=get_int(data, "episode_count"),
            expected_episode_count=get_int(data, "expected_episode_count"),
            skipped_episode_count=get_int(data, "skipped_episode_count"),
            file_size=get_int(data, "file_size"),
            download_url=get_str(data, "download_url"),
            formats=parse_formats(data.get("formats")),
            raw=data,
        )

    def ready_formats(self) -> list[ExportFormat]:
        """The formats that can be downloaded now."""
        ready: list[ExportFormat] = []
        for export_format in self.formats:
            if export_format.status == "ready":
                ready.append(export_format)
        return ready


@dataclass(frozen=True)
class EpisodeExports:
    lookback_days: int | None = None
    exports: list[EpisodeExport] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EpisodeExports":
        exports: list[EpisodeExport] = []
        for item in as_list(data.get("data")):
            values = as_dict(item)
            if values:
                exports.append(EpisodeExport.from_dict(values))
        meta = as_dict(data.get("meta"))
        return cls(lookback_days=get_int(meta, "lookback_days"), exports=exports)


@dataclass(frozen=True)
class ExportDelivery:
    """A delivery of an export to the team.

    Unverified: our team had no deliveries when this was written, so only the
    ID, status and creation time are read; everything else is in raw.
    """

    delivery_id: str
    status: str | None = None
    created_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ExportDelivery":
        return cls(
            delivery_id=get_str(data, "id") or get_str(data, "delivery_id") or "",
            status=get_str(data, "status"),
            created_at=get_timestamp(data, "created_at"),
            raw=data,
        )
