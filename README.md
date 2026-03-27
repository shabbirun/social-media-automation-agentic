# Social Media Content Pipeline

Scrapes creator posts via Apify, analyzes with Claude, generates HTML report.

## Setup

```
pip install -r requirements.txt
# Add APIFY_API_KEY to .env
```

## Usage

```
python run.py "last 7 days"
python run.py              # interactive prompt
```

## Phase-by-phase

```
python scrape.py "last 7 days"    # scrape only
python analyze.py "last 7 days"   # re-analyze from cache
```

## Output

output/last-7-days-social-media-posts.html — open in any browser.
