"""Shared plumbing for resource groups."""

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from urllib.parse import quote

from podscan_api.exceptions import NotFoundError
from podscan_api.models._parse import as_dict
from podscan_api.models.common import Page, Pagination, parse_items
from podscan_api.responses import ApiResponse
from podscan_api.transport import RequestSpec

if TYPE_CHECKING:
    from podscan_api.client import PodscanClient

T = TypeVar("T")


def path_segment(value: str) -> str:
    """Percent-encode one URL path segment (an ID, country code, category...).

    IDs come from callers, possibly from untrusted input, so "/", "?", "#" and
    dot-segments must not be able to reach a different endpoint.
    """
    text = str(value)
    if text in ("", ".", ".."):
        raise ValueError(f"invalid path segment: {text!r}")
    return quote(text, safe="")


def unwrap(data: Any, key: str) -> Any:
    """Return data[key] when the payload is wrapped as {key: ...}, else data itself."""
    if isinstance(data, dict) and key in data:
        return data[key]
    return data


def unwrap_object(data: Any, key: str) -> dict[str, Any] | None:
    """A single wrapped object; a one-item list is accepted too. None when absent."""
    value = unwrap(data, key)
    if isinstance(value, list):
        value = value[0] if value else None
    return value if isinstance(value, dict) and value else None


class Resource:
    def __init__(self, client: "PodscanClient") -> None:
        self._client = client

    def _get(self, path: str, params: Mapping[str, Any] | None = None) -> ApiResponse:
        return self._client.get(path, params)

    def _get_object(self, path: str) -> dict[str, Any] | None:
        """The payload as a dict, or None on 404 (Podscan's "no data" answer)."""
        try:
            response = self._get(path)
        except NotFoundError:
            return None
        data = response.data
        return data if isinstance(data, dict) and data else None

    def _post(self, path: str, json_body: Any, idempotent: bool = False) -> ApiResponse:
        spec = RequestSpec(method="POST", path=path, json_body=json_body, idempotent=idempotent)
        return self._client.request(spec)

    @staticmethod
    def _page(response: ApiResponse, key: str, parser: Callable[[Any], T]) -> Page[T]:
        return Page(
            items=parse_items(unwrap(response.data, key), parser),
            pagination=Pagination.from_dict(as_dict(response.data).get("pagination")),
            aliases_followed=response.aliases_followed,
        )
