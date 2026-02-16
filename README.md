# Webparser SEO Analyzer

A Python CLI that analyzes a website’s SEO by crawling same-domain pages, computing a **0–100 score**, and outputting **prioritized recommendations**.

## Features

- **Same-domain crawl** (configurable page limit, default 100)
- **On-page checks**: titles, meta descriptions, headings, word count, image alt text, internal/external links
- **Technical checks**: HTTPS, status codes, response time, page weight, mixed content
- **Crawlability**: robots.txt, noindex, sitemap
- **Link structure**: internal linking, orphan-like pages
- **Optional headless mode** (Playwright) for JS-rendered content on a subset of pages
- **Output**: formatted terminal report and optional JSON export

## Installation

```bash
cd webparser
pip install -e .
```

For optional headless (Playwright) support:

```bash
pip install -e ".[headless]"
playwright install chromium
```

## Usage

```bash
# Analyze a URL (default: up to 100 same-domain pages)
python -m webparser_seo https://example.com

# Limit pages and write JSON report
python -m webparser_seo https://example.com --max-pages 50 --output-json report.json

# Use headless browser for first 5 pages (for JS-heavy sites)
python -m webparser_seo https://example.com --use-headless --headless-pages 5

# Ignore robots.txt (use sparingly)
python -m webparser_seo https://example.com --ignore-robots

# Verbose output with per-page summary
python -m webparser_seo https://example.com --verbose
```

### Options

| Option | Description |
|--------|-------------|
| `url` | Starting URL to analyze (required) |
| `--max-pages N` | Max same-domain pages to crawl (default: 100) |
| `--use-headless` | Re-fetch first N pages with Playwright for JS rendering |
| `--headless-pages N` | How many pages to render with headless (default: 5) |
| `--respect-robots` | Respect robots.txt (default) |
| `--ignore-robots` | Ignore robots.txt |
| `--output-json PATH` | Write detailed JSON report to file |
| `--timeout SECONDS` | Per-request timeout (default: 15) |
| `--user-agent STRING` | Custom User-Agent |
| `--verbose`, `-v` | Verbose logging and per-page summary |

## Score and categories

- **Overall**: 0–100 (weighted sum of categories).
- **Content & Metadata (max 30)**: titles, meta descriptions, headings, word count, image alt text.
- **Technical & Performance (max 30)**: HTTPS, status codes, response time, mixed content.
- **Crawlability & Indexability (max 20)**: robots.txt, noindex, sitemap.
- **Links & Structure (max 20)**: internal linking, orphan pages.

Recommendations are generated from the same signals and sorted by severity (high / medium / low).

## Limitations vs real Googlebot

This tool approximates **SEO best practices** and crawlability, not Google’s ranking algorithm.

- **No replication of ranking**: We do not use machine learning, user signals (CTR, dwell time), or off-site data (backlinks, domain authority).
- **No full JS execution**: Only initial page load is analyzed; complex JS behaviors and SPAs are only partially covered even with headless mode.
- **Same-domain only**: No follow-up to external domains; no backlink or external authority analysis.
- **Transparent rules**: The score is rule-based and documented in code so you can see exactly what is measured.

Use the output as a **hygiene and technical SEO checklist**, not as a predictor of search rankings.

## Development

```bash
pip install -e ".[headless]"
playwright install chromium
python -m webparser_seo https://example.com --max-pages 5 --verbose
```

## License

MIT.
