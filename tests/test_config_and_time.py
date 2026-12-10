import pytest

from podscan_api import PodscanConfig, PodscanConfigError
from podscan_api.config import DEFAULT_BASE_URL
from podscan_api.timeutil import format_date, format_datetime, parse_timestamp

# 2024-07-03 15:44:25 UTC
TS = 1720021465


def test_config_from_env() -> None:
    config = PodscanConfig.from_env({"PODSCAN_API_KEY": "k", "PODSCAN_TEAM_ID": "te_1"})
    assert config.api_key == "k"
    assert config.team_id == "te_1"
    assert config.base_url == DEFAULT_BASE_URL


def test_config_from_env_requires_key() -> None:
    with pytest.raises(PodscanConfigError):
        PodscanConfig.from_env({})


def test_config_rejects_blank_key() -> None:
    with pytest.raises(PodscanConfigError):
        PodscanConfig(api_key="   ")


def test_config_repr_hides_key() -> None:
    assert "secret-value" not in repr(PodscanConfig(api_key="secret-value"))


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2024-07-03 15:44:25", TS),
        ("2024-07-03T15:44:25Z", TS),
        ("2024-07-03T15:44:25+00:00", TS),
        ("2024-07-03T17:44:25+02:00", TS),
        ("2024-07-03T15:44:25.000000Z", TS),
        ("2024-07-03", TS - (15 * 3600 + 44 * 60 + 25)),
        (TS, TS),
        (None, None),
        ("", None),
        ("not a date", None),
    ],
)
def test_parse_timestamp(value: object, expected: int | None) -> None:
    assert parse_timestamp(value) == expected  # type: ignore[arg-type]


def test_format_round_trip() -> None:
    assert format_datetime(TS) == "2024-07-03 15:44:25"
    assert format_date(TS) == "2024-07-03"
    assert parse_timestamp(format_datetime(TS)) == TS


@pytest.mark.parametrize(
    "base_url", ["http://podscan.fm/api/v1", "podscan.fm/api/v1", "https://", "ftp://x"]
)
def test_config_requires_https_base_url(base_url: str) -> None:
    with pytest.raises(PodscanConfigError):
        PodscanConfig(api_key="k", base_url=base_url)


def test_config_rejects_negative_retry_wait() -> None:
    with pytest.raises(PodscanConfigError):
        PodscanConfig(api_key="k", max_retry_wait_seconds=-1)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_parse_timestamp_ignores_non_finite(value: float) -> None:
    assert parse_timestamp(value) is None
