"""
Rule-based SEO scoring: 0-100 overall with category sub-scores.
Content & Metadata (30), Technical & Performance (30), Crawlability & Indexability (20), Links & Structure (20).
"""

from webparser_seo.onpage_analyzer import (
    TITLE_MIN,
    TITLE_MAX,
    META_DESC_MIN,
    META_DESC_MAX,
    THIN_PAGE_WORD_COUNT,
)


def compute_scores(
    site_data: dict,
    page_results: list[dict],
    onpage_results: list[dict],
    technical_results: list[dict],
) -> tuple[dict, list[dict]]:
    """
    Compute overall (0-100) and category scores, and a list of recommendations.
    Each recommendation: { "category", "severity", "scope", "action" }.
    """
    content_score, content_recs = _score_content_metadata(site_data, onpage_results)
    tech_score, tech_recs = _score_technical(site_data, page_results, technical_results)
    crawl_score, crawl_recs = _score_crawlability(site_data, page_results, onpage_results)
    links_score, link_recs = _score_links_structure(site_data, onpage_results)

    overall = round(content_score + tech_score + crawl_score + links_score)
    overall = max(0, min(100, overall))

    scores = {
        "overall": overall,
        "content_metadata": round(content_score),
        "technical_performance": round(tech_score),
        "crawlability_indexability": round(crawl_score),
        "links_structure": round(links_score),
    }

    recommendations = content_recs + tech_recs + crawl_recs + link_recs
    # Sort by severity (high first) then category
    severity_order = {"high": 0, "medium": 1, "low": 2}
    recommendations.sort(key=lambda r: (severity_order.get(r.get("severity", "low"), 2), r.get("category", "")))

    return scores, recommendations


def _score_content_metadata(site_data: dict, onpage_results: list[dict]) -> tuple[float, list[dict]]:
    """Content & Metadata: max 30 points. Strict, Google-aligned scoring."""
    total = 30.0
    recs = []
    total_pages = max(site_data.get("total_pages") or 1, 1)
    indexable = site_data.get("indexable_count") or 0

    # Missing titles: heavy penalty (critical for ranking)
    missing_title = site_data.get("pages_missing_title") or 0
    if missing_title > 0:
        penalty = min(12, missing_title * 4)
        total -= penalty
        recs.append({
            "category": "Content",
            "severity": "high" if missing_title >= 1 else "medium",
            "scope": f"{missing_title} pages" if missing_title > 1 else "1 page",
            "action": "Add unique <title> tags to all pages. Missing on %d page(s)." % missing_title,
            "fix_id": "missing_title",
        })

    # Duplicate titles: bad for SEO (dilutes relevance)
    dup_titles = site_data.get("duplicate_titles") or {}
    if dup_titles:
        total -= min(6, len(dup_titles) * 2)
        recs.append({
            "category": "Content",
            "severity": "medium",
            "scope": "site-wide",
            "action": "Use unique page titles. %d duplicate title(s) found." % len(dup_titles),
            "fix_id": "duplicate_titles",
        })

    # Missing meta descriptions (snippets and CTR)
    missing_meta = site_data.get("pages_missing_meta_desc") or 0
    if missing_meta > 0:
        penalty = min(8, missing_meta * 2)
        total -= penalty
        recs.append({
            "category": "Content",
            "severity": "high" if missing_meta >= total_pages else "medium" if missing_meta > 2 else "low",
            "scope": f"{missing_meta} pages",
            "action": "Add unique meta descriptions (120-160 chars) to improve snippets. Missing on %d page(s)." % missing_meta,
            "fix_id": "missing_meta_desc",
        })

    # Thin content: major ranking factor; penalize from first thin page
    thin = site_data.get("thin_content_count") or 0
    if thin > 0:
        # Penalty scales with share of thin pages; minimum meaningful penalty for 1 thin page
        thin_ratio = thin / total_pages
        penalty = min(14, 4 * thin + int(thin_ratio * 6))
        total -= penalty
        recs.append({
            "category": "Content",
            "severity": "high" if thin_ratio >= 0.5 or thin >= 1 else "medium",
            "scope": f"{thin} pages",
            "action": "Add substantial text content (300+ words) to thin pages. %d thin page(s) detected." % thin,
            "fix_id": "thin_content",
        })

    # Title length outside 30-60 chars (Google display / best practice)
    title_length_bad = 0
    for op in onpage_results:
        if not op.get("title"):
            continue
        tl = op.get("title_length") or 0
        if tl < TITLE_MIN or tl > TITLE_MAX:
            title_length_bad += 1
    if title_length_bad > 0:
        total -= min(4, title_length_bad * 2)
        recs.append({
            "category": "Content",
            "severity": "medium" if title_length_bad >= 2 else "low",
            "scope": f"{title_length_bad} page(s)",
            "action": "Keep titles between 30-60 characters for best display in search results.",
            "fix_id": "title_length",
        })

    # Meta description length outside 120-160
    meta_length_bad = 0
    for op in onpage_results:
        if not op.get("meta_description"):
            continue
        ml = op.get("meta_description_length") or 0
        if ml < META_DESC_MIN or ml > META_DESC_MAX:
            meta_length_bad += 1
    if meta_length_bad > 0:
        total -= min(3, meta_length_bad)
        recs.append({
            "category": "Content",
            "severity": "low",
            "scope": f"{meta_length_bad} page(s)",
            "action": "Keep meta descriptions between 120-160 characters for optimal snippets.",
            "fix_id": "meta_length",
        })

    # H1: exactly one per page (clarity and relevance)
    h1_bad_count = sum(1 for op in onpage_results if op.get("indexable") and (op.get("h1_count") or 0) != 1)
    if h1_bad_count > 0:
        total -= min(5, 2 + h1_bad_count)
        recs.append({
            "category": "Content",
            "severity": "medium" if h1_bad_count >= 2 else "low",
            "scope": f"{h1_bad_count} page(s)",
            "action": "Use exactly one <h1> per page for clear structure and relevance.",
            "fix_id": "h1_count",
        })

    # Images without alt (accessibility and image SEO)
    total_imgs = sum(o.get("images_total") or 0 for o in onpage_results)
    imgs_no_alt = sum(o.get("images_without_alt") or 0 for o in onpage_results)
    if total_imgs and imgs_no_alt:
        ratio = imgs_no_alt / total_imgs
        total -= min(5, int(ratio * 8) + (1 if imgs_no_alt >= 1 else 0))
        recs.append({
            "category": "Content",
            "severity": "high" if ratio > 0.5 else "medium" if imgs_no_alt > 2 else "low",
            "scope": "site-wide",
            "action": "Add alt text to all images for accessibility and SEO. %d image(s) without alt." % imgs_no_alt,
            "fix_id": "images_alt",
        })

    return max(0, total), recs


def _score_technical(
    site_data: dict,
    page_results: list[dict],
    technical_results: list[dict],
) -> tuple[float, list[dict]]:
    """Technical & Performance: max 30 points."""
    total = 30.0
    recs = []

    # HTTPS
    non_https = sum(1 for t in technical_results if not t.get("is_https"))
    if non_https:
        total -= min(10, non_https * 5)
        recs.append({
            "category": "Technical",
            "severity": "high",
            "scope": f"{non_https} page(s)",
            "action": "Serve all pages over HTTPS.",
            "fix_id": "https",
        })

    # Status codes (4xx/5xx)
    status_counts = site_data.get("status_counts") or {}
    errors = sum(
        v for k, v in status_counts.items() if isinstance(k, int) and 400 <= k < 600
    )
    if errors:
        total -= min(8, errors * 2)
        recs.append({
            "category": "Technical",
            "severity": "high" if errors > 2 else "medium",
            "scope": "site",
            "action": "Fix HTTP errors (4xx/5xx). %d error response(s) seen." % errors,
            "fix_id": "4xx_5xx",
        })

    # Response time (Core Web Vitals / UX; Google uses this)
    times = [t.get("response_time_sec") or 0 for t in technical_results]
    if times:
        avg = sum(times) / len(times)
        if avg > 5:
            total -= 10
            recs.append({"category": "Technical", "severity": "high", "scope": "site", "action": "Reduce server response time (avg > 5s).", "fix_id": "response_time"})
        elif avg > 2:
            total -= 6
            recs.append({"category": "Technical", "severity": "medium", "scope": "site", "action": "Improve response time (target under 2s).", "fix_id": "response_time"})
        elif avg > 1:
            total -= 2
            recs.append({"category": "Technical", "severity": "low", "scope": "site", "action": "Faster response time (under 1s) can help ranking.", "fix_id": "response_time"})

    # Mixed content (security and trust)
    mixed = sum(t.get("mixed_content_hints") or 0 for t in technical_results)
    if mixed:
        total -= min(8, mixed * 2)
        recs.append({
            "category": "Technical",
            "severity": "high" if mixed >= 3 else "medium",
            "scope": "site",
            "action": "Fix mixed content: load all resources over HTTPS on HTTPS pages.",
            "fix_id": "mixed_content",
        })

    return max(0, total), recs


def _score_crawlability(
    site_data: dict,
    page_results: list[dict],
    onpage_results: list[dict],
) -> tuple[float, list[dict]]:
    """Crawlability & Indexability: max 20 points."""
    total = 20.0
    recs = []

    if not site_data.get("robots_allowed"):
        total -= 10
        recs.append({
            "category": "Crawlability",
            "severity": "high",
            "scope": "site",
            "action": "Start URL is disallowed by robots.txt; ensure important pages are allowed.",
            "fix_id": "robots_disallowed",
        })

    noindex_count = sum(1 for o in onpage_results if o.get("meta_robots_noindex"))
    if noindex_count and site_data.get("total_pages"):
        ratio = noindex_count / site_data["total_pages"]
        if ratio > 0.5:
            total -= 8
            recs.append({
                "category": "Crawlability",
                "severity": "high",
                "scope": "site",
                "action": "Many pages have noindex; only use for pages you intend to hide from search.",
                "fix_id": "noindex_many",
            })
        elif noindex_count >= 1:
            total -= 2
            recs.append({
                "category": "Crawlability",
                "severity": "low",
                "scope": "site",
                "action": "Some pages use noindex; ensure key pages are indexable.",
                "fix_id": "noindex_some",
            })

    if not site_data.get("has_sitemap") and (site_data.get("total_pages") or 0) > 10:
        total -= 2
        recs.append({
            "category": "Crawlability",
            "severity": "low",
            "scope": "site",
            "action": "Add a sitemap and reference it in robots.txt.",
            "fix_id": "sitemap",
        })

    return max(0, total), recs


def _score_links_structure(site_data: dict, onpage_results: list[dict]) -> tuple[float, list[dict]]:
    """Links & Structure: max 20 points."""
    total = 20.0
    recs = []

    orphans = site_data.get("orphan_urls") or []
    total_pages_links = site_data.get("total_pages") or 1
    # Only penalize orphans when site has multiple pages (single-page sites have no internal links)
    if len(orphans) > 0 and total_pages_links >= 2:
        penalty = min(10, 3 + len(orphans))
        total -= penalty
        recs.append({
            "category": "Links",
            "severity": "high" if len(orphans) >= 5 else "medium" if len(orphans) >= 2 else "low",
            "scope": "site",
            "action": "Link to important pages from other pages (reduce orphan-like pages). %d page(s) with very few internal links." % len(orphans),
            "fix_id": "orphans",
        })

    # Internal linking presence (helps crawlability and relevance; only when site has multiple pages)
    pages_with_few_internal = 0
    for op in onpage_results:
        internal = op.get("internal_links") or 0
        if op.get("indexable") and internal < 2:
            pages_with_few_internal += 1
    if pages_with_few_internal > 0 and total_pages_links >= 2:
        total -= min(6, pages_with_few_internal)
        recs.append({
            "category": "Links",
            "severity": "medium" if pages_with_few_internal >= 3 else "low",
            "scope": f"{pages_with_few_internal} page(s)",
            "action": "Add internal links to key pages to improve crawlability and relevance.",
            "fix_id": "internal_links",
        })

    return max(0, total), recs
