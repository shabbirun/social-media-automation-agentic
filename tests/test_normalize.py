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
