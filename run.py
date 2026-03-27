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
