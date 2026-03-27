from renderer import render_html


SAMPLE_CLAUDE_JSON = {
    "analysis": {
        "twitter": "Short-form AI news dominates. The mechanism: urgency + specificity drives clicks.",
        "youtube": "Tutorial-style builds outperform commentary. Viewers want step-by-step.",
        "linkedin": "Founder pain posts get comments. Specificity signals authority."
    },
    "tweets": [
        "I built a WhatsApp AI agent in 2 hours. Here's exactly how I did it (thread):",
        "Most AI educators talk about tools. I build systems. Big difference.",
        "Claude Code just changed how I do client work. Here's what I shipped this week:"
    ],
    "linkedin_posts": [
        "Built a multilingual video pipeline for a client this week.\n\nResult: 80% time saved on post-production.\n\nHere's the exact n8n + Claude workflow...",
        "The #1 reason AI projects fail at SMBs isn't the tech.\n\nIt's the absence of a system.\n\nI've seen it 20 times. Here's what I tell every founder...",
        "Helped a consultant cut their proposal writing time by 70% this week.\n\nTool: Claude Code + a custom template.\n\nDM me if you want the template."
    ],
    "youtube_shorts": [
        {"hook": "I let Claude Code run my agency for 24 hours", "concept": "Show the actual outputs — good and bad — with a verdict on what it can and can't replace."},
        {"hook": "Why your n8n automations keep breaking", "concept": "The 3 mistakes I see every time: no error handling, hardcoded creds, no logging."},
        {"hook": "I built this client workflow in 47 minutes", "concept": "Screen recording of a real n8n + Claude build from scratch, no cuts."}
    ]
}

SAMPLE_META = {
    "timeframe": "last 7 days",
    "run_date": "2026-03-27",
    "platforms": {
        "twitter": {"status": "ok", "post_count": 45, "actor": "apidojo/tweet-scraper"},
        "youtube": {"status": "ok", "post_count": 18, "actor": "streamers/youtube-scraper"},
        "linkedin": {"status": "failed", "post_count": 0, "actor": "supreme_coder/linkedin-post", "fallback": "curious_coder/linkedin-posts-scraper"}
    },
    "top_posts": {
        "twitter": [],
        "youtube": [],
        "linkedin": []
    }
}


def test_render_returns_string():
    html = render_html(SAMPLE_CLAUDE_JSON, SAMPLE_META)
    assert isinstance(html, str)
    assert len(html) > 500


def test_render_contains_header():
    html = render_html(SAMPLE_CLAUDE_JSON, SAMPLE_META)
    assert "Content Intelligence Report" in html
    assert "last 7 days" in html


def test_render_contains_tweets():
    html = render_html(SAMPLE_CLAUDE_JSON, SAMPLE_META)
    for tweet in SAMPLE_CLAUDE_JSON["tweets"]:
        assert tweet[:30] in html


def test_render_contains_linkedin_posts():
    html = render_html(SAMPLE_CLAUDE_JSON, SAMPLE_META)
    assert "Built a multilingual video pipeline" in html


def test_render_contains_youtube_shorts():
    html = render_html(SAMPLE_CLAUDE_JSON, SAMPLE_META)
    assert "I let Claude Code run my agency" in html


def test_render_shows_failed_platform():
    html = render_html(SAMPLE_CLAUDE_JSON, SAMPLE_META)
    assert "failed" in html.lower() or "no data" in html.lower()


def test_render_is_self_contained():
    html = render_html(SAMPLE_CLAUDE_JSON, SAMPLE_META)
    # No external stylesheet or script src links
    assert 'src="http' not in html
    assert 'href="http' not in html


def test_render_has_copy_buttons():
    html = render_html(SAMPLE_CLAUDE_JSON, SAMPLE_META)
    assert "clipboard" in html.lower() or "copy" in html.lower()
