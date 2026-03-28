# Field mappings: normalized_field -> {platform: raw_field}
FIELD_MAPS = {
    "post_id":      {"twitter": "id",           "youtube": "id",          "linkedin": "urn"},
    "text":         {"twitter": "full_text",     "youtube": "title",       "linkedin": "text"},
    "url":          {"twitter": "url",           "youtube": "url",         "linkedin": "url"},
    "publish_date": {"twitter": "created_at",    "youtube": "date",        "linkedin": "postedAtISO"},
    "likes":        {"twitter": "favorite_count","youtube": "likes",       "linkedin": "numLikes"},
    "comments":     {"twitter": "reply_count",   "youtube": "commentsCount","linkedin": "numComments"},
    "retweets":     {"twitter": "retweet_count", "youtube": None,          "linkedin": None},
    "shares":       {"twitter": None,            "youtube": None,          "linkedin": "numShares"},
    "views":        {"twitter": "views_count",   "youtube": "viewCount",   "linkedin": None},
}

# Twitter field fallbacks: gentle_cloud and other actors may use different names.
# Each list is tried in order; first non-None value wins.
_TWITTER_FIELD_TRIES: dict[str, list[str]] = {
    "post_id":      ["id_str", "id", "tweetId"],
    "text":         ["full_text", "text"],
    "url":          ["url", "tweetUrl"],
    "publish_date": ["created_at", "createdAt"],
    "likes":        ["favorite_count", "likeCount", "like_count", "likes"],
    "comments":     ["reply_count", "replyCount", "replies"],
    "retweets":     ["retweet_count", "retweetCount", "retweets"],
    "views":        ["views_count", "views", "viewCount", "view_count"],
}


def normalize_post(raw: dict, platform: str, creator_handle: str) -> dict:
    """Map raw Apify actor output to the normalized post schema."""
    def get(field: str):
        if platform == "twitter":
            for key in _TWITTER_FIELD_TRIES.get(field, []):
                value = raw.get(key)
                if value is not None:
                    return value
            return None
        raw_key = FIELD_MAPS[field].get(platform)
        if raw_key is None:
            return None
        return raw.get(raw_key)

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
