"""Lenient field readers for API payloads.

Podscan is a PHP API: an empty object can arrive as [] and numbers sometimes
arrive as strings ("0.8200"). These helpers normalise that so models never
crash on an unexpected but harmless shape.
"""

import math
from typing import Any

from podscan_api.timeutil import parse_timestamp

_TRUE_STRINGS = ("true", "1", "yes")
_FALSE_STRINGS = ("false", "0", "no")


def as_dict(value: Any) -> dict[str, Any]:
    """A dict, or {} for None / [] / anything else."""
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def get_str(data: dict[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is None or isinstance(value, (bool, dict, list)):
        return None
    text = str(value)
    return text if text != "" else None


def get_int(data: dict[str, Any], key: str) -> int | None:
    value = data.get(key)
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(value)  # exact for "123"; float() would round past 2**53
    except (TypeError, ValueError, OverflowError):
        pass
    try:
        return int(float(value))  # "0.82", 12.0
    except (TypeError, ValueError, OverflowError):
        return None


def get_float(data: dict[str, Any], key: str) -> float | None:
    value = data.get(key)
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def get_bool(data: dict[str, Any], key: str) -> bool | None:
    value = data.get(key)
    if isinstance(value, bool):
        return value
    if value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in _TRUE_STRINGS:
            return True
        if text in _FALSE_STRINGS:
            return False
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
