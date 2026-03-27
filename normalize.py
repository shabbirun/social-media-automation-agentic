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
