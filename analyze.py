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
