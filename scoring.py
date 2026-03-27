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
