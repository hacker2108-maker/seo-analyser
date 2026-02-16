"""Orchestrates crawl -> analyze -> aggregate -> score -> report."""

import logging
from typing import Any

from webparser_seo.crawler import crawl_site
from webparser_seo.onpage_analyzer import analyze_onpage
from webparser_seo.technical_analyzer import analyze_technical
from webparser_seo.robots_sitemap import fetch_robots_info
from webparser_seo.site_aggregator import aggregate_site
from webparser_seo.scoring import compute_scores
from webparser_seo.reporter import print_report, write_json_report

logger = logging.getLogger("webparser_seo")


def run_analysis(
    url: str,
    max_pages: int = 100,
    use_headless: bool = False,
    headless_pages: int = 5,
    respect_robots: bool = True,
    output_json_path: str | None = None,
    timeout: int = 15,
    user_agent: str | None = None,
    verbose: bool = False,
) -> None:
    if user_agent is None:
        user_agent = "SEO-Analyzer-Tool/1.0 (analysis only)"

    # 1) Robots
    robots_info = fetch_robots_info(url, user_agent=user_agent, timeout=timeout)
    if respect_robots and not robots_info.get("allowed", True):
        logger.warning("URL is disallowed by robots.txt; crawling may be limited.")

    # 2) Crawl
    page_results = crawl_site(
        start_url=url,
        max_pages=max_pages,
        respect_robots=respect_robots,
        robots_info=robots_info,
        timeout=timeout,
        user_agent=user_agent,
        use_headless=False,
        headless_pages=headless_pages,
    )
    if not page_results:
        logger.error("No pages could be crawled. Check URL and network.")
        return

    # 2b) Optional: re-fetch first N pages with headless browser for JS-rendered content
    if use_headless and headless_pages > 0:
        from webparser_seo.headless import fetch_with_playwright

        for pr in page_results[:headless_pages]:
            if (pr.get("content_type") or "").startswith("text/html"):
                h = fetch_with_playwright(
                    pr.get("url") or "",
                    timeout_ms=timeout * 1000,
                    user_agent=user_agent,
                )
                if h and h.get("html"):
                    pr["html"] = h["html"]
                    pr["headless_response_time_sec"] = h.get("response_time_sec")
                    pr["js_errors"] = h.get("js_errors", 0)

    # 3) Per-page analysis
    onpage_results = []
    technical_results = []
    for pr in page_results:
        onpage_results.append(analyze_onpage(pr.get("html") or "", pr.get("url") or "", pr))
        technical_results.append(analyze_technical(pr))

    # 4) Site-wide aggregation
    site_data = aggregate_site(
        page_results=page_results,
        onpage_results=onpage_results,
        technical_results=technical_results,
        robots_info=robots_info,
    )

    # 5) Scoring
    scores, recommendations = compute_scores(site_data, page_results, onpage_results, technical_results)

    # 6) Report
    print_report(
        url=url,
        page_results=page_results,
        scores=scores,
        recommendations=recommendations,
        site_data=site_data,
        verbose=verbose,
        onpage_results=onpage_results,
    )
    if output_json_path:
        write_json_report(
            output_json_path,
            url=url,
            page_results=page_results,
            onpage_results=onpage_results,
            technical_results=technical_results,
            site_data=site_data,
            scores=scores,
            recommendations=recommendations,
        )
        logger.info("JSON report written to %s", output_json_path)
