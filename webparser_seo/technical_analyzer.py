"""Technical and performance signals from HTTP response and HTML."""

from urllib.parse import urlparse

# Thresholds
RESPONSE_SLOW_SEC = 2.0
RESPONSE_VERY_SLOW_SEC = 5.0
PAGE_WEIGHT_HEAVY_KB = 2000
RESOURCE_COUNT_MANY = 80


def analyze_technical(page_result: dict) -> dict:
    """
    Analyze technical/performance from page_result (url, status_code, response_time_sec,
    content_length, content_type, headers, html).
    Returns dict with is_https, response_time_sec, slow, very_slow, content_length_kb,
    resource_count, mixed_content_hints, x_robots_tag.
    """
    out = {
        "url": page_result.get("url"),
        "status_code": page_result.get("status_code"),
        "is_https": False,
        "response_time_sec": page_result.get("response_time_sec") or 0,
        "slow": False,
        "very_slow": False,
        "content_length": page_result.get("content_length") or 0,
        "content_length_kb": 0,
        "resource_count": 0,
        "mixed_content_hints": 0,
        "x_robots_tag": None,
    }

    url = page_result.get("url") or ""
    parsed = urlparse(url)
    out["is_https"] = parsed.scheme == "https"

    rt = out["response_time_sec"]
    out["slow"] = rt > RESPONSE_SLOW_SEC
    out["very_slow"] = rt > RESPONSE_VERY_SLOW_SEC

    out["content_length_kb"] = round(out["content_length"] / 1024, 2)

    html = page_result.get("html") or ""
    if html:
        # Count script, link (stylesheet), img
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "lxml")
        out["resource_count"] = (
            len(soup.find_all("script", src=True))
            + len(soup.find_all("link", rel="stylesheet"))
            + len(soup.find_all("img", src=True))
        )
        # Mixed content: http resources on page (we assume page is HTTPS if is_https)
        if out["is_https"]:
            for tag in soup.find_all(["script", "link", "img"], src=True):
                src = tag.get("src") or ""
                if src.strip().lower().startswith("http://"):
                    out["mixed_content_hints"] += 1
            for tag in soup.find_all("link", href=True):
                href = tag.get("href") or ""
                if href.strip().lower().startswith("http://"):
                    out["mixed_content_hints"] += 1

    headers = page_result.get("headers") or {}
    out["x_robots_tag"] = headers.get("X-Robots-Tag")

    return out
