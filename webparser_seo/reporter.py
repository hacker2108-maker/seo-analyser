"""Terminal and JSON report output."""

import json
from datetime import datetime

from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.box import ROUNDED

from webparser_seo.snippets import get_snippet

console = Console()

# Category key -> (display name, max score)
CATEGORIES = [
    ("content_metadata", "Content & Metadata", 30),
    ("technical_performance", "Technical & Performance", 30),
    ("crawlability_indexability", "Crawlability & Indexability", 20),
    ("links_structure", "Links & Structure", 20),
]


def _score_color(score: int, max_score: int) -> str:
    pct = (score / max_score * 100) if max_score else 0
    if pct >= 80:
        return "green"
    if pct >= 50:
        return "yellow1"
    return "red1"


def _overall_grade(overall: int) -> tuple[str, str]:
    if overall >= 90:
        return "A", "green"
    if overall >= 80:
        return "B", "green"
    if overall >= 70:
        return "C", "yellow1"
    if overall >= 50:
        return "D", "orange1"
    return "F", "red1"


def _category_to_rec_key(name: str) -> str:
    """Map display name to recommendation category key."""
    if name.startswith("Content"):
        return "Content"
    if name.startswith("Technical"):
        return "Technical"
    if name.startswith("Crawlability"):
        return "Crawlability"
    if name.startswith("Links"):
        return "Links"
    return ""


def _build_improvement_guide(scores: dict, recommendations: list[dict]) -> list[tuple[str, str, list[str]]]:
    """Build per-category improvement tips: (category_name, current/max, list of actions)."""
    guide = []
    for key, name, max_s in CATEGORIES:
        current = scores.get(key, 0)
        rec_key = _category_to_rec_key(name)
        recs_for_cat = [r for r in recommendations if r.get("category") == rec_key]
        actions = [r.get("action", "").strip() for r in recs_for_cat if r.get("action")]
        if current >= max_s and not actions:
            actions = ["Keep up current best practices."]
        elif current < max_s and not actions:
            actions = ["Review this category for any missed checks."]
        guide.append((name, f"{current}/{max_s}", actions))
    return guide


def print_report(
    url: str,
    page_results: list[dict],
    scores: dict,
    recommendations: list[dict],
    site_data: dict,
    verbose: bool = False,
    onpage_results: list[dict] | None = None,
) -> None:
    """Print formatted terminal report with score, categories, recommendations, and improvement guide."""
    n_pages = len(page_results)
    robots_ok = site_data.get("robots_allowed", True)
    overall = scores.get("overall", 0)
    grade, grade_style = _overall_grade(overall)

    # ----- Header -----
    console.print()
    console.print(
        Panel(
            f"[bold white]SEO Analysis Report[/bold white]\n[dim]{url}[/dim]",
            title="[bold cyan]Report[/bold cyan]",
            border_style="cyan",
            box=ROUNDED,
            padding=(0, 2),
        )
    )
    console.print()
    console.print(f"  [dim]Crawl date[/dim]  {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    console.print(f"  [dim]Pages crawled[/dim]  {n_pages}")
    console.print(f"  [dim]Robots.txt[/dim]  {'[green]Respected[/green]' if robots_ok else '[red]Start URL disallowed[/red]'}")
    console.print()

    # ----- Overall score (hero) -----
    bar_color = "red1" if overall < 40 else "yellow1" if overall < 70 else "green"
    filled = int(overall / 100 * 36)
    bar = "#" * filled + "-" * (36 - filled)
    score_panel = Panel(
        Group(
            Text.from_markup("[bold white]Overall SEO Score[/bold white]"),
            Text.from_markup(f"\n[{bar_color}]{overall}/100[/{bar_color}]  Grade: [{grade_style}]{grade}[/{grade_style}]"),
            Text.from_markup(f"\n[{bar_color}]{bar}[/{bar_color}]"),
        ),
        title="[bold]Score[/bold]",
        border_style=bar_color,
        box=ROUNDED,
        padding=(0, 2),
    )
    console.print(score_panel)
    console.print()

    # ----- Category scores (with bars) -----
    cat_table = Table(
        title="Category scores",
        box=ROUNDED,
        title_style="bold cyan",
        show_header=True,
        header_style="bold",
    )
    cat_table.add_column("Category", style="cyan", no_wrap=False)
    cat_table.add_column("Score", justify="right", width=8)
    cat_table.add_column("", width=2)
    cat_table.add_column("Progress", min_width=24)

    for key, name, max_s in CATEGORIES:
        current = scores.get(key, 0)
        pct = int((current / max_s) * 100) if max_s else 0
        color = _score_color(current, max_s)
        bar_len = 20
        filled = int((current / max_s) * bar_len) if max_s else 0
        bar_vis = "#" * filled + "-" * (bar_len - filled)
        cat_table.add_row(
            name,
            f"[bold]{current}[/bold]/[dim]{max_s}[/dim]",
            "",
            f"[{color}]{bar_vis}[/{color}] [dim]{pct}%[/dim]",
        )
    console.print(cat_table)
    console.print()

    # ----- Issues & recommendations -----
    console.print()
    console.print("[bold cyan]Issues & recommendations[/bold cyan]")
    console.print("[dim]" + "-" * 50 + "[/dim]")
    console.print()
    if not recommendations:
        console.print(Panel("[green]No critical issues found. Keep maintaining good SEO practices.[/green]", border_style="green", box=ROUNDED))
    else:
        for r in recommendations[:20]:
            sev = r.get("severity", "low")
            if sev == "high":
                badge, style = "HIGH", "red1 bold"
            elif sev == "medium":
                badge, style = "MEDIUM", "yellow1 bold"
            else:
                badge, style = "LOW", "dim"
            cat = r.get("category", "")
            action = r.get("action", "")
            scope = r.get("scope", "")
            body = f"[{style}]{badge}[/]  [cyan]{cat}[/]\n[white]{action}[/white]"
            if scope:
                body += f"\n[dim]Scope: {scope}[/dim]"
            snippet = get_snippet(r.get("fix_id", "")) if r.get("fix_id") else None
            if snippet:
                body += f"\n\n[bold]Where to add:[/bold] [dim]{snippet['where']}[/dim]"
                body += "\n\n[bold]Code to add (copy and adapt):[/bold]"
                console.print(Panel(body, border_style="dim", box=ROUNDED, padding=(0, 1)))
                # Code in a separate panel so it's easy to copy (ASCII only for Windows)
                code = snippet.get("code", "")
                console.print(Panel(code, border_style="green", box=ROUNDED, padding=(0, 1), title="[bold green]Copy this[/bold green]"))
            else:
                console.print(Panel(body, border_style="dim", box=ROUNDED, padding=(0, 1)))
            console.print()
    console.print()

    # ----- How to improve your score -----
    console.print()
    console.print("[bold green]How to improve your score[/bold green]")
    console.print("[dim]" + "-" * 50 + "[/dim]")
    if overall < 100:
        console.print("[dim]Focus on the categories below. Each action will help raise your score.[/dim]")
    console.print()
    guide = _build_improvement_guide(scores, recommendations)
    for name, current_max, actions in guide:
        cur, mx = current_max.split("/")
        cur_i, mx_i = int(cur), int(mx)
        color = _score_color(cur_i, mx_i)
        header = f"[bold]{name}[/bold]  [bold {color}]{current_max}[/bold {color}]"
        if cur_i >= mx_i:
            body = "[green]No action needed for this category. Maintain current standards.[/green]"
        else:
            body = "\n".join(f"  > [white]{a}[/white]" for a in actions[:8])
        console.print(Panel(body, title=header, border_style=color, box=ROUNDED, padding=(0, 1)))
        console.print()

    # ----- Next steps summary -----
    if overall < 100 and recommendations:
        console.print("[dim]" + "-" * 50 + "[/dim]")
        next_steps = []
        high = [r for r in recommendations if r.get("severity") == "high"]
        if high:
            next_steps.append(f"[red]Priority 1[/red]: Fix {len(high)} high-impact issue(s) above.")
        med = [r for r in recommendations if r.get("severity") == "medium"]
        if med:
            next_steps.append(f"[yellow]Priority 2[/yellow]: Address {len(med)} medium-impact item(s).")
        low = [r for r in recommendations if r.get("severity") == "low"]
        if low:
            next_steps.append(f"[dim]Then[/dim]: Consider {len(low)} low-priority improvement(s).")
        if next_steps:
            console.print("[bold]Suggested order[/bold]")
            console.print("[dim]Tackle high-impact issues first, then medium and low.[/dim]")
            for step in next_steps:
                console.print(f"  {step}")
        console.print()

    if verbose and page_results:
        console.print("[bold dim]Per-page summary[/bold dim]")
        console.print("[dim]" + "-" * 40 + "[/dim]")
        vtable = Table(box=ROUNDED)
        vtable.add_column("URL", style="dim")
        vtable.add_column("Status", justify="right")
        vtable.add_column("Words", justify="right")
        vtable.add_column("Title", style="cyan")
        onpage_by_url = {o.get("url"): o for o in (onpage_results or []) if o.get("url")}
        for pr in page_results[:15]:
            u = pr.get("url") or ""
            url_str = u[:52] + "..." if len(u) > 52 else u
            status = pr.get("status_code")
            op = onpage_by_url.get(u)
            words = str(op.get("word_count", "-")) if op else "-"
            title = (op.get("title") or "-")[:38]
            if op and (op.get("title") or "").strip() and len((op.get("title") or "").strip()) > 38:
                title = (op.get("title") or "").strip()[:35] + "..."
            vtable.add_row(url_str, str(status), words, title)
        console.print(vtable)


def _serialize(obj):
    """JSON-serializable form for report data."""
    if isinstance(obj, (str, int, float, bool, type(None))):
        return obj
    if isinstance(obj, dict):
        return {str(k): _serialize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serialize(x) for x in obj]
    return str(obj)


def write_json_report(
    path: str,
    url: str,
    page_results: list[dict],
    onpage_results: list[dict],
    technical_results: list[dict],
    site_data: dict,
    scores: dict,
    recommendations: list[dict],
) -> None:
    """Write full report to a JSON file."""
    # Enrich recommendations with code snippets for API/script consumers
    recs_with_snippets = []
    for r in recommendations:
        rec = dict(r)
        if rec.get("fix_id"):
            snippet = get_snippet(rec["fix_id"])
            if snippet:
                rec["where_to_add"] = snippet.get("where")
                rec["code_to_add"] = snippet.get("code")
        recs_with_snippets.append(rec)

    payload = {
        "url": url,
        "crawl_date": datetime.utcnow().isoformat() + "Z",
        "pages_crawled": len(page_results),
        "scores": scores,
        "recommendations": recs_with_snippets,
        "site_data": _serialize(site_data),
        "page_results": [
            {
                "url": pr.get("url"),
                "final_url": pr.get("final_url"),
                "status_code": pr.get("status_code"),
                "response_time_sec": pr.get("response_time_sec"),
                "content_length": pr.get("content_length"),
                "content_type": pr.get("content_type"),
            }
            for pr in page_results
        ],
        "onpage_summary": [
            {
                "url": o.get("url"),
                "title": o.get("title"),
                "title_length": o.get("title_length"),
                "meta_description_length": o.get("meta_description_length"),
                "h1_count": o.get("h1_count"),
                "word_count": o.get("word_count"),
                "images_with_alt": o.get("images_with_alt"),
                "images_without_alt": o.get("images_without_alt"),
                "internal_links": o.get("internal_links"),
                "external_links": o.get("external_links"),
                "indexable": o.get("indexable"),
            }
            for o in onpage_results
        ],
        "technical_summary": [
            {
                "url": t.get("url"),
                "status_code": t.get("status_code"),
                "is_https": t.get("is_https"),
                "response_time_sec": t.get("response_time_sec"),
                "content_length_kb": t.get("content_length_kb"),
                "resource_count": t.get("resource_count"),
                "mixed_content_hints": t.get("mixed_content_hints"),
            }
            for t in technical_results
        ],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
