"""
Exact code snippets for each SEO fix. Keys match the action text or a fix_id we set in scoring.
"""

# Snippet key = first few words of action or a unique id we pass from scoring
SNIPPETS = {
    "missing_title": {
        "where": "Inside <head>, near the top",
        "code": """<title>Your unique page title (30-60 characters)</title>""",
    },
    "duplicate_titles": {
        "where": "Each page's <head> - use different text per URL",
        "code": """<title>This specific page name - Site Name</title>""",
    },
    "missing_meta_desc": {
        "where": "Inside <head>, after <title>",
        "code": '''<meta name="description" content="Write a 120-160 character summary of this page. It appears under the title in search results.">''',
    },
    "thin_content": {
        "where": "Main content area (e.g. inside <main> or <article>)",
        "code": """Add 300+ words of useful text. Example structure:

<main>
  <article>
    <h1>Your main heading</h1>
    <p>First paragraph with your key message...</p>
    <p>Second paragraph with more detail...</p>
    <p>Keep adding paragraphs until you have 300+ words. Use subheadings (h2, h3) for long pages.</p>
  </article>
</main>""",
    },
    "title_length": {
        "where": "Inside <head>",
        "code": """<title>Keep this between 30 and 60 characters total</title>""",
    },
    "meta_length": {
        "where": "Inside <head>",
        "code": '''<meta name="description" content="Your description here. Google shows about 120-160 characters, so keep it in that range for best display.">''',
    },
    "h1_count": {
        "where": "Once per page, in the main content (e.g. at top of <main> or <article>)",
        "code": """<h1>Your single main heading for this page</h1>""",
    },
    "images_alt": {
        "where": "Every <img> tag - add or fix the alt attribute",
        "code": """<img src="your-image.jpg" alt="Describe what the image shows in a few words">""",
    },
    "https": {
        "where": "Server / hosting configuration",
        "code": """Redirect HTTP to HTTPS:

# Nginx example (in server block):
return 301 https://$host$request_uri;

# Or in .htaccess (Apache):
RewriteEngine On
RewriteCond %{HTTPS} off
RewriteRule ^(.*)$ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]""",
    },
    "4xx_5xx": {
        "where": "Your server or app routes",
        "code": """Return 200 for valid pages. Use 404 only for missing URLs.
Fix server errors (500) - check server logs and fix the underlying bug.""",
    },
    "response_time": {
        "where": "Server, caching, or CDN",
        "code": """# Options to speed up response time:
# 1. Enable caching (browser + server)
# 2. Use a CDN for static assets
# 3. Optimize database queries and use caching (Redis, etc.)
# 4. Enable gzip/brotli compression""",
    },
    "mixed_content": {
        "where": "All <script>, <link>, <img> that load over HTTP",
        "code": """Change http:// to https:// in your HTML or templates:

<!-- Before -->
<script src="http://example.com/script.js"></script>
<link href="http://example.com/style.css" rel="stylesheet">
<img src="http://example.com/image.jpg">

<!-- After -->
<script src="https://example.com/script.js"></script>
<link href="https://example.com/style.css" rel="stylesheet">
<img src="https://example.com/image.jpg">""",
    },
    "robots_disallowed": {
        "where": "robots.txt at your site root",
        "code": """# Allow crawlers to access your site (remove or comment out Disallow: / if present)
User-agent: *
Allow: /""",
    },
    "noindex_many": {
        "where": "On pages you want in search results - remove noindex or use:",
        "code": """<meta name="robots" content="index, follow">""",
    },
    "noindex_some": {
        "where": "On key pages you want indexed",
        "code": """<meta name="robots" content="index, follow">""",
    },
    "sitemap": {
        "where": "robots.txt (at the end)",
        "code": """Sitemap: https://yourdomain.com/sitemap.xml""",
    },
    "orphans": {
        "where": "On other pages - add links pointing to the orphan pages",
        "code": """<a href="/your-important-page">Descriptive link text</a>""",
    },
    "internal_links": {
        "where": "In your main content, link to other key pages",
        "code": """<a href="/other-page">Relevant anchor text</a>""",
    },
}


def get_snippet(fix_id: str) -> dict | None:
    """Return { where, code } for fix_id, or None."""
    return SNIPPETS.get(fix_id)
