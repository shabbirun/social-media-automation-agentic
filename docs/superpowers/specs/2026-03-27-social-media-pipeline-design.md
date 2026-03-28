# Design: Social Media Scraping & Content Pipeline

**Date:** 2026-03-27
**Author:** Shabbir Noor
**Status:** Approved

---

## Overview

A two-phase Python pipeline that scrapes recent posts from tracked creators across Twitter/X, YouTube, and LinkedIn using Apify, analyzes engagement patterns via Claude Code (`claude -p`), and renders a polished HTML report with ready-to-post content ideas.

Run on demand with a timeframe argument. Output is a self-contained HTML file.

---

## Goals

- Scrape creator content within a user-specified timeframe (e.g. "last 7 days")
- Identify what's working and why (mechanism-level analysis, not surface-level)
- Generate 3 tweets, 3 LinkedIn posts, 3 YouTube Short ideas grounded in the data
- Render everything as a copy-pasteable HTML report
- Cache raw scraped data so analysis can be re-run without re-scraping

---

## Non-Goals

- Not a scheduled/cron job (run on demand only)
- Not a publishing tool (generates content, does not post it)
- No non-Apify data sources

---

## File Structure

```
agentic-workflow/
├── .env                          # APIFY_API_KEY
├── creators.md                   # handles per platform (source of truth)
├── context.md                    # Shabbir's positioning and voice
├── run.py                        # entry point: chains scrape → analyze
├── scrape.py                     # Phase 1: Apify scraping, saves to data/
├── analyze.py                    # Phase 2: reads cache, calls claude -p, renders HTML
├── data/
│   └── YYYY-MM-DD_<timeframe>/   # one folder per run
│       ├── twitter.json
│       ├── youtube.json
│       ├── linkedin.json
│       └── meta.json             # timeframe, timestamp, scrapers used, failures
└── output/
    └── <timeframe>-social-media-posts.html
```

---

## Entry Points

```bash
# Full pipeline (preferred)
python run.py "last 7 days"
python run.py              # interactive prompt for timeframe

# Individual phases
python scrape.py "last 7 days"
python analyze.py "last 7 days"   # reads from most recent matching cache
```

`run.py` is a thin wrapper (~10 lines) that calls `scrape.py` then `analyze.py`. If `scrape.py` exits with a non-zero code, `run.py` prints the error and exits with code 1 without invoking `analyze.py`.

---

## Phase 1: Scraping (`scrape.py`)

### Apify Actors (Primary + Fallback)

| Platform  | Primary Actor ID                | Fallback Actor ID                        |
|-----------|---------------------------------|------------------------------------------|
| Twitter/X | `apidojo/tweet-scraper`         | `quacker/twitter-scraper`                |
| YouTube   | `streamers/youtube-scraper`     | `bernardo/youtube-scraper`               |
| LinkedIn  | `supreme_coder/linkedin-post`   | `curious_coder/linkedin-posts-scraper`   |

Fallbacks are hardcoded. If a fallback actor ID itself is not found on Apify, log the failure and continue — do not search the Apify Store dynamically.

### Timeframe Parsing & Normalization

Input strings like `"last 7 days"`, `"last 30 days"`, `"last week"`, `"last month"` are parsed to a cutoff `datetime`. Posts with `publish_date < cutoff` are discarded after fetch.

The timeframe string is normalized for use in file/folder names: lowercase, spaces replaced with hyphens.
- `"last 7 days"` → `last-7-days`
- `"last 30 days"` → `last-30-days`
- `"last week"` → `last-week`

Data folder: `data/YYYY-MM-DD_<normalized-timeframe>/` (e.g. `data/2026-03-27_last-7-days/`)
Output file: `output/<normalized-timeframe>-social-media-posts.html` (e.g. `output/last-7-days-social-media-posts.html`)

### `creators.md` Parsing

`creators.md` uses Markdown tables under `## YouTube`, `## X (Twitter)`, and `## LinkedIn` section headers. Each table has `Handle` (display name or @-handle) and `URL` columns. The parser reads each section by header name and extracts **both** columns. Rows with empty, placeholder, or non-URL values are skipped.

- `creator_handle` in the normalized schema is populated from the `Handle` column directly (not parsed from the URL).
- For Twitter actor inputs, the handle is extracted from the URL (last path segment of `https://x.com/<handle>`) to ensure consistency.

Example table format:
```markdown
## X (Twitter)

| Handle | URL |
|--------|-----|
| rowancheung | https://x.com/rowancheung |
| sama | https://x.com/sama |
```

### Per-Platform Actor Inputs

Each actor is called with a minimal input dict. Field names match the actual actor schemas:

**Twitter/X — `apidojo/tweet-scraper` (primary)**
```python
{
    "startUrls": ["https://x.com/rowancheung", ...],  # profile URLs
    "maxTweets": 20,
    "addUserInfo": True
}
```

**YouTube — `streamers/youtube-scraper` (primary)**
```python
{
    "startUrls": ["https://www.youtube.com/@nateherk", ...],
    "maxResults": 10,
    "type": "channel"
}
```

**LinkedIn — `supreme_coder/linkedin-post` (primary)**
```python
{
    "profileUrls": ["https://www.linkedin.com/in/nick-saraev/", ...],
    "maxPosts": 10
}
```

Fallback actors use the same URL inputs with equivalent field names. If a fallback actor's schema differs, the developer should consult the actor's Apify page to verify field names — the primary schemas above are the reference pattern.

### Apify Response Field Mapping

Raw Apify responses are normalized to the common schema. Expected field mappings per actor:

| Normalized Field | `apidojo/tweet-scraper` | `streamers/youtube-scraper` | `supreme_coder/linkedin-post` |
|---|---|---|---|
| `text` | `full_text` or `text` | `title` | `text` |
| `publish_date` | `created_at` | `publishedAt` | `publishedAt` |
| `likes` | `favorite_count` | `likes` | `numLikes` |
| `comments` | `reply_count` | `commentsCount` | `numComments` |
| `retweets` | `retweet_count` | — | — |
| `shares` | — | — | `numShares` |
| `views` | `views` | `viewCount` | — |
| `url` | `url` | `url` | `postUrl` |
| `post_id` | `id` | `id` | `urn` |

If a field is absent in the raw response, default to `0` (numeric) or `""` (string). These mappings are best-effort — verify against actual actor output on first run and adjust if fields differ.

### Normalized Post Schema

Each saved post includes:
```json
{
  "platform": "twitter",
  "creator_handle": "rowancheung",
  "post_id": "...",
  "text": "...",
  "url": "...",
  "likes": 0,
  "comments": 0,
  "retweets": 0,
  "shares": 0,
  "views": 0,
  "publish_date": "2026-03-20T10:00:00Z",
  "raw": {}
}
```

- `retweets` is Twitter-specific. For YouTube and LinkedIn this field is 0.
- `shares` is LinkedIn/YouTube-specific. For Twitter this field is 0.

### Fallback Logic

1. If a primary actor returns 0 results or throws an exception, try the hardcoded fallback actor ID for that platform. Try once only.
2. If the fallback also fails or returns 0 results, mark the platform as `failed` in `meta.json` and log clearly to stdout.
3. Continue pipeline with whatever data is available from other platforms.

### Output

Raw JSON arrays saved to `data/YYYY-MM-DD_<timeframe>/` (one file per platform). `meta.json` records timeframe, run timestamp, actor IDs used, and any failures.

---

## Phase 2: Analysis & Generation (`analyze.py`)

### Pre-Claude Engagement Scoring

Top 5 posts per platform selected by engagement score before calling Claude:

- **Twitter:** `likes + retweets*2 + comments`
- **YouTube:** `views + likes*10 + comments*5`
- **LinkedIn:** `likes + comments*3 + shares*2`

### Claude Invocation

`analyze.py` builds a structured prompt and calls `claude -p` via Python `subprocess` using a **list of arguments** (not `shell=True`) to safely handle special characters in scraped post content:

```python
result = subprocess.run(
    ["claude", "-p", prompt],
    capture_output=True, text=True, timeout=120
)
```

**Subprocess constraints:**
- Timeout: 120 seconds
- On timeout or non-zero exit code: print a clear error message (`"Claude CLI failed: <error>"`) and exit with code 1
- If `claude` is not found on PATH: print `"Error: claude CLI not found. Is Claude Code installed?"` and exit with code 1
- On invalid JSON in output: first attempt to extract a JSON object from the output using a `{...}` boundary scan (find first `{`, last `}`). If extraction also fails, retry once with the same prompt plus `"Return ONLY valid JSON, no markdown, no explanation."` appended. If second attempt also fails to parse, exit with code 1 and print the raw output for debugging.

**Prompt length:** Each post's `text` field is truncated to 500 characters before inclusion in the prompt to keep the payload manageable.

### Prompt Structure

```
CONTEXT: [full contents of context.md]

TASK: Analyze the top-performing posts below and generate content ideas for Shabbir Noor
      (brand: Shab Noor | AI for Operators).

TOP POSTS:
[Twitter top 5 — text, engagement numbers, date]
[YouTube top 5 — title, views/likes/comments, date]
[LinkedIn top 5 — text, engagement numbers, date]

DELIVER:
1. Per platform: 2–3 sentences on what's working and WHY (the mechanism behind engagement)
2. 3 tweet ideas (ready to post, under 280 chars, match Shabbir's voice)
3. 3 LinkedIn posts (ready to copy/paste, match his 5-pillar format)
4. 3 YouTube Short ideas (hook + 1-sentence concept each)

Ground everything in the scraped data. No generic AI takes.

OUTPUT FORMAT: valid JSON:
{
  "analysis": {
    "twitter": "...",
    "youtube": "...",
    "linkedin": "..."
  },
  "tweets": ["...", "...", "..."],
  "linkedin_posts": ["...", "...", "..."],
  "youtube_shorts": [
    {"hook": "...", "concept": "..."},
    ...
  ]
}
```

### Partial Data Handling

`analyze.py` checks file existence for each platform JSON before building the prompt. Missing platform files (due to scraper failures) are excluded from the prompt silently, with a warning printed to stdout: `"Warning: no data for <platform>, skipping."` The HTML renderer shows a "No data available" card for any platform absent from Claude's response.

**Prompt length:** `context.md` is included in full. If it exceeds 3000 characters, print a warning but do not truncate — the user controls that file. Each post's `text` field is truncated to 500 characters before inclusion.

### Output

Claude's JSON is parsed and passed to the HTML renderer. Also saved to `output/<normalized-timeframe>-social-media-posts.json` for debugging.

---

## Phase 2: HTML Rendering

Single self-contained HTML file — no CDN, no external fonts, works offline.

### Page Layout

```
Header: "Content Intelligence Report — [timeframe]" + run date
Data Summary Bar: posts scraped | creators | platforms | failures (if any)
Analysis Tabs (Twitter / YouTube / LinkedIn):
  - What's working + WHY mechanism
  - Top 5 post cards (text, score, date)
Generated Content:
  - 3 Tweets (card + copy button)
  - 3 LinkedIn Posts (card + copy button)
  - 3 YouTube Short Ideas (hook + concept + copy button)
Footer: scrapers used, fallbacks triggered
```

### Design Principles

- Dark background, clean monospace-accented typography
- One-click copy buttons via Clipboard API (`navigator.clipboard.writeText`), with fallback to `document.execCommand('copy')` for `file://` contexts where the Clipboard API may be blocked
- Platform tabs to avoid information overload
- Fully offline-capable

### File Naming

`output/<timeframe>-social-media-posts.html`
e.g. `output/last-7-days-social-media-posts.html`

---

## Error Handling Summary

| Scenario | Behavior |
|---|---|
| Apify actor fails | Try one alternative, log failure, continue |
| All actors for a platform fail | Mark failed in meta.json, skip in analysis |
| Claude returns invalid JSON | Retry once with explicit JSON-only instruction |
| No posts found in timeframe | Warn user, output HTML with empty state |

---

## Startup Validation

On launch, both `scrape.py` and `analyze.py` validate required files before doing any work:

| File | Required? | On missing |
|---|---|---|
| `.env` with `APIFY_API_KEY` | Yes (scrape only) | Hard error, exit 1 |
| `creators.md` | Yes | Hard error, exit 1 |
| `context.md` | Yes (analyze only) | Hard error, exit 1 |

`analyze.py` also validates that a matching data folder exists for the given timeframe (i.e. a folder whose name ends in `_<normalized-timeframe>`). If multiple matching folders exist, it selects the one with the most recent `YYYY-MM-DD` prefix. If zero matching folders are found, print `"No cached data for timeframe: <timeframe>. Run scrape.py first."` and exit with code 1.

---

## Directory Creation

Both `scrape.py` and `analyze.py` must call `os.makedirs(..., exist_ok=True)` to create `data/<folder>/` and `output/` before writing any files. These directories are not assumed to exist.

---

## Dependencies

- `apify-client` — Apify Python SDK
- `python-dotenv` — load `.env`
- `subprocess` (stdlib) — call `claude -p`
- No other external dependencies

---

## Success Criteria

1. Running `python run.py "last 7 days"` completes without error
2. Raw JSON is saved to `data/`
3. HTML file is saved to `output/` and opens correctly in a browser
4. Each piece of generated content is platform-appropriate and grounded in scraped data
5. Fallback logic triggers and logs clearly when a primary scraper fails
