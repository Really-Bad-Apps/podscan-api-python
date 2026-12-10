"""Lenient field readers for API payloads.

Podscan is a PHP API: an empty object can arrive as [] and numbers sometimes
arrive as strings ("0.8200"). These helpers normalise that so models never
crash on an unexpected but harmless shape.
"""

from typing import Any

from podscan_api.timeutil import parse_timestamp


def as_dict(value: Any) -> dict[str, Any]:
    """A dict, or {} for None / [] / anything else."""
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def get_str(data: dict[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is None or isinstance(value, (dict, list)):
        return None
    text = str(value)
    return text if text != "" else None


def get_int(data: dict[str, Any], key: str) -> int | None:
    value = data.get(key)
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def get_float(data: dict[str, Any], key: str) -> float | None:
    value = data.get(key)
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def get_bool(data: dict[str, Any], key: str) -> bool | None:
    value = data.get(key)
    if isinstance(value, bool):
        return value
    if value in (0, 1):
        return bool(value)
    if isinstance(value, str) and value.lower() in ("true", "false"):
        return value.lower() == "true"
    return None


def get_timestamp(data: dict[str, Any], key: str) -> int | None:
    value = data.get(key)
    if isinstance(value, (str, int, float)):
        return parse_timestamp(value)
    return None


def get_str_list(data: dict[str, Any], key: str) -> list[str]:
    strings: list[str] = []
    for item in as_list(data.get(key)):
        if isinstance(item, str):
            strings.append(item)
    return strings
