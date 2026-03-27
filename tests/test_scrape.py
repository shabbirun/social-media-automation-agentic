import json
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path


def test_startup_validation_missing_env(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APIFY_API_KEY", raising=False)
    # No .env file
    (tmp_path / "creators.md").write_text("## YouTube\n")
    import importlib, scrape
    with pytest.raises(SystemExit) as exc:
        scrape.validate_startup()
    assert exc.value.code == 1


def test_startup_validation_missing_creators(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("APIFY_API_KEY=test_key")
    import scrape
    with pytest.raises(SystemExit) as exc:
        scrape.validate_startup()
    assert exc.value.code == 1


def test_run_actor_returns_normalized_posts():
    from scrape import run_actor_with_fallback
    mock_client = MagicMock()
    mock_run = {"status": "SUCCEEDED", "defaultDatasetId": "dataset-123"}
    mock_client.actor.return_value.call.return_value = mock_run
    mock_dataset = MagicMock()
    mock_dataset.iterate_items.return_value = [
        {"id": "1", "full_text": "hello", "url": "http://x.com/1",
         "created_at": "2026-03-20T00:00:00Z", "favorite_count": 10,
         "reply_count": 2, "retweet_count": 5, "views": 100}
    ]
    mock_client.dataset.return_value = mock_dataset

    posts, actor_used = run_actor_with_fallback(
        client=mock_client,
        primary_actor="apidojo/tweet-scraper",
        fallback_actor="quacker/twitter-scraper",
        actor_input={"startUrls": ["https://x.com/test"], "maxTweets": 20},
        platform="twitter",
        creators=[{"handle": "test", "url": "https://x.com/test"}],
    )
    assert len(posts) == 1
    assert actor_used == "apidojo/tweet-scraper"
    assert posts[0]["platform"] == "twitter"
    assert posts[0]["text"] == "hello"


def test_filter_by_cutoff():
    from scrape import filter_by_cutoff
    from datetime import datetime, timezone
    cutoff = datetime(2026, 3, 20, tzinfo=timezone.utc)
    posts = [
        {"publish_date": "2026-03-21T00:00:00Z"},  # after cutoff — keep
        {"publish_date": "2026-03-19T00:00:00Z"},  # before cutoff — drop
        {"publish_date": ""},                        # no date — drop
    ]
    result = filter_by_cutoff(posts, cutoff)
    assert len(result) == 1
    assert result[0]["publish_date"] == "2026-03-21T00:00:00Z"
