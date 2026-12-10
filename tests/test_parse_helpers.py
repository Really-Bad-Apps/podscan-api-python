"""Lenient field readers and model parsing on odd PHP-style payloads."""

import pytest

from podscan_api.models import ChartHistory, PodcastBrandSafety, Topic
from podscan_api.models._parse import get_bool, get_float, get_int, get_str
from podscan_api.models.discovery import ChartCategory


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (12, 12),
        ("12", 12),
        ("0.82", 0),
        (12.9, 12),
        (9007199254740993, 9007199254740993),
        ("12345678901234567891", 12345678901234567891),
        ("1e400", None),
        (float("inf"), None),
        (float("nan"), None),
        ("abc", None),
        (True, None),
        (None, None),
    ],
)
def test_get_int(value: object, expected: int | None) -> None:
    assert get_int({"v": value}, "v") == expected


@pytest.mark.parametrize("value", [float("inf"), float("nan"), "Infinity", True])
def test_get_float_rejects_non_finite_and_bools(value: object) -> None:
    assert get_float({"v": value}, "v") is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [(False, None), (True, None), ("", None), (0, "0"), ("x", "x"), ([], None)],
)
def test_get_str(value: object, expected: str | None) -> None:
    assert get_str({"v": value}, "v") == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (True, True),
        (1, True),
        ("1", True),
        ("Yes", True),
        ("true", True),
        (0, False),
        ("0", False),
        ("no", False),
        ("maybe", None),
        (None, None),
    ],
)
def test_get_bool(value: object, expected: bool | None) -> None:
    assert get_bool({"v": value}, "v") is expected


def test_topic_related_topics_accepts_keyed_object() -> None:
    topic = Topic.from_dict(
        {"topic_id": "tp_1", "related_topics": {"17": {"topic_id": "tp_2", "name": "AI"}}}
    )
    assert [ref.topic_id for ref in topic.related_topics] == ["tp_2"]


def test_chart_subcategories_from_object_and_list() -> None:
    apple = ChartCategory.from_dict({"slug": "arts", "subcategories": {"books": None}})
    assert apple.subcategories[0].slug == "books"
    assert apple.subcategories[0].name is None
    listed = ChartCategory.from_dict(
        {"slug": "arts", "subcategories": [{"slug": "books", "name": "Books"}, "junk"]}
    )
    assert [sub.name for sub in listed.subcategories] == ["Books"]


def test_non_dict_rows_are_skipped() -> None:
    history = ChartHistory.from_dict(
        {"podcast_id": "pd_1", "chart_history": [None, "x", {"rank": 3}], "trends": {"trends": [1]}}
    )
    assert [position.rank for position in history.positions] == [3]
    assert history.trends == []
    safety = PodcastBrandSafety.from_dict(
        {"podcast_id": "pd_1", "categories": ["x", {"name": "A"}]}
    )
    assert [category.name for category in safety.categories] == ["A"]
