"""Text, Markdown, HTML, and JSON exports from one report object."""

from __future__ import annotations

import html
import json
from dataclasses import asdict

from .models import Report


def _money(value: float) -> str:
    return f"${value:,.0f}"


def to_dict(report: Report) -> dict:
    return asdict(report)


def to_json(report: Report) -> str:
    return json.dumps(to_dict(report), indent=2, allow_nan=False) + "\n"


def to_text(report: Report) -> str:
    lines = [
        f"feedbacklens report: {report.total} items"
        + (f", {report.period_start} to {report.period_end}" if report.period_start else ""),
        f"mean sentiment {report.mean_sentiment:+.2f}, urgent {report.urgent_count}, "
        f"revenue at risk {_money(report.revenue_at_risk)} of {_money(report.revenue_total)} monthly",
        "",
        "Themes by priority:",
    ]
    for theme in report.themes:
        trend = f"{theme.trend_delta:+.0%}" if theme.trend_delta else "flat"
        lines.append(
            f"  {theme.priority:5.1f}  {theme.name:<22} {theme.count:>3} items "
            f"({theme.share:.0%}), sentiment {theme.mean_sentiment:+.2f}, "
            f"urgent {theme.urgent_share:.0%}, at risk {_money(theme.revenue_at_risk)}, trend {trend}"
        )
        lines.append(f"         driven by {', '.join(theme.priority_reasons)}. {theme.action}")
    if report.unthemed:
        lines.append(f"\nUnthemed items kept visible: {report.unthemed}")
    if report.urgent_items:
        lines.append("\nMost urgent:")
        for item in report.urgent_items[:5]:
            lines.append(f"  [{item['urgency']}] {item['theme']}: {item['text']}")
    return "\n".join(lines) + "\n"


def to_markdown(report: Report) -> str:
    lines = [
        "# Customer feedback report",
        "",
        f"- Items: {report.total}" + (f" from {report.period_start} to {report.period_end}" if report.period_start else ""),
        f"- Mean sentiment: {report.mean_sentiment:+.2f} "
        f"(positive {report.sentiment_split.get('positive', 0)}, "
        f"neutral {report.sentiment_split.get('neutral', 0)}, "
        f"negative {report.sentiment_split.get('negative', 0)})",
        f"- Urgent items: {report.urgent_count}",
        f"- Monthly revenue represented: {_money(report.revenue_total)}; at risk: {_money(report.revenue_at_risk)}",
        f"- Redactions applied at ingest: {report.redactions}",
        "",
        "## Themes by priority",
        "",
        "| Priority | Theme | Items | Share | Sentiment | Urgent | Revenue at risk | Trend |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for theme in report.themes:
        lines.append(
            f"| {theme.priority:.1f} | {theme.name} | {theme.count} | {theme.share:.0%} | "
            f"{theme.mean_sentiment:+.2f} | {theme.urgent_share:.0%} | "
            f"{_money(theme.revenue_at_risk)} | {theme.trend_delta:+.0%} |"
        )
    for theme in report.themes:
        lines += [
            "",
            f"### {theme.name} (priority {theme.priority:.1f})",
            "",
            f"Driven by {', '.join(theme.priority_reasons)}. {theme.action}",
            "",
            f"Top terms: {', '.join(theme.top_terms)}. "
            f"Segments: {', '.join(f'{name} {count}' for name, count in theme.segments.items())}.",
            "",
        ]
        for quote in theme.quotes:
            lines.append(f"> {quote['text']} ({quote['segment']}, urgency {quote['urgency']})")
            lines.append("")
    if report.trend:
        lines += ["## Trend", "", "| Period | Items | Sentiment | Urgent | Top theme |",
                  "| --- | ---: | ---: | ---: | --- |"]
        for row in report.trend:
            lines.append(
                f"| {row['period']} | {row['count']} | {row['mean_sentiment']:+.2f} | "
                f"{row['urgent']} | {row['top_theme']} |"
            )
        lines.append("")
    if report.segments:
        lines += ["## Segments", "", "| Segment | Items | Sentiment | Urgent | Revenue at risk |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for row in report.segments:
            lines.append(
                f"| {row['name']} | {row['count']} | {row['mean_sentiment']:+.2f} | "
                f"{row['urgent']} | {_money(row['revenue_at_risk'])} |"
            )
        lines.append("")
    if report.unthemed:
        lines.append(f"Unthemed items kept visible rather than forced into a theme: {report.unthemed}.")
        lines.append("")
    return "\n".join(lines)


def to_html(report: Report) -> str:
    cards = []
    for theme in report.themes:
        quotes = "".join(
            f"<blockquote>{html.escape(quote['text'])}"
            f"<footer>{html.escape(quote['segment'])}, urgency {quote['urgency']}</footer></blockquote>"
            for quote in theme.quotes
        )
        cards.append(
            "<section class=\"card\">"
            f"<h2>{html.escape(theme.name)} <span>{theme.priority:.1f}</span></h2>"
            f"<p>{theme.count} items ({theme.share:.0%}), sentiment {theme.mean_sentiment:+.2f}, "
            f"urgent {theme.urgent_share:.0%}, revenue at risk {_money(theme.revenue_at_risk)}, "
            f"trend {theme.trend_delta:+.0%}.</p>"
            f"<p>Driven by {html.escape(', '.join(theme.priority_reasons))}. {html.escape(theme.action)}</p>"
            f"{quotes}</section>"
        )
    return (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<title>Customer feedback report</title>"
        "<style>body{font-family:system-ui,sans-serif;margin:2rem auto;max-width:56rem;"
        "padding:0 1rem;line-height:1.55;color:#17202b}h1{font-size:1.8rem}"
        ".card{border:1px solid #d8dee8;border-radius:14px;padding:1rem 1.25rem;margin:1rem 0}"
        ".card h2 span{color:#6d28d9}blockquote{border-left:3px solid #c4b5fd;"
        "margin:.75rem 0;padding:.25rem 0 .25rem .9rem;color:#334155}"
        "blockquote footer{font-size:.85rem;color:#64748b}</style></head><body>"
        "<h1>Customer feedback report</h1>"
        f"<p>{report.total} items, mean sentiment {report.mean_sentiment:+.2f}, "
        f"{report.urgent_count} urgent, revenue at risk {_money(report.revenue_at_risk)} "
        f"of {_money(report.revenue_total)} monthly.</p>"
        + "".join(cards)
        + "</body></html>\n"
    )
