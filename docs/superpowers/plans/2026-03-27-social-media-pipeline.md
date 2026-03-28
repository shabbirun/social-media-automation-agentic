# Social Media Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a two-phase Python pipeline that scrapes creator posts via Apify, analyzes them with `claude -p`, and renders a polished HTML report with ready-to-post content ideas.

**Architecture:** Phase 1 (`scrape.py`) fetches posts from Twitter/X, YouTube, and LinkedIn via Apify actors and caches raw JSON to `data/`. Phase 2 (`analyze.py`) loads the cache, scores posts, calls `claude -p` with a structured prompt, and renders a self-contained HTML file. A thin `run.py` chains both phases.

**Tech Stack:** Python 3.10+, `apify-client`, `python-dotenv`, `subprocess` (stdlib), `pytest`

---

## File Map

| File | Responsibility |
|---|---|
| `requirements.txt` | `apify-client`, `python-dotenv`, `pytest` |
| `timeframe.py` | Parse "last 7 days" → cutoff datetime + normalized slug |
| `creators.py` | Parse `creators.md` Markdown tables → handles + URLs per platform |
| `normalize.py` | Map raw Apify response fields → normalized post schema |
| `scoring.py` | Compute per-platform engagement score, select top N posts |
| `renderer.py` | Build self-contained HTML string from Claude JSON + metadata |
| `scrape.py` | Startup validation, run Apify actors with fallback, save to `data/` |
| `analyze.py` | Startup validation, load cache, call `claude -p`, save JSON + HTML |
| `run.py` | Thin entry point: chains `scrape.py` → `analyze.py` |
| `tests/test_timeframe.py` | Unit tests for timeframe parsing and normalization |
| `tests/test_creators.py` | Unit tests for `creators.md` parser |
| `tests/test_normalize.py` | Unit tests for Apify field mapping |
| `tests/test_scoring.py` | Unit tests for engagement scoring |
| `tests/test_renderer.py` | Unit tests for HTML renderer |
| `tests/test_scrape.py` | Integration tests for scrape phase (mocked Apify) |
| `tests/test_analyze.py` | Integration tests for analyze phase (mocked subprocess) |

---

## Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create `requirements.txt`**

```
apify-client>=1.7.0
python-dotenv>=1.0.0
pytest>=8.0.0
```

- [ ] **Step 2: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: No errors. `pip show apify-client` shows version ≥ 1.7.0.

- [ ] **Step 3: Create `tests/__init__.py`**

Empty file — makes `tests/` a package so pytest finds it.

```bash
mkdir -p tests && touch tests/__init__.py
```

- [ ] **Step 4: Verify pytest runs**

```bash
pytest tests/ -v
```

Expected: `no tests ran` (0 collected) — not an error.

- [ ] **Step 5: Commit**

```bash
git init  # only if not already a git repo
git add requirements.txt tests/__init__.py
git commit -m "chore: project setup — deps and test scaffolding"
```

---

## Task 2: Timeframe Module

**Files:**
- Create: `timeframe.py`
- Create: `tests/test_timeframe.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_timeframe.py`:

```python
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
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
pytest tests/test_timeframe.py -v
```

Expected: `ModuleNotFoundError: No module named 'timeframe'`

- [ ] **Step 3: Implement `timeframe.py`**

```python
import re
from datetime import datetime, timedelta, timezone


def normalize_slug(timeframe: str) -> str:
    return timeframe.strip().lower().replace(" ", "-")


def parse_timeframe(timeframe: str) -> tuple[datetime, str]:
    """Parse a human timeframe string into (cutoff_datetime, normalized_slug).

    Supported: "last N days", "last week", "last month"
    """
    slug = normalize_slug(timeframe)
    now = datetime.now(tz=timezone.utc)

    # "last N days"
    m = re.match(r"^last-(\d+)-days$", slug)
    if m:
        days = int(m.group(1))
        return now - timedelta(days=days), slug

    if slug == "last-week":
        return now - timedelta(weeks=1), slug

    if slug == "last-month":
        # Subtract 30 days as a simple approximation
        return now - timedelta(days=30), slug

    raise ValueError(f"Unrecognized timeframe: '{timeframe}'. "
                     f"Supported: 'last N days', 'last week', 'last month'")
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
pytest tests/test_timeframe.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add timeframe.py tests/test_timeframe.py
git commit -m "feat: timeframe parsing and slug normalization"
```

---

## Task 3: creators.md Parser

**Files:**
- Create: `creators.py`
- Create: `tests/test_creators.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_creators.py`:

```python
import pytest
import textwrap
from creators import parse_creators_md


SAMPLE_MD = textwrap.dedent("""
    # Creators I Track

    ## YouTube

    | Handle | URL |
    |--------|-----|
    | nateherk | https://www.youtube.com/@nateherk |
    | Chase-H-AI | https://www.youtube.com/@Chase-H-AI |

    ## X (Twitter)

    | Handle | URL |
    |--------|-----|
    | rowancheung | https://x.com/rowancheung |
    | sama | https://x.com/sama |

    ## LinkedIn

    _Add LinkedIn URLs here as you identify them._

    | Name / Handle | URL |
    |---------------|-----|
    | Nick Saraev | https://www.linkedin.com/in/nick-saraev/ |
""")


def test_parses_youtube(tmp_path):
    f = tmp_path / "creators.md"
    f.write_text(SAMPLE_MD)
    result = parse_creators_md(str(f))
    assert len(result["youtube"]) == 2
    assert result["youtube"][0] == {
        "handle": "nateherk",
        "url": "https://www.youtube.com/@nateherk"
    }


def test_parses_twitter(tmp_path):
    f = tmp_path / "creators.md"
    f.write_text(SAMPLE_MD)
    result = parse_creators_md(str(f))
    assert len(result["twitter"]) == 2
    assert result["twitter"][1] == {
        "handle": "sama",
        "url": "https://x.com/sama"
    }


def test_parses_linkedin(tmp_path):
    f = tmp_path / "creators.md"
    f.write_text(SAMPLE_MD)
    result = parse_creators_md(str(f))
    assert len(result["linkedin"]) == 1
    assert result["linkedin"][0]["url"] == "https://www.linkedin.com/in/nick-saraev/"


def test_skips_placeholder_rows(tmp_path):
    md = textwrap.dedent("""
        ## LinkedIn

        _Add LinkedIn URLs here as you identify them._

        | Name / Handle | URL |
        |---------------|-----|
    """)
    f = tmp_path / "creators.md"
    f.write_text(md)
    result = parse_creators_md(str(f))
    assert result["linkedin"] == []


def test_missing_section_returns_empty(tmp_path):
    f = tmp_path / "creators.md"
    f.write_text("## YouTube\n\n| Handle | URL |\n|---|---|\n| x | https://y.com |\n")
    result = parse_creators_md(str(f))
    assert result["twitter"] == []
    assert result["linkedin"] == []
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
pytest tests/test_creators.py -v
```

Expected: `ModuleNotFoundError: No module named 'creators'`

- [ ] **Step 3: Implement `creators.py`**

```python
import re


SECTION_MAP = {
    "youtube": ["## youtube"],
    "twitter": ["## x (twitter)", "## twitter"],
    "linkedin": ["## linkedin"],
}


def parse_creators_md(path: str) -> dict[str, list[dict]]:
    """Parse creators.md and return handles + URLs per platform.

    Returns: {"youtube": [...], "twitter": [...], "linkedin": [...]}
    Each item: {"handle": str, "url": str}
    """
    with open(path, encoding="utf-8") as f:
        content = f.read()

    result = {"youtube": [], "twitter": [], "linkedin": []}

    # Split into sections by ## headers
    sections = re.split(r"\n(?=## )", content)

    for section in sections:
        lines = section.strip().splitlines()
        if not lines:
            continue
        header = lines[0].strip().lower()

        platform = None
        for key, aliases in SECTION_MAP.items():
            if header in aliases:
                platform = key
                break
        if platform is None:
            continue

        # Find table rows (skip header and separator lines)
        for line in lines[1:]:
            line = line.strip()
            if not line.startswith("|") or line.startswith("|---") or line.startswith("| ---"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 2:
                continue
            handle = cells[0].strip()
            url = cells[1].strip()
            # Skip separator, empty, or placeholder rows
            if not url.startswith("http"):
                continue
            result[platform].append({"handle": handle, "url": url})

    return result
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
pytest tests/test_creators.py -v
```

Expected: All 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add creators.py tests/test_creators.py
git commit -m "feat: creators.md parser"
```

---

## Task 4: Post Normalization

**Files:**
- Create: `normalize.py`
- Create: `tests/test_normalize.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_normalize.py`:

```python
from normalize import normalize_post, FIELD_MAPS


def test_normalize_twitter_post():
    raw = {
        "id": "123",
        "full_text": "Hello world",
        "url": "https://x.com/user/status/123",
        "created_at": "2026-03-20T10:00:00Z",
        "favorite_count": 500,
        "reply_count": 20,
        "retweet_count": 100,
        "views": 5000,
    }
    post = normalize_post(raw, "twitter", "rowancheung")
    assert post["platform"] == "twitter"
    assert post["creator_handle"] == "rowancheung"
    assert post["text"] == "Hello world"
    assert post["likes"] == 500
    assert post["retweets"] == 100
    assert post["comments"] == 20
    assert post["views"] == 5000
    assert post["shares"] == 0
    assert post["publish_date"] == "2026-03-20T10:00:00Z"
    assert post["raw"] == raw


def test_normalize_youtube_post():
    raw = {
        "id": "abc",
        "title": "How I automated my business",
        "url": "https://youtube.com/watch?v=abc",
        "publishedAt": "2026-03-18T08:00:00Z",
        "likes": 200,
        "commentsCount": 40,
        "viewCount": 10000,
    }
    post = normalize_post(raw, "youtube", "nateherk")
    assert post["text"] == "How I automated my business"
    assert post["views"] == 10000
    assert post["likes"] == 200
    assert post["comments"] == 40
    assert post["retweets"] == 0


def test_normalize_linkedin_post():
    raw = {
        "urn": "urn:li:activity:123",
        "text": "Here's what I built this week",
        "postUrl": "https://linkedin.com/feed/update/123",
        "publishedAt": "2026-03-19T09:00:00Z",
        "numLikes": 300,
        "numComments": 50,
        "numShares": 25,
    }
    post = normalize_post(raw, "linkedin", "Nick Saraev")
    assert post["text"] == "Here's what I built this week"
    assert post["likes"] == 300
    assert post["shares"] == 25
    assert post["retweets"] == 0
    assert post["views"] == 0


def test_missing_fields_default_to_zero():
    raw = {"id": "x", "title": "something"}
    post = normalize_post(raw, "youtube", "chase")
    assert post["likes"] == 0
    assert post["views"] == 0
    assert post["publish_date"] == ""
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
pytest tests/test_normalize.py -v
```

Expected: `ModuleNotFoundError: No module named 'normalize'`

- [ ] **Step 3: Implement `normalize.py`**

```python
# Field mappings: normalized_field -> {platform: raw_field}
FIELD_MAPS = {
    "post_id":      {"twitter": "id",           "youtube": "id",          "linkedin": "urn"},
    "text":         {"twitter": "full_text",     "youtube": "title",       "linkedin": "text"},
    "url":          {"twitter": "url",           "youtube": "url",         "linkedin": "postUrl"},
    "publish_date": {"twitter": "created_at",    "youtube": "publishedAt", "linkedin": "publishedAt"},
    "likes":        {"twitter": "favorite_count","youtube": "likes",       "linkedin": "numLikes"},
    "comments":     {"twitter": "reply_count",   "youtube": "commentsCount","linkedin": "numComments"},
    "retweets":     {"twitter": "retweet_count", "youtube": None,          "linkedin": None},
    "shares":       {"twitter": None,            "youtube": None,          "linkedin": "numShares"},
    "views":        {"twitter": "views",         "youtube": "viewCount",   "linkedin": None},
}

# Twitter fallback: some actors use 'text' instead of 'full_text'
_TWITTER_TEXT_FALLBACK = "text"


def normalize_post(raw: dict, platform: str, creator_handle: str) -> dict:
    """Map raw Apify actor output to the normalized post schema."""
    def get(field: str):
        raw_key = FIELD_MAPS[field].get(platform)
        if raw_key is None:
            return None
        value = raw.get(raw_key)
        # Twitter text fallback
        if field == "text" and platform == "twitter" and value is None:
            value = raw.get(_TWITTER_TEXT_FALLBACK)
        return value

    return {
        "platform": platform,
        "creator_handle": creator_handle,
        "post_id": get("post_id") or "",
        "text": get("text") or "",
        "url": get("url") or "",
        "likes": int(get("likes") or 0),
        "comments": int(get("comments") or 0),
        "retweets": int(get("retweets") or 0),
        "shares": int(get("shares") or 0),
        "views": int(get("views") or 0),
        "publish_date": get("publish_date") or "",
        "raw": raw,
    }
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
pytest tests/test_normalize.py -v
```

Expected: All 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add normalize.py tests/test_normalize.py
git commit -m "feat: Apify response normalization"
```

---

## Task 5: Engagement Scoring

**Files:**
- Create: `scoring.py`
- Create: `tests/test_scoring.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_scoring.py`:

```python
import pytest
from scoring import score_post, top_posts


def make_post(platform, likes=0, comments=0, retweets=0, shares=0, views=0):
    return {
        "platform": platform,
        "likes": likes, "comments": comments,
        "retweets": retweets, "shares": shares, "views": views,
        "text": "test", "url": "", "post_id": "1",
        "creator_handle": "x", "publish_date": "", "raw": {},
    }


def test_twitter_score():
    p = make_post("twitter", likes=100, retweets=50, comments=10)
    assert score_post(p) == 100 + 50 * 2 + 10  # 210


def test_youtube_score():
    p = make_post("youtube", views=1000, likes=20, comments=5)
    assert score_post(p) == 1000 + 20 * 10 + 5 * 5  # 1225


def test_linkedin_score():
    p = make_post("linkedin", likes=200, comments=30, shares=10)
    assert score_post(p) == 200 + 30 * 3 + 10 * 2  # 310


def test_top_posts_returns_n(tmp_path):
    posts = [make_post("twitter", likes=i) for i in range(10)]
    result = top_posts(posts, "twitter", n=5)
    assert len(result) == 5
    # Top 5 should be the highest-liked
    assert result[0]["likes"] == 9


def test_top_posts_fewer_than_n():
    posts = [make_post("twitter", likes=i) for i in range(3)]
    result = top_posts(posts, "twitter", n=5)
    assert len(result) == 3


def test_top_posts_filters_by_platform():
    posts = [make_post("twitter", likes=100), make_post("youtube", views=9999)]
    result = top_posts(posts, "twitter", n=5)
    assert len(result) == 1
    assert result[0]["platform"] == "twitter"
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
pytest tests/test_scoring.py -v
```

Expected: `ModuleNotFoundError: No module named 'scoring'`

- [ ] **Step 3: Implement `scoring.py`**

```python
def score_post(post: dict) -> int:
    """Compute platform-appropriate engagement score."""
    platform = post["platform"]
    if platform == "twitter":
        return post["likes"] + post["retweets"] * 2 + post["comments"]
    if platform == "youtube":
        return post["views"] + post["likes"] * 10 + post["comments"] * 5
    if platform == "linkedin":
        return post["likes"] + post["comments"] * 3 + post["shares"] * 2
    return post["likes"]  # safe default for unknown platforms


def top_posts(posts: list[dict], platform: str, n: int = 5) -> list[dict]:
    """Return the top N posts for a platform, sorted by engagement score descending."""
    platform_posts = [p for p in posts if p["platform"] == platform]
    return sorted(platform_posts, key=score_post, reverse=True)[:n]
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
pytest tests/test_scoring.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add scoring.py tests/test_scoring.py
git commit -m "feat: per-platform engagement scoring"
```

---

## Task 6: HTML Renderer

**Files:**
- Create: `renderer.py`
- Create: `tests/test_renderer.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_renderer.py`:

```python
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
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
pytest tests/test_renderer.py -v
```

Expected: `ModuleNotFoundError: No module named 'renderer'`

- [ ] **Step 3: Implement `renderer.py`**

```python
def render_html(claude_json: dict, meta: dict) -> str:
    """Render a self-contained HTML report from Claude's analysis JSON and run metadata."""
    timeframe = meta.get("timeframe", "")
    run_date = meta.get("run_date", "")
    platforms = meta.get("platforms", {})
    top_posts = meta.get("top_posts", {})
    analysis = claude_json.get("analysis", {})
    tweets = claude_json.get("tweets", [])
    linkedin_posts = claude_json.get("linkedin_posts", [])
    youtube_shorts = claude_json.get("youtube_shorts", [])

    total_posts = sum(p.get("post_count", 0) for p in platforms.values())
    total_creators = sum(
        len(top_posts.get(k, [])) for k in ["twitter", "youtube", "linkedin"]
    )
    active_platforms = sum(1 for p in platforms.values() if p.get("status") == "ok")
    failures = [k for k, v in platforms.items() if v.get("status") == "failed"]

    def platform_badge(name):
        info = platforms.get(name, {})
        status = info.get("status", "unknown")
        count = info.get("post_count", 0)
        color = "#22c55e" if status == "ok" else "#ef4444"
        label = f"{name.title()}: {count} posts" if status == "ok" else f"{name.title()}: failed"
        return f'<span class="badge" style="background:{color}20;color:{color};border:1px solid {color}40">{label}</span>'

    def copy_button(target_id):
        return f'''<button class="copy-btn" onclick="copyText('{target_id}')">Copy</button>'''

    def tweet_cards():
        cards = []
        for i, tweet in enumerate(tweets):
            tid = f"tweet-{i}"
            escaped = tweet.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            cards.append(f'''
            <div class="content-card">
              <div class="card-meta">
                <span class="platform-tag twitter-tag">Twitter/X</span>
                <span class="char-count">{len(tweet)}/280</span>
              </div>
              <pre id="{tid}" class="content-text">{escaped}</pre>
              {copy_button(tid)}
            </div>''')
        return "\n".join(cards) if cards else '<p class="no-data">No tweets generated.</p>'

    def linkedin_cards():
        cards = []
        for i, post in enumerate(linkedin_posts):
            lid = f"li-{i}"
            escaped = post.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            cards.append(f'''
            <div class="content-card">
              <div class="card-meta">
                <span class="platform-tag linkedin-tag">LinkedIn</span>
              </div>
              <pre id="{lid}" class="content-text">{escaped}</pre>
              {copy_button(lid)}
            </div>''')
        return "\n".join(cards) if cards else '<p class="no-data">No LinkedIn posts generated.</p>'

    def youtube_cards():
        cards = []
        for i, short in enumerate(youtube_shorts):
            yid = f"yt-{i}"
            hook = short.get("hook", "")
            concept = short.get("concept", "")
            full_text = f"HOOK: {hook}\n\nCONCEPT: {concept}"
            escaped_hook = hook.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            escaped_concept = concept.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            escaped_full = full_text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            cards.append(f'''
            <div class="content-card">
              <div class="card-meta">
                <span class="platform-tag youtube-tag">YouTube Short</span>
              </div>
              <div class="short-hook">{escaped_hook}</div>
              <div class="short-concept">{escaped_concept}</div>
              <pre id="{yid}" class="content-text hidden">{escaped_full}</pre>
              {copy_button(yid)}
            </div>''')
        return "\n".join(cards) if cards else '<p class="no-data">No YouTube Short ideas generated.</p>'

    def analysis_section(platform, label):
        text = analysis.get(platform, "")
        if not text:
            return f'<div class="analysis-text no-data">No analysis data for {label}.</div>'
        escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return f'<div class="analysis-text">{escaped}</div>'

    def top_post_cards(platform):
        posts = top_posts.get(platform, [])
        if not posts:
            return '<p class="no-data">No posts available.</p>'
        cards = []
        for p in posts:
            text = (p.get("text", "")[:200] + "…") if len(p.get("text", "")) > 200 else p.get("text", "")
            text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            score = p.get("_score", 0)
            date = p.get("publish_date", "")[:10]
            handle = p.get("creator_handle", "")
            url = p.get("url", "#")
            cards.append(f'''
            <div class="post-card">
              <div class="post-header">
                <span class="post-handle">@{handle}</span>
                <span class="post-meta">{date} · score: {score:,}</span>
              </div>
              <p class="post-text">{text}</p>
              <a href="{url}" target="_blank" class="post-link">View post →</a>
            </div>''')
        return "\n".join(cards)

    failures_html = ""
    if failures:
        failures_html = f'<div class="failure-bar">⚠ Platforms with no data: {", ".join(failures)}</div>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Content Intelligence Report — {timeframe}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

  :root {{
    --bg: #0d0d0d;
    --surface: #161616;
    --surface2: #1e1e1e;
    --border: #2a2a2a;
    --text: #e8e8e8;
    --text-muted: #888;
    --accent: #7c6af7;
    --accent-dim: #7c6af720;
    --twitter: #1d9bf0;
    --youtube: #ff0000;
    --linkedin: #0a66c2;
    --success: #22c55e;
    --danger: #ef4444;
    --mono: 'SF Mono', 'Fira Code', 'Consolas', monospace;
    --sans: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  }}

  body {{
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    font-size: 15px;
    line-height: 1.6;
    min-height: 100vh;
  }}

  /* ── Header ── */
  .header {{
    background: linear-gradient(135deg, #13111c 0%, #0d0d0d 100%);
    border-bottom: 1px solid var(--border);
    padding: 40px 0 32px;
  }}
  .header-inner {{
    max-width: 900px;
    margin: 0 auto;
    padding: 0 24px;
  }}
  .header-label {{
    font-family: var(--mono);
    font-size: 11px;
    color: var(--accent);
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 10px;
  }}
  h1 {{
    font-size: 28px;
    font-weight: 700;
    color: #fff;
    margin-bottom: 6px;
  }}
  .header-meta {{
    font-size: 13px;
    color: var(--text-muted);
    font-family: var(--mono);
  }}

  /* ── Container ── */
  .container {{
    max-width: 900px;
    margin: 0 auto;
    padding: 0 24px 60px;
  }}

  /* ── Summary Bar ── */
  .summary-bar {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    padding: 20px 0;
    border-bottom: 1px solid var(--border);
    margin-bottom: 32px;
  }}
  .stat {{
    font-family: var(--mono);
    font-size: 12px;
    color: var(--text-muted);
  }}
  .stat strong {{
    color: var(--text);
    font-size: 16px;
    display: block;
  }}
  .badge {{
    font-family: var(--mono);
    font-size: 11px;
    padding: 3px 10px;
    border-radius: 20px;
    white-space: nowrap;
  }}
  .failure-bar {{
    background: #ef444420;
    color: #ef4444;
    border: 1px solid #ef444440;
    border-radius: 8px;
    padding: 10px 16px;
    font-size: 13px;
    margin-bottom: 24px;
    font-family: var(--mono);
  }}

  /* ── Section Heading ── */
  .section {{ margin-bottom: 40px; }}
  .section-title {{
    font-size: 13px;
    font-family: var(--mono);
    color: var(--accent);
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-bottom: 20px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--border);
  }}

  /* ── Tabs ── */
  .tabs {{ display: flex; gap: 4px; margin-bottom: 20px; }}
  .tab-btn {{
    background: var(--surface);
    border: 1px solid var(--border);
    color: var(--text-muted);
    font-family: var(--mono);
    font-size: 12px;
    padding: 7px 16px;
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.15s;
  }}
  .tab-btn:hover {{ color: var(--text); border-color: #444; }}
  .tab-btn.active {{
    background: var(--accent-dim);
    color: var(--accent);
    border-color: var(--accent);
  }}
  .tab-panel {{ display: none; }}
  .tab-panel.active {{ display: block; }}

  /* ── Analysis Text ── */
  .analysis-text {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 18px 20px;
    color: var(--text);
    font-size: 14px;
    line-height: 1.7;
    margin-bottom: 20px;
  }}

  /* ── Post Cards ── */
  .post-card {{
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px 18px;
    margin-bottom: 12px;
  }}
  .post-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }}
  .post-handle {{ font-family: var(--mono); font-size: 12px; color: var(--accent); }}
  .post-meta {{ font-family: var(--mono); font-size: 11px; color: var(--text-muted); }}
  .post-text {{ font-size: 13px; color: var(--text); margin-bottom: 10px; line-height: 1.6; }}
  .post-link {{ font-family: var(--mono); font-size: 11px; color: var(--accent); text-decoration: none; }}
  .post-link:hover {{ text-decoration: underline; }}

  /* ── Content Cards ── */
  .content-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 16px;
    position: relative;
  }}
  .card-meta {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
  }}
  .platform-tag {{
    font-family: var(--mono);
    font-size: 10px;
    padding: 2px 10px;
    border-radius: 20px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }}
  .twitter-tag {{ background: #1d9bf020; color: #1d9bf0; border: 1px solid #1d9bf040; }}
  .linkedin-tag {{ background: #0a66c220; color: #0a66c2; border: 1px solid #0a66c240; }}
  .youtube-tag {{ background: #ff000020; color: #ff6060; border: 1px solid #ff000040; }}
  .char-count {{ font-family: var(--mono); font-size: 11px; color: var(--text-muted); }}

  .content-text {{
    font-family: var(--sans);
    font-size: 14px;
    line-height: 1.7;
    color: var(--text);
    white-space: pre-wrap;
    word-wrap: break-word;
    background: none;
    border: none;
    padding: 0;
    margin-bottom: 14px;
  }}
  .content-text.hidden {{ display: none; }}

  .short-hook {{
    font-size: 15px;
    font-weight: 600;
    color: #fff;
    margin-bottom: 8px;
  }}
  .short-concept {{
    font-size: 13px;
    color: var(--text-muted);
    margin-bottom: 14px;
    line-height: 1.6;
  }}

  /* ── Copy Button ── */
  .copy-btn {{
    background: var(--surface2);
    border: 1px solid var(--border);
    color: var(--text-muted);
    font-family: var(--mono);
    font-size: 11px;
    padding: 5px 14px;
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.15s;
  }}
  .copy-btn:hover {{ border-color: var(--accent); color: var(--accent); }}
  .copy-btn.copied {{
    background: var(--success);
    color: #000;
    border-color: var(--success);
  }}

  /* ── Footer ── */
  .footer {{
    border-top: 1px solid var(--border);
    padding: 24px 0 0;
    margin-top: 40px;
    font-family: var(--mono);
    font-size: 11px;
    color: var(--text-muted);
  }}
  .footer-row {{ margin-bottom: 6px; }}

  /* ── Misc ── */
  .no-data {{ color: var(--text-muted); font-size: 13px; font-style: italic; padding: 8px 0; }}
  .divider {{ border: none; border-top: 1px solid var(--border); margin: 32px 0; }}
</style>
</head>
<body>

<div class="header">
  <div class="header-inner">
    <div class="header-label">Content Intelligence Report</div>
    <h1>{timeframe.title()}</h1>
    <div class="header-meta">Generated {run_date} · {active_platforms}/3 platforms active</div>
  </div>
</div>

<div class="container">

  <!-- Summary Bar -->
  <div class="summary-bar">
    <div class="stat"><strong>{total_posts}</strong>posts scraped</div>
    {platform_badge("twitter")}
    {platform_badge("youtube")}
    {platform_badge("linkedin")}
  </div>

  {failures_html}

  <!-- Analysis -->
  <div class="section">
    <div class="section-title">What's Working &amp; Why</div>
    <div class="tabs">
      <button class="tab-btn active" onclick="switchTab('twitter')">Twitter/X</button>
      <button class="tab-btn" onclick="switchTab('youtube')">YouTube</button>
      <button class="tab-btn" onclick="switchTab('linkedin')">LinkedIn</button>
    </div>

    <div id="tab-twitter" class="tab-panel active">
      {analysis_section("twitter", "Twitter/X")}
      <div class="section-title" style="font-size:11px;margin-top:16px">Top Posts</div>
      {top_post_cards("twitter")}
    </div>

    <div id="tab-youtube" class="tab-panel">
      {analysis_section("youtube", "YouTube")}
      <div class="section-title" style="font-size:11px;margin-top:16px">Top Posts</div>
      {top_post_cards("youtube")}
    </div>

    <div id="tab-linkedin" class="tab-panel">
      {analysis_section("linkedin", "LinkedIn")}
      <div class="section-title" style="font-size:11px;margin-top:16px">Top Posts</div>
      {top_post_cards("linkedin")}
    </div>
  </div>

  <hr class="divider">

  <!-- Generated Content -->
  <div class="section">
    <div class="section-title">3 Tweets — Ready to Post</div>
    {tweet_cards()}
  </div>

  <div class="section">
    <div class="section-title">3 LinkedIn Posts — Ready to Copy/Paste</div>
    {linkedin_cards()}
  </div>

  <div class="section">
    <div class="section-title">3 YouTube Short Ideas</div>
    {youtube_cards()}
  </div>

  <!-- Footer -->
  <div class="footer">
    <div class="footer-row">Scrapers used: {" · ".join(f"{k}: {v.get('actor','?')}" for k, v in platforms.items())}</div>
    {"<div class='footer-row'>Fallbacks triggered: " + ", ".join(failures) + "</div>" if failures else ""}
  </div>

</div>

<script>
  function switchTab(platform) {{
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.getElementById('tab-' + platform).classList.add('active');
    event.target.classList.add('active');
  }}

  function copyText(id) {{
    const el = document.getElementById(id);
    const text = el.textContent;
    const btn = el.parentElement.querySelector('.copy-btn');

    function markCopied() {{
      btn.textContent = 'Copied!';
      btn.classList.add('copied');
      setTimeout(() => {{
        btn.textContent = 'Copy';
        btn.classList.remove('copied');
      }}, 2000);
    }}

    if (navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(text).then(markCopied).catch(() => fallbackCopy(text, markCopied));
    }} else {{
      fallbackCopy(text, markCopied);
    }}
  }}

  function fallbackCopy(text, callback) {{
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try {{ document.execCommand('copy'); callback(); }} catch(e) {{ alert('Copy failed. Please select and copy manually.'); }}
    document.body.removeChild(ta);
  }}
</script>

</body>
</html>"""
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
pytest tests/test_renderer.py -v
```

Expected: All 8 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add renderer.py tests/test_renderer.py
git commit -m "feat: HTML renderer with tabs, copy buttons, and dark theme"
```

---

## Task 7: `scrape.py`

**Files:**
- Create: `scrape.py`
- Create: `tests/test_scrape.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_scrape.py`:

```python
import json
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path


def test_startup_validation_missing_env(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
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
    mock_run = MagicMock()
    mock_run.get.return_value = {"status": "SUCCEEDED"}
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
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
pytest tests/test_scrape.py -v
```

Expected: `ModuleNotFoundError: No module named 'scrape'`

- [ ] **Step 3: Implement `scrape.py`**

```python
#!/usr/bin/env python3
"""Phase 1: Scrape creator posts via Apify and cache to data/."""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from apify_client import ApifyClient
from dotenv import load_dotenv

from creators import parse_creators_md
from normalize import normalize_post
from timeframe import parse_timeframe


# ── Actor configuration ──────────────────────────────────────────────────────

ACTORS = {
    "twitter": {
        "primary": "apidojo/tweet-scraper",
        "fallback": "quacker/twitter-scraper",
    },
    "youtube": {
        "primary": "streamers/youtube-scraper",
        "fallback": "bernardo/youtube-scraper",
    },
    "linkedin": {
        "primary": "supreme_coder/linkedin-post",
        "fallback": "curious_coder/linkedin-posts-scraper",
    },
}


def validate_startup():
    """Validate required files and env vars exist. Exits 1 on failure."""
    load_dotenv()
    if not os.getenv("APIFY_API_KEY"):
        print("Error: APIFY_API_KEY not found in .env", file=sys.stderr)
        sys.exit(1)
    if not Path("creators.md").exists():
        print("Error: creators.md not found", file=sys.stderr)
        sys.exit(1)


def filter_by_cutoff(posts: list[dict], cutoff: datetime) -> list[dict]:
    """Keep only posts published on or after cutoff."""
    result = []
    for p in posts:
        date_str = p.get("publish_date", "")
        if not date_str:
            continue
        try:
            # Handle both 'Z' and '+00:00' suffixes
            date_str_clean = date_str.replace("Z", "+00:00")
            pub = datetime.fromisoformat(date_str_clean)
            if pub.tzinfo is None:
                pub = pub.replace(tzinfo=timezone.utc)
            if pub >= cutoff:
                result.append(p)
        except ValueError:
            continue
    return result


def run_actor_with_fallback(
    client: ApifyClient,
    primary_actor: str,
    fallback_actor: str,
    actor_input: dict,
    platform: str,
    creators: list[dict],
) -> tuple[list[dict], str | None]:
    """Run primary actor; fall back to fallback_actor on failure/empty result.

    Returns (posts, actor_id_used). actor_id_used is None if both actors failed.
    """
    def run_actor(actor_id: str) -> list[dict]:
        print(f"  Running {actor_id}...", flush=True)
        try:
            run = client.actor(actor_id).call(run_input=actor_input)
            if not run:
                return []
            items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
            if not items:
                print(f"  {actor_id}: returned 0 items")
                return []
            # Normalize — map each item to the nearest creator handle
            posts = []
            for item in items:
                # Best-effort handle matching from URL or author field
                handle = _guess_handle(item, creators, platform)
                posts.append(normalize_post(item, platform, handle))
            print(f"  {actor_id}: {len(posts)} posts fetched")
            return posts
        except Exception as e:
            print(f"  {actor_id} failed: {e}")
            return []

    posts = run_actor(primary_actor)
    if posts:
        return posts, primary_actor

    print(f"  Primary failed, trying fallback: {fallback_actor}")
    posts = run_actor(fallback_actor)
    if posts:
        return posts, fallback_actor

    return [], None


def _guess_handle(item: dict, creators: list[dict], platform: str) -> str:
    """Best-effort extraction of creator handle from raw item."""
    url = item.get("url", item.get("postUrl", ""))
    for creator in creators:
        if creator["url"] in url or creator["handle"].lower() in url.lower():
            return creator["handle"]
    # Fallback: extract from URL path
    if url:
        return url.rstrip("/").split("/")[-1]
    return "unknown"


def build_actor_input(platform: str, creators: list[dict]) -> dict:
    """Build the Apify actor input dict for a given platform."""
    urls = [c["url"] for c in creators]
    if platform == "twitter":
        return {"startUrls": urls, "maxTweets": 20, "addUserInfo": True}
    if platform == "youtube":
        return {"startUrls": urls, "maxResults": 10, "type": "channel"}
    if platform == "linkedin":
        return {"profileUrls": urls, "maxPosts": 10}
    return {"startUrls": urls}


def scrape(timeframe_str: str):
    validate_startup()
    load_dotenv()

    cutoff, slug = parse_timeframe(timeframe_str)
    today = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d")
    data_dir = Path(f"data/{today}_{slug}")
    os.makedirs(data_dir, exist_ok=True)

    creators_data = parse_creators_md("creators.md")
    client = ApifyClient(os.getenv("APIFY_API_KEY"))

    meta = {
        "timeframe": timeframe_str,
        "slug": slug,
        "run_date": today,
        "cutoff": cutoff.isoformat(),
        "platforms": {},
    }

    platform_map = {
        "twitter": creators_data.get("twitter", []),
        "youtube": creators_data.get("youtube", []),
        "linkedin": creators_data.get("linkedin", []),
    }

    for platform, creators in platform_map.items():
        print(f"\n[{platform.upper()}] Scraping {len(creators)} creators...")
        if not creators:
            print(f"  No creators listed for {platform}, skipping.")
            meta["platforms"][platform] = {"status": "skipped", "post_count": 0}
            continue

        actor_cfg = ACTORS[platform]
        actor_input = build_actor_input(platform, creators)

        posts, actor_used = run_actor_with_fallback(
            client=client,
            primary_actor=actor_cfg["primary"],
            fallback_actor=actor_cfg["fallback"],
            actor_input=actor_input,
            platform=platform,
            creators=creators,
        )

        if actor_used is None:
            # Both primary and fallback failed
            print(f"  ✗ All scrapers failed for {platform}. No data.")
            meta["platforms"][platform] = {
                "status": "failed",
                "post_count": 0,
                "actor": actor_cfg["primary"],
                "fallback": actor_cfg["fallback"],
            }
            continue

        posts = filter_by_cutoff(posts, cutoff)
        print(f"  {len(posts)} posts within timeframe after filtering")

        out_path = data_dir / f"{platform}.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(posts, f, indent=2, ensure_ascii=False)

        used_fallback = actor_used != actor_cfg["primary"]
        meta["platforms"][platform] = {
            "status": "ok" if posts else "empty",
            "post_count": len(posts),
            "actor": actor_used,
            **({"fallback_triggered": True, "primary": actor_cfg["primary"]} if used_fallback else {}),
        }

    with open(data_dir / "meta.json", "w") as f:
        json.dump(meta, f, indent=2)

    print(f"\n✓ Scraping complete. Data saved to {data_dir}/")
    return data_dir


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Scrape creator posts via Apify.")
    parser.add_argument("timeframe", nargs="?", help='e.g. "last 7 days"')
    args = parser.parse_args()

    timeframe = args.timeframe
    if not timeframe:
        timeframe = input("Enter timeframe (e.g. 'last 7 days'): ").strip()

    scrape(timeframe)
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
pytest tests/test_scrape.py -v
```

Expected: All 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add scrape.py tests/test_scrape.py
git commit -m "feat: scrape.py — Apify scraping with fallback and date filtering"
```

---

## Task 8: `analyze.py`

**Files:**
- Create: `analyze.py`
- Create: `tests/test_analyze.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_analyze.py`:

```python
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
    # Original text is 520 chars; truncated version should be ≤ 500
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
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
pytest tests/test_analyze.py -v
```

Expected: `ModuleNotFoundError: No module named 'analyze'`

- [ ] **Step 3: Implement `analyze.py`**

```python
#!/usr/bin/env python3
"""Phase 2: Load cached data, call claude -p, render HTML report."""

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from scoring import top_posts
from renderer import render_html
from timeframe import parse_timeframe, normalize_slug


def validate_startup():
    """Validate required files exist. Exits 1 on failure."""
    if not Path("context.md").exists():
        print("Error: context.md not found", file=sys.stderr)
        sys.exit(1)
    if not Path("creators.md").exists():
        print("Error: creators.md not found", file=sys.stderr)
        sys.exit(1)


def find_data_dir(timeframe_str: str, base: Path = Path(".")) -> Path:
    """Find the most recent cached data folder for the given timeframe.

    Raises SystemExit(1) if no matching folder found.
    """
    slug = normalize_slug(timeframe_str)
    data_root = base / "data"
    if not data_root.exists():
        print(f"Error: data/ directory not found. Run scrape.py first.", file=sys.stderr)
        sys.exit(1)

    matches = sorted(
        [d for d in data_root.iterdir() if d.is_dir() and d.name.endswith(f"_{slug}")],
        key=lambda d: d.name,
        reverse=True,
    )
    if not matches:
        print(f"No cached data for timeframe: '{timeframe_str}'. Run scrape.py first.",
              file=sys.stderr)
        sys.exit(1)
    return matches[0]


def load_platform_posts(data_dir: Path) -> dict[str, list[dict]]:
    """Load JSON post files from data dir. Warns and skips missing platforms."""
    result = {}
    for platform in ["twitter", "youtube", "linkedin"]:
        path = data_dir / f"{platform}.json"
        if not path.exists():
            print(f"Warning: no data for {platform}, skipping.")
            result[platform] = []
        else:
            with open(path, encoding="utf-8") as f:
                result[platform] = json.load(f)
    return result


def build_prompt(context: str, top: dict[str, list[dict]]) -> str:
    """Build the structured prompt for claude -p."""

    def format_posts(posts: list[dict]) -> str:
        if not posts:
            return "  (no posts available)\n"
        lines = []
        for p in posts:
            text = p.get("text", "")[:500]  # truncate to 500 chars
            score = p.get("_score", 0)
            date = p.get("publish_date", "")[:10]
            handle = p.get("creator_handle", "")
            lines.append(
                f"  - @{handle} [{date}] score={score:,}\n"
                f"    {text}\n"
            )
        return "\n".join(lines)

    twitter_section = format_posts(top.get("twitter", []))
    youtube_section = format_posts(top.get("youtube", []))
    linkedin_section = format_posts(top.get("linkedin", []))

    if len(context) > 3000:
        print(f"Warning: context.md is {len(context)} chars (> 3000). "
              "Consider trimming for faster Claude responses.")

    return f"""CONTEXT:
{context}

---

TASK: Analyze the top-performing posts below and generate content ideas for Shabbir Noor (brand: Shab Noor | AI for Operators).

TOP POSTS:

TWITTER/X:
{twitter_section}

YOUTUBE:
{youtube_section}

LINKEDIN:
{linkedin_section}

---

DELIVER:
1. For each platform: 2-3 sentences on what is working and WHY (the specific mechanism behind the engagement — not just "good content").
2. 3 tweet ideas: ready to post, under 280 characters each, written in Shabbir's voice (practitioner-first, no hedging, direct).
3. 3 LinkedIn posts: ready to copy/paste, matching his 5-pillar format (Implementation Showcase / Founder Pain Point / Coaching Win / Contrarian Take / Case Study).
4. 3 YouTube Short ideas: each with a hook (the opening line) and a concept (one sentence on what the video shows).

Ground every idea in patterns you observed in the scraped data. No generic AI takes.

OUTPUT FORMAT: Return ONLY valid JSON with this exact structure, no markdown fences, no explanation:
{{
  "analysis": {{
    "twitter": "...",
    "youtube": "...",
    "linkedin": "..."
  }},
  "tweets": ["...", "...", "..."],
  "linkedin_posts": ["...", "...", "..."],
  "youtube_shorts": [
    {{"hook": "...", "concept": "..."}},
    {{"hook": "...", "concept": "..."}},
    {{"hook": "...", "concept": "..."}}
  ]
}}"""


def parse_claude_output(output: str) -> dict | None:
    """Parse JSON from Claude's output. Tries direct parse, then boundary extraction."""
    # Direct parse
    try:
        return json.loads(output.strip())
    except json.JSONDecodeError:
        pass

    # Boundary extraction: find first { ... last }
    start = output.find("{")
    end = output.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(output[start:end + 1])
        except json.JSONDecodeError:
            pass

    return None


def call_claude(prompt: str) -> dict:
    """Call claude -p with the prompt. Returns parsed JSON dict."""
    # Check claude is available
    try:
        subprocess.run(["claude", "--version"], capture_output=True, check=True, timeout=10)
    except (FileNotFoundError, subprocess.CalledProcessError):
        print("Error: claude CLI not found. Is Claude Code installed?", file=sys.stderr)
        sys.exit(1)

    print("Calling claude -p...", flush=True)
    try:
        result = subprocess.run(
            ["claude", "-p", prompt],
            capture_output=True, text=True, timeout=120
        )
    except subprocess.TimeoutExpired:
        print("Error: claude CLI timed out after 120 seconds.", file=sys.stderr)
        sys.exit(1)

    if result.returncode != 0:
        print(f"Claude CLI failed (exit {result.returncode}):\n{result.stderr}", file=sys.stderr)
        sys.exit(1)

    output = result.stdout

    # First parse attempt
    parsed = parse_claude_output(output)
    if parsed:
        return parsed

    # Retry with explicit JSON instruction
    print("Claude returned non-JSON. Retrying with explicit instruction...", flush=True)
    retry_prompt = prompt + "\n\nReturn ONLY valid JSON, no markdown, no explanation."
    try:
        result2 = subprocess.run(
            ["claude", "-p", retry_prompt],
            capture_output=True, text=True, timeout=120
        )
    except subprocess.TimeoutExpired:
        print("Error: claude CLI timed out on retry.", file=sys.stderr)
        sys.exit(1)

    parsed2 = parse_claude_output(result2.stdout)
    if parsed2:
        return parsed2

    print("Error: Claude did not return valid JSON after retry.", file=sys.stderr)
    print("Raw output:\n", result2.stdout, file=sys.stderr)
    sys.exit(1)


def analyze(timeframe_str: str):
    validate_startup()

    data_dir = find_data_dir(timeframe_str)
    print(f"Using cached data from: {data_dir}")

    with open("context.md", encoding="utf-8") as f:
        context = f.read()

    meta_path = data_dir / "meta.json"
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)

    all_posts = load_platform_posts(data_dir)

    # Score and select top posts per platform
    all_flat = []
    for posts in all_posts.values():
        all_flat.extend(posts)

    from scoring import score_post
    top = {}
    for platform in ["twitter", "youtube", "linkedin"]:
        scored = top_posts(all_flat, platform, n=5)
        for p in scored:
            p["_score"] = score_post(p)
        top[platform] = scored

    meta["top_posts"] = top
    meta["run_date"] = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d")

    prompt = build_prompt(context, top)
    claude_json = call_claude(prompt)

    os.makedirs("output", exist_ok=True)
    slug = normalize_slug(timeframe_str)

    # Save raw Claude JSON for debugging
    json_out = Path(f"output/{slug}-social-media-posts.json")
    with open(json_out, "w", encoding="utf-8") as f:
        json.dump(claude_json, f, indent=2, ensure_ascii=False)
    print(f"Claude JSON saved to {json_out}")

    # Render HTML
    html = render_html(claude_json, meta)
    html_out = Path(f"output/{slug}-social-media-posts.html")
    with open(html_out, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\n✓ Report saved to {html_out}")
    print(f"  Open in browser: open {html_out}")
    return html_out


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Analyze cached data and generate content ideas.")
    parser.add_argument("timeframe", nargs="?", help='e.g. "last 7 days"')
    args = parser.parse_args()

    timeframe = args.timeframe
    if not timeframe:
        timeframe = input("Enter timeframe (e.g. 'last 7 days'): ").strip()

    analyze(timeframe)
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
pytest tests/test_analyze.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add analyze.py tests/test_analyze.py
git commit -m "feat: analyze.py — prompt building, claude -p call, HTML output"
```

---

## Task 9: `run.py` Entry Point

**Files:**
- Create: `run.py`

- [ ] **Step 1: Implement `run.py`**

```python
#!/usr/bin/env python3
"""Entry point: chains scrape.py → analyze.py."""

import subprocess
import sys


def get_timeframe() -> str:
    if len(sys.argv) > 1:
        return " ".join(sys.argv[1:])
    return input("Enter timeframe (e.g. 'last 7 days'): ").strip()


def main():
    timeframe = get_timeframe()

    print(f"=== Social Media Pipeline — '{timeframe}' ===\n")

    # Phase 1: Scrape
    print("── Phase 1: Scraping ──")
    result = subprocess.run(
        [sys.executable, "scrape.py", timeframe],
        text=True
    )
    if result.returncode != 0:
        print(f"\nScraping failed (exit {result.returncode}). Aborting.", file=sys.stderr)
        sys.exit(1)

    # Phase 2: Analyze
    print("\n── Phase 2: Analysis & Generation ──")
    result = subprocess.run(
        [sys.executable, "analyze.py", timeframe],
        text=True
    )
    if result.returncode != 0:
        print(f"\nAnalysis failed (exit {result.returncode}).", file=sys.stderr)
        sys.exit(result.returncode)

    print("\n=== Pipeline complete ===")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify all tests still pass**

```bash
pytest tests/ -v
```

Expected: All tests PASS. No regressions.

- [ ] **Step 3: Smoke test entry point help**

```bash
python run.py --help 2>&1 || python run.py -h 2>&1 || echo "No help flag — expected"
```

Expected: Script loads without errors.

- [ ] **Step 4: Commit**

```bash
git add run.py
git commit -m "feat: run.py entry point — chains scrape → analyze"
```

---

## Task 10: Full Test Suite + README

**Files:**
- Modify: none (just verify)
- Create: `README.md` (minimal, for usage)

- [ ] **Step 1: Run full test suite**

```bash
pytest tests/ -v --tb=short
```

Expected: All tests PASS. Record count.

- [ ] **Step 2: Create minimal `README.md`**

```markdown
# Social Media Content Pipeline

Scrapes creator posts via Apify, analyzes with Claude, generates HTML report.

## Setup

```bash
pip install -r requirements.txt
# Add APIFY_API_KEY to .env
```

## Usage

```bash
python run.py "last 7 days"
python run.py              # interactive prompt
```

## Phase-by-phase

```bash
python scrape.py "last 7 days"    # scrape only
python analyze.py "last 7 days"   # re-analyze from cache
```

## Output

`output/last-7-days-social-media-posts.html` — open in any browser.
```

- [ ] **Step 3: Final commit**

```bash
git add README.md
git commit -m "docs: usage README"
```

---

## Quick Reference

```bash
# Run everything
python run.py "last 7 days"

# Re-run analysis only (no re-scrape)
python analyze.py "last 7 days"

# Run tests
pytest tests/ -v

# Check output
open output/last-7-days-social-media-posts.html
```
