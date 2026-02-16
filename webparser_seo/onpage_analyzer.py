"""On-page SEO: metadata, headings, content, images, links, indexability."""

import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

# Stricter, Google-aligned length bounds (titles/descriptions in character count)
TITLE_MIN = 30
TITLE_MAX = 60
META_DESC_MIN = 120
META_DESC_MAX = 160
# Minimum words for "substantial" content (Google tends to favor 300+ for key pages)
THIN_PAGE_WORD_COUNT = 300


def _visible_text(soup: BeautifulSoup) -> str:
    """Get visible text (strip script/style)."""
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text(separator=" ", strip=True)


def _word_count(text: str) -> int:
    return len(re.findall(r"\S+", text))


def analyze_onpage(html: str, page_url: str, page_result: dict) -> dict:
    """
    Analyze one page's HTML and URL. page_result has url, status_code, etc.
    Returns dict with title, meta_description, canonical, h1, headings, word_count,
    images_with_alt, images_without_alt, internal_links, external_links, nofollow_count,
    meta_robots_noindex, meta_robots_nofollow, og_*, thin_content, duplicate_h1, etc.
    """
    out = {
        "url": page_url,
        "status_code": page_result.get("status_code"),
        "title": None,
        "title_length": 0,
        "meta_description": None,
        "meta_description_length": 0,
        "canonical": None,
        "h1_count": 0,
        "h1_texts": [],
        "heading_hierarchy_ok": True,
        "headings": [],
        "word_count": 0,
        "text_ratio": 0.0,
        "images_total": 0,
        "images_with_alt": 0,
        "images_without_alt": 0,
        "internal_links": 0,
        "external_links": 0,
        "nofollow_count": 0,
        "meta_robots_noindex": False,
        "meta_robots_nofollow": False,
        "og_title": None,
        "og_description": None,
        "og_image": None,
        "thin_content": False,
        "anchor_texts": [],
        "indexable": True,
    }

    if not html or not html.strip():
        out["indexable"] = False
        return out

    soup = BeautifulSoup(html, "lxml")
    parsed_base = urlparse(page_url)
    base_scheme_netloc = f"{parsed_base.scheme}://{parsed_base.netloc}"

    # Title
    title_tag = soup.find("title")
    if title_tag and title_tag.string:
        out["title"] = title_tag.string.strip()
        out["title_length"] = len(out["title"])

    # Meta description
    meta_desc = soup.find("meta", attrs={"name": "description", "content": True})
    if meta_desc and meta_desc.get("content"):
        out["meta_description"] = meta_desc["content"].strip()
        out["meta_description_length"] = len(out["meta_description"])

    # Canonical
    canonical = soup.find("link", rel="canonical", href=True)
    if canonical:
        out["canonical"] = urljoin(page_url, canonical["href"]).strip()

    # Headings
    for level in range(1, 7):
        tags = soup.find_all(f"h{level}")
        for t in tags:
            text = t.get_text(strip=True)
            out["headings"].append({"level": level, "text": text})
            if level == 1:
                out["h1_count"] += 1
                out["h1_texts"].append(text)

    # Heading hierarchy: no big gaps (e.g. h1 -> h4)
    levels = [h["level"] for h in out["headings"]]
    prev = 0
    for lev in levels:
        if lev > prev + 1:
            out["heading_hierarchy_ok"] = False
            break
        prev = lev

    # Content
    text = _visible_text(soup)
    out["word_count"] = _word_count(text)
    out["thin_content"] = out["word_count"] < THIN_PAGE_WORD_COUNT
    html_len = len(html)
    out["text_ratio"] = len(text) / html_len if html_len else 0

    # Images
    imgs = soup.find_all("img")
    out["images_total"] = len(imgs)
    for img in imgs:
        alt = img.get("alt")
        if alt is not None and str(alt).strip():
            out["images_with_alt"] += 1
        else:
            out["images_without_alt"] += 1

    # Links
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith("#") or href.startswith("javascript:"):
            continue
        full = urljoin(page_url, href)
        if full.startswith(base_scheme_netloc):
            out["internal_links"] += 1
        else:
            out["external_links"] += 1
        rel = (a.get("rel") or []) if isinstance(a.get("rel"), list) else [a.get("rel")] if a.get("rel") else []
        if "nofollow" in rel:
            out["nofollow_count"] += 1
        anchor = a.get_text(strip=True)
        if anchor:
            out["anchor_texts"].append(anchor)

    # Meta robots
    meta_robots = soup.find("meta", attrs={"name": "robots", "content": True})
    if meta_robots:
        content = meta_robots["content"].lower()
        out["meta_robots_noindex"] = "noindex" in content
        out["meta_robots_nofollow"] = "nofollow" in content

    out["indexable"] = (
        out["status_code"] == 200
        and not out["meta_robots_noindex"]
        and out["title"] is not None
    )
    return out
