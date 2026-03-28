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
        "primary": "gentle_cloud/twitter-tweets-scraper",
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
    # Use explicit cwd-relative path so tests can monkeypatch chdir to an isolated dir.
    # load_dotenv() with no args uses frame-based __file__ traversal, which would find
    # the project .env even when running from a tmp directory.
    load_dotenv(dotenv_path=Path(".env"))
    if not os.getenv("APIFY_API_KEY"):
        print("Error: APIFY_API_KEY not found in .env", file=sys.stderr)
        sys.exit(1)
    if not Path("creators.md").exists():
        print("Error: creators.md not found", file=sys.stderr)
        sys.exit(1)


_TWITTER_DATE_FMT = "%a %b %d %H:%M:%S %z %Y"  # "Mon Mar 23 05:04:33 +0000 2026"


def filter_by_cutoff(posts: list[dict], cutoff: datetime) -> list[dict]:
    """Keep only posts published on or after cutoff."""
    result = []
    for p in posts:
        date_str = p.get("publish_date", "")
        if not date_str:
            continue
        pub = None
        # Try ISO 8601 first (YouTube, LinkedIn, some Twitter actors)
        try:
            date_str_clean = date_str.replace("Z", "+00:00")
            pub = datetime.fromisoformat(date_str_clean)
        except ValueError:
            pass
        # Try Twitter's classic date format: "Mon Mar 23 05:04:33 +0000 2026"
        if pub is None:
            try:
                pub = datetime.strptime(date_str, _TWITTER_DATE_FMT)
            except ValueError:
                pass
        if pub is None:
            continue
        if pub.tzinfo is None:
            pub = pub.replace(tzinfo=timezone.utc)
        if pub >= cutoff:
            result.append(p)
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


def build_actor_input(platform: str, creators: list[dict], cutoff: datetime | None = None) -> dict:
    """Build the Apify actor input dict for a given platform."""
    urls = [c["url"] for c in creators]
    if platform == "twitter":
        inp = {
            "start_urls": [{"url": u} for u in urls],
            "result_count": "20",
        }
        if cutoff:
            inp["since_date"] = cutoff.strftime("%Y-%m-%d")
        return inp
    if platform == "youtube":
        return {"startUrls": [{"url": u} for u in urls], "maxResults": 10}
    if platform == "linkedin":
        return {"urls": urls, "limitPerSource": 10}
    return {"startUrls": [{"url": u} for u in urls]}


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
        actor_input = build_actor_input(platform, creators, cutoff=cutoff)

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
            print(f"  All scrapers failed for {platform}. No data.")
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

    print(f"\nScraping complete. Data saved to {data_dir}/")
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
