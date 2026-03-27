import pytest
from datetime import datetime, timezone
from unittest.mock import patch
from timeframe import parse_timeframe, normalize_slug


@patch("timeframe.datetime")
def test_last_7_days(mock_dt):
    mock_dt.now.return_value = datetime(2026, 3, 27, tzinfo=timezone.utc)
    mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
    cutoff, slug = parse_timeframe("last 7 days")
    assert slug == "last-7-days"
    assert cutoff.year == 2026
    assert cutoff.month == 3
    assert cutoff.day == 20


@patch("timeframe.datetime")
def test_last_30_days(mock_dt):
    mock_dt.now.return_value = datetime(2026, 3, 27, tzinfo=timezone.utc)
    mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
    cutoff, slug = parse_timeframe("last 30 days")
    assert slug == "last-30-days"
    assert cutoff.day == 25  # March 27 - 30 = Feb 25


@patch("timeframe.datetime")
def test_last_week(mock_dt):
    mock_dt.now.return_value = datetime(2026, 3, 27, tzinfo=timezone.utc)
    mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
    cutoff, slug = parse_timeframe("last week")
    assert slug == "last-week"
    assert cutoff.day == 20


@patch("timeframe.datetime")
def test_last_month(mock_dt):
    mock_dt.now.return_value = datetime(2026, 3, 27, tzinfo=timezone.utc)
    mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
    cutoff, slug = parse_timeframe("last month")
    assert slug == "last-month"
    assert cutoff.month == 2


def test_normalize_slug():
    assert normalize_slug("last 7 days") == "last-7-days"
    assert normalize_slug("Last 30 Days") == "last-30-days"
    assert normalize_slug("LAST WEEK") == "last-week"


def test_unknown_timeframe_raises():
    with pytest.raises(ValueError, match="Unrecognized timeframe"):
        parse_timeframe("yesterday")
