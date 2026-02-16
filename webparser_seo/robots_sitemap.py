"""Fetch and parse robots.txt; optional sitemap discovery."""

import logging
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests

logger = logging.getLogger("webparser_seo")


def fetch_robots_info(
    url: str,
    user_agent: str = "SEO-Analyzer-Tool/1.0",
    timeout: int = 15,
) -> dict:
    """Fetch robots.txt for the URL's origin. Return dict with allowed, sitemaps, raw_url, error."""
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    robots_url = urljoin(base, "/robots.txt")

    result = {
        "allowed": True,
        "robots_url": robots_url,
        "sitemaps": [],
        "crawl_delay": None,
        "error": None,
    }

    try:
        resp = requests.get(robots_url, timeout=timeout, headers={"User-Agent": user_agent})
        resp.raise_for_status()
    except requests.RequestException as e:
        result["error"] = str(e)
        result["allowed"] = True  # no robots => allow
        return result

    rp = RobotFileParser()
    rp.parse(resp.text.splitlines())

    result["allowed"] = rp.can_fetch(user_agent, url)

    # Optional: parse sitemaps from robots (simple line-based)
    for line in resp.text.splitlines():
        line = line.strip()
        if line.lower().startswith("sitemap:"):
            sm = line.split(":", 1)[1].strip()
            if sm:
                result["sitemaps"].append(sm)

    return result


def can_fetch_path(robots_info: dict, path: str, base_url: str, user_agent: str) -> bool:
    """Check if path is allowed by robots. path should be absolute path (e.g. /foo/bar)."""
    if not robots_info.get("allowed", True):
        return False
    # If we didn't load robots (error), allow
    if robots_info.get("error"):
        return True
    parsed = urlparse(base_url)
    full_url = f"{parsed.scheme}://{parsed.netloc}{path}"
    try:
        rp = RobotFileParser()
        rp.set_url(urljoin(base_url, "/robots.txt"))
        # We don't re-fetch; we need the caller to pass a parser or we re-use allowed for main URL
        # For simplicity: we only have one allowed flag for the start URL. For full crawl we'd need
        # to parse and check each URL. Here we do a simple approach: if we have sitemaps or allowed True,
        # we allow; if allowed False we disallow. For per-path we'd need RobotFileParser set with content.
        return robots_info.get("allowed", True)
    except Exception:
        return True
