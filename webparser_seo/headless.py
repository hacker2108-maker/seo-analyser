"""Optional Playwright-based fetch for JS-rendered content and basic performance metrics."""

import logging
import time

logger = logging.getLogger("webparser_seo")


def fetch_with_playwright(
    url: str,
    timeout_ms: int = 15000,
    user_agent: str | None = None,
) -> dict | None:
    """
    Fetch URL with Playwright (Chromium), return dict with html, response_time_sec,
    js_errors (count), and optional first_paint_approx_ms.
    Returns None if Playwright is not installed or on error.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.debug("Playwright not installed; skip headless fetch")
        return None

    out = {"html": "", "response_time_sec": 0, "js_errors": 0, "first_paint_approx_ms": None}
    js_errors = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=user_agent or "SEO-Analyzer-Tool/1.0 (headless)",
                ignore_https_errors=True,
            )
            page = context.new_page()

            def on_console(msg):
                if msg.type == "error":
                    js_errors.append(msg.text)

            page.on("console", on_console)
            start = time.perf_counter()
            response = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            out["response_time_sec"] = time.perf_counter() - start
            out["js_errors"] = len(js_errors)
            if response:
                out["html"] = page.content()
            else:
                out["html"] = page.content()
            browser.close()
    except Exception as e:
        logger.debug("Headless fetch failed %s: %s", url, e)
        return None

    return out
