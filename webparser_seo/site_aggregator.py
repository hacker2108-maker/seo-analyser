"""Site-wide aggregation: indexable count, status distribution, duplicate titles, internal link graph."""

from collections import defaultdict
from urllib.parse import urlparse


def _normalize_for_domain(url: str, base_netloc: str) -> str:
    p = urlparse(url)
    if p.netloc and p.netloc != base_netloc:
        return url
    path = p.path or "/"
    return path


def aggregate_site(
    page_results: list[dict],
    onpage_results: list[dict],
    technical_results: list[dict],
    robots_info: dict | None = None,
) -> dict:
    """
    Aggregate per-page data into site-level stats.
    Returns dict with: indexable_count, total_pages, status_counts, title_counts (duplicates),
    meta_desc_counts, thin_content_count, pages_missing_title, pages_missing_meta_desc,
    in_degree (url -> count of internal links pointing to it), orphan_urls, has_sitemap, etc.
    """
    if not page_results:
        return _empty_site_data(robots_info)

    base_url = page_results[0].get("url") or ""
    base_parsed = urlparse(base_url)
    base_netloc = base_parsed.netloc

    indexable_count = 0
    status_counts = defaultdict(int)
    title_to_urls = defaultdict(list)
    meta_desc_to_urls = defaultdict(list)
    thin_content_count = 0
    pages_missing_title = 0
    pages_missing_meta_desc = 0
    in_degree = defaultdict(int)

    url_to_final = {}
    for pr in page_results:
        url = pr.get("url") or ""
        final = pr.get("final_url") or url
        url_to_final[url] = final

    for i, onpage in enumerate(onpage_results):
        url = onpage.get("url") or ""
        if onpage.get("indexable"):
            indexable_count += 1
        status = onpage.get("status_code")
        if status is not None:
            status_counts[status] += 1
        title = onpage.get("title") or ""
        if not title.strip():
            pages_missing_title += 1
        else:
            title_to_urls[title.strip()].append(url)
        meta_desc = onpage.get("meta_description") or ""
        if not meta_desc.strip():
            pages_missing_meta_desc += 1
        else:
            meta_desc_to_urls[meta_desc.strip()].append(url)
        if onpage.get("thin_content"):
            thin_content_count += 1

        # Internal links: count how many times this page is linked to (from other pages)
        # We need to count links from all pages to this url
        # So we'll do a second pass: for each page, get its internal links and bump in_degree of targets
        pass

    # Second pass: from each page's HTML or onpage we don't have link targets in onpage.
    # So we compute in_degree from page_results: we need link targets per page.
    # Crawler has HTML. We can re-parse or store link targets in onpage. Easiest: in onpage we have
    # internal_links count but not the list of URLs. So we need to either add internal_link_urls to
    # onpage_analyzer or skip in_degree for now and only use it if we add that field.
    # Plan says: "In-degree (number of internal links pointing to a page)". So we need target URLs.
    # Add to onpage_analyzer: internal_link_urls = list of same-domain URLs linked from this page.
    # I'll add that in onpage_analyzer and then use it here.
    # For now, compute in_degree from a simple approach: parse HTML again for each page and collect
    # hrefs that are same-domain, then count.
    from bs4 import BeautifulSoup

    for pr in page_results:
        html = pr.get("html") or ""
        current_url = pr.get("url") or ""
        if not html:
            continue
        soup = BeautifulSoup(html, "lxml")
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if not href or href.startswith("#") or href.startswith("javascript:"):
                continue
            from urllib.parse import urljoin

            full = urljoin(current_url, href)
            if base_netloc not in full:
                continue
            p = urlparse(full)
            if p.netloc != base_netloc:
                continue
            path = p.path or "/"
            norm = f"{p.scheme}://{p.netloc}{path}"
            in_degree[norm] += 1

    # Orphan-like: pages that were crawled but have very few incoming internal links (e.g. 0 or 1)
    all_urls = {pr.get("url") or pr.get("final_url") for pr in page_results}
    orphan_urls = [u for u in all_urls if in_degree.get(u, 0) < 2]

    duplicate_titles = {t: urls for t, urls in title_to_urls.items() if len(urls) > 1}
    duplicate_meta_descs = {m: urls for m, urls in meta_desc_to_urls.items() if len(urls) > 1}

    return {
        "total_pages": len(page_results),
        "indexable_count": indexable_count,
        "status_counts": dict(status_counts),
        "pages_missing_title": pages_missing_title,
        "pages_missing_meta_desc": pages_missing_meta_desc,
        "duplicate_titles": duplicate_titles,
        "duplicate_meta_descs": duplicate_meta_descs,
        "thin_content_count": thin_content_count,
        "in_degree": dict(in_degree),
        "orphan_urls": orphan_urls,
        "has_sitemap": bool(robots_info and robots_info.get("sitemaps")),
        "sitemaps": (robots_info or {}).get("sitemaps") or [],
        "robots_allowed": (robots_info or {}).get("allowed", True),
        "robots_error": (robots_info or {}).get("error"),
    }


def _empty_site_data(robots_info: dict | None) -> dict:
    return {
        "total_pages": 0,
        "indexable_count": 0,
        "status_counts": {},
        "pages_missing_title": 0,
        "pages_missing_meta_desc": 0,
        "duplicate_titles": {},
        "duplicate_meta_descs": {},
        "thin_content_count": 0,
        "in_degree": {},
        "orphan_urls": [],
        "has_sitemap": bool(robots_info and robots_info.get("sitemaps")),
        "sitemaps": (robots_info or {}).get("sitemaps") or [],
        "robots_allowed": (robots_info or {}).get("allowed", True),
        "robots_error": (robots_info or {}).get("error"),
    }
