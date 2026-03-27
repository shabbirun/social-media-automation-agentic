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
