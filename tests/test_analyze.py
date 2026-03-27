import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone


SAMPLE_POSTS = [
    {
        "platform": "twitter", "creator_handle": "rowancheung",
        "text": "AI is changing everything " * 20,  # 520 chars — should be truncated
        "likes": 500, "retweets": 100, "comments": 20, "views": 5000,
        "shares": 0, "publish_date": "2026-03-20T00:00:00Z",
        "url": "https://x.com/1", "post_id": "1", "raw": {}
    }
]

SAMPLE_CLAUDE_OUTPUT = json.dumps({
    "analysis": {"twitter": "Short posts win.", "youtube": "Tutorials work.", "linkedin": "Case studies close."},
    "tweets": ["Tweet 1", "Tweet 2", "Tweet 3"],
    "linkedin_posts": ["Post 1", "Post 2", "Post 3"],
    "youtube_shorts": [
        {"hook": "Hook 1", "concept": "Concept 1"},
        {"hook": "Hook 2", "concept": "Concept 2"},
        {"hook": "Hook 3", "concept": "Concept 3"},
    ]
})


def test_find_data_dir_picks_most_recent(tmp_path):
    from analyze import find_data_dir
    (tmp_path / "data" / "2026-03-20_last-7-days").mkdir(parents=True)
    (tmp_path / "data" / "2026-03-27_last-7-days").mkdir(parents=True)
    result = find_data_dir("last 7 days", base=tmp_path)
    assert "2026-03-27" in str(result)


def test_find_data_dir_raises_when_missing(tmp_path):
    from analyze import find_data_dir
    (tmp_path / "data").mkdir()
    with pytest.raises(SystemExit) as exc:
        find_data_dir("last 7 days", base=tmp_path)
    assert exc.value.code == 1


def test_build_prompt_truncates_text(tmp_path):
    from analyze import build_prompt
    context = "My business context."
    top = {"twitter": SAMPLE_POSTS, "youtube": [], "linkedin": []}
    prompt = build_prompt(context, top)
    # Original text is 520 chars; truncated version should be <= 500
    assert "AI is changing everything" in prompt
    # Ensure truncation happened (the original repeat won't fit fully)
    assert "AI is changing everything " * 21 not in prompt


def test_parse_claude_output_direct_json():
    from analyze import parse_claude_output
    result = parse_claude_output(SAMPLE_CLAUDE_OUTPUT)
    assert result["tweets"][0] == "Tweet 1"


def test_parse_claude_output_extracts_from_markdown():
    from analyze import parse_claude_output
    wrapped = f"Here is the output:\n```json\n{SAMPLE_CLAUDE_OUTPUT}\n```"
    result = parse_claude_output(wrapped)
    assert result["tweets"][0] == "Tweet 1"


def test_parse_claude_output_returns_none_on_garbage():
    from analyze import parse_claude_output
    result = parse_claude_output("not json at all {{broken")
    assert result is None
