"""CLI entrypoint for the SEO analyzer."""

import argparse
import logging
import sys
from urllib.parse import urlparse

from webparser_seo import __version__

DEFAULT_USER_AGENT = (
    "SEO-Analyzer-Tool/1.0 (compatible; +https://github.com/webparser-seo; analysis only)"
)


def _valid_url(s: str) -> str:
    parsed = urlparse(s)
    if not parsed.scheme or not parsed.netloc:
        raise argparse.ArgumentTypeError(f"Invalid URL: {s}")
    if parsed.scheme not in ("http", "https"):
        raise argparse.ArgumentTypeError("URL must use http or https")
    return s


def parse_args(args: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze a website's SEO: crawl same-domain pages, score 0-100, and get recommendations."
    )
    parser.add_argument("url", type=_valid_url, help="Starting URL to analyze (e.g. https://example.com)")
    parser.add_argument(
        "--max-pages",
        type=int,
        default=100,
        metavar="N",
        help="Max same-domain pages to crawl (default: 100)",
    )
    parser.add_argument(
        "--use-headless",
        action="store_true",
        help="Use Playwright to render JS for a subset of pages (slower, more accurate)",
    )
    parser.add_argument(
        "--headless-pages",
        type=int,
        default=5,
        metavar="N",
        help="How many pages to render with headless browser when --use-headless (default: 5)",
    )
    parser.add_argument(
        "--respect-robots",
        action="store_true",
        default=True,
        help="Respect robots.txt (default: True)",
    )
    parser.add_argument(
        "--ignore-robots",
        action="store_true",
        dest="ignore_robots",
        help="Ignore robots.txt",
    )
    parser.add_argument(
        "--output-json",
        type=str,
        default=None,
        metavar="PATH",
        help="Write detailed JSON report to PATH",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=15,
        metavar="SECONDS",
        help="Per-request timeout in seconds (default: 15)",
    )
    parser.add_argument(
        "--user-agent",
        type=str,
        default=DEFAULT_USER_AGENT,
        help="User-Agent string for requests",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Verbose output and per-page summary",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parsed = parser.parse_args(args)
    # Normalize: --ignore-robots turns off respect
    if parsed.ignore_robots:
        parsed.respect_robots = False
    return parsed


def main(args: list[str] | None = None) -> None:
    opts = parse_args(args)
    logging.basicConfig(
        level=logging.DEBUG if opts.verbose else logging.INFO,
        format="%(message)s",
    )
    logger = logging.getLogger("webparser_seo")

    # Defer heavy imports until after parsing so --version is fast
    from webparser_seo.runner import run_analysis

    try:
        run_analysis(
            url=opts.url,
            max_pages=opts.max_pages,
            use_headless=opts.use_headless,
            headless_pages=opts.headless_pages,
            respect_robots=opts.respect_robots,
            output_json_path=opts.output_json,
            timeout=opts.timeout,
            user_agent=opts.user_agent,
            verbose=opts.verbose,
        )
    except KeyboardInterrupt:
        logger.info("Interrupted.")
        sys.exit(130)
    except Exception as e:
        if opts.verbose:
            logger.exception("Analysis failed")
        else:
            logger.error("Analysis failed: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
