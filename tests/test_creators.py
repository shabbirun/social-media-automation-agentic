import pytest
import textwrap
from creators import parse_creators_md


SAMPLE_MD = textwrap.dedent("""
    # Creators I Track

    ## YouTube

    | Handle | URL |
    |--------|-----|
    | nateherk | https://www.youtube.com/@nateherk |
    | Chase-H-AI | https://www.youtube.com/@Chase-H-AI |

    ## X (Twitter)

    | Handle | URL |
    |--------|-----|
    | rowancheung | https://x.com/rowancheung |
    | sama | https://x.com/sama |

    ## LinkedIn

    _Add LinkedIn URLs here as you identify them._

    | Name / Handle | URL |
    |---------------|-----|
    | Nick Saraev | https://www.linkedin.com/in/nick-saraev/ |
""")


def test_parses_youtube(tmp_path):
    f = tmp_path / "creators.md"
    f.write_text(SAMPLE_MD)
    result = parse_creators_md(str(f))
    assert len(result["youtube"]) == 2
    assert result["youtube"][0] == {
        "handle": "nateherk",
        "url": "https://www.youtube.com/@nateherk"
    }


def test_parses_twitter(tmp_path):
    f = tmp_path / "creators.md"
    f.write_text(SAMPLE_MD)
    result = parse_creators_md(str(f))
    assert len(result["twitter"]) == 2
    assert result["twitter"][1] == {
        "handle": "sama",
        "url": "https://x.com/sama"
    }


def test_parses_linkedin(tmp_path):
    f = tmp_path / "creators.md"
    f.write_text(SAMPLE_MD)
    result = parse_creators_md(str(f))
    assert len(result["linkedin"]) == 1
    assert result["linkedin"][0]["url"] == "https://www.linkedin.com/in/nick-saraev/"


def test_skips_placeholder_rows(tmp_path):
    md = textwrap.dedent("""
        ## LinkedIn

        _Add LinkedIn URLs here as you identify them._

        | Name / Handle | URL |
        |---------------|-----|
    """)
    f = tmp_path / "creators.md"
    f.write_text(md)
    result = parse_creators_md(str(f))
    assert result["linkedin"] == []


def test_missing_section_returns_empty(tmp_path):
    f = tmp_path / "creators.md"
    f.write_text("## YouTube\n\n| Handle | URL |\n|---|---|\n| x | https://y.com |\n")
    result = parse_creators_md(str(f))
    assert result["twitter"] == []
    assert result["linkedin"] == []
