import re


SECTION_MAP = {
    "youtube": ["## youtube"],
    "twitter": ["## x (twitter)", "## twitter"],
    "linkedin": ["## linkedin"],
}


def parse_creators_md(path: str) -> dict[str, list[dict]]:
    """Parse creators.md and return handles + URLs per platform.

    Returns: {"youtube": [...], "twitter": [...], "linkedin": [...]}
    Each item: {"handle": str, "url": str}
    """
    with open(path, encoding="utf-8") as f:
        content = f.read()

    result = {"youtube": [], "twitter": [], "linkedin": []}

    # Split into sections by ## headers
    sections = re.split(r"\n(?=## )", content)

    for section in sections:
        lines = section.strip().splitlines()
        if not lines:
            continue
        header = lines[0].strip().lower()

        platform = None
        for key, aliases in SECTION_MAP.items():
            if header in aliases:
                platform = key
                break
        if platform is None:
            continue

        # Find table rows (skip header and separator lines)
        for line in lines[1:]:
            line = line.strip()
            if not line.startswith("|") or line.startswith("|---") or line.startswith("| ---"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 2:
                continue
            handle = cells[0].strip()
            url = cells[1].strip()
            # Skip separator, empty, or placeholder rows
            if not url.startswith("http"):
                continue
            result[platform].append({"handle": handle, "url": url})

    return result
