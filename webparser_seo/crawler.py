"""Same-domain limited crawler with optional robots.txt respect and basic HTTP metrics."""

import logging
import time
from collections import deque
from urllib.parse import urljoin, urlparse, urlunparse

import requests
import tldextract

logger = logging.getLogger("webparser_seo")

# Default delay between requests (seconds)
DEFAULT_DELAY = 0.5


def _normalize_url(url: str) -> str:
    """Strip fragment and optionally trailing slash for consistency."""
    parsed = urlparse(url)
    # Remove fragment
    parsed = parsed._replace(fragment="")
    return urlunparse(parsed)


def _same_domain(url1: str, url2: str) -> bool:
    """True if both URLs belong to the same registrable domain (e.g. example.com)."""
    e1 = tldextract.extract(url1)
    e2 = tldextract.extract(url2)
    return (e1.domain, e1.suffix) == (e2.domain, e2.suffix)


def _extract_links(html: str, base_url: str, same_domain_only: bool) -> list[str]:
    """Extract href links from HTML; optionally filter to same domain."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    seen = set()
    out = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith("#") or href.startswith("javascript:"):
            continue
        full = urljoin(base_url, href)
        full = _normalize_url(full)
        if full in seen:
            continue
        seen.add(full)
        if same_domain_only and not _same_domain(full, base_url):
            continue
        out.append(full)
    return out


def crawl_site(
    start_url: str,
    max_pages: int = 100,
    respect_robots: bool = True,
    robots_info: dict | None = None,
    timeout: int = 15,
    user_agent: str | None = None,
    use_headless: bool = False,
    headless_pages: int = 5,
    delay: float = DEFAULT_DELAY,
) -> list[dict]:
    """
    Crawl same-domain pages starting from start_url. Returns list of page result dicts:
    url, final_url, status_code, html, response_time_sec, content_length, content_type, headers.
    """
    if robots_info is None:
        robots_info = {}
    if respect_robots and not robots_info.get("allowed", True):
        logger.warning("Start URL disallowed by robots.txt; skipping crawl.")
        return []

    headers = {"User-Agent": user_agent or "SEO-Analyzer-Tool/1.0"}
    start_normalized = _normalize_url(start_url)
    queue: deque[str] = deque([start_normalized])
    visited: set[str] = set()
    results: list[dict] = []

    while queue and len(results) < max_pages:
        url = queue.popleft()
        if url in visited:
            continue
        visited.add(url)

        page_result = {
            "url": url,
            "final_url": url,
            "status_code": None,
            "html": None,
            "response_time_sec": None,
            "content_length": 0,
            "content_type": None,
            "headers": {},
        }

        start_time = time.perf_counter()
        try:
            resp = requests.get(
                url,
                timeout=timeout,
                headers=headers,
                allow_redirects=True,
                stream=False,
            )
            page_result["status_code"] = resp.status_code
            page_result["final_url"] = _normalize_url(resp.url)
            page_result["response_time_sec"] = time.perf_counter() - start_time
            page_result["content_length"] = len(resp.content)
            page_result["content_type"] = resp.headers.get("Content-Type", "").split(";")[0].strip()
            page_result["headers"] = dict(resp.headers)

            # Only store HTML for text/html
            if "text/html" in (page_result["content_type"] or ""):
                page_result["html"] = resp.text
                if len(results) < max_pages:
                    links = _extract_links(resp.text, resp.url, same_domain_only=True)
                    for link in links:
                        if link not in visited and link not in queue:
                            queue.append(link)
            else:
                page_result["html"] = ""
        except requests.RequestException as e:
            logger.debug("Fetch failed %s: %s", url, e)
            page_result["status_code"] = -1
            page_result["response_time_sec"] = time.perf_counter() - start_time
            page_result["html"] = ""

        results.append(page_result)

        if delay > 0 and len(results) < max_pages:
            time.sleep(delay)

    return results
