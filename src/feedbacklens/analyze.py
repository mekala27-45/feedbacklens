"""Build the feedback report: themes, priority, trend, and revenue impact."""

from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean

from .models import FeedbackItem, Report, ThemeSummary
from .sentiment import sentiment, urgency
from .text import tokens, top_terms
from .themes import ACTIONS, classify, discover_emergent

URGENT_THRESHOLD = 50


def enrich(items: list[FeedbackItem]) -> list[FeedbackItem]:
    unthemed_indexes: list[int] = []
    for index, item in enumerate(items):
        item.sentiment, item.sentiment_label = sentiment(item.text, item.rating)
        item.urgency, item.urgency_reasons = urgency(item.text, item.sentiment, item.rating)
        item.themes = classify(item.text)
        if not item.themes:
            unthemed_indexes.append(index)
    emergent = discover_emergent([items[i].text for i in unthemed_indexes])
    for position, name in emergent.items():
        items[unthemed_indexes[position]].themes = [name]
    return items


def _period_key(item: FeedbackItem) -> str:
    return item.created.strftime("%Y-%m") if item.created else ""


def _trend(items: list[FeedbackItem]) -> tuple[list[dict], dict[str, float]]:
    periods = sorted({_period_key(item) for item in items if item.created})
    rows: list[dict] = []
    shares: dict[str, dict[str, float]] = {}
    for period in periods:
        bucket = [item for item in items if _period_key(item) == period]
        theme_counts: Counter[str] = Counter()
        for item in bucket:
            if item.themes:
                theme_counts[item.themes[0]] += 1
        shares[period] = {
            theme: count / len(bucket) for theme, count in theme_counts.items()
        }
        rows.append({
            "period": period,
            "count": len(bucket),
            "mean_sentiment": round(mean(item.sentiment for item in bucket), 3),
            "urgent": sum(1 for item in bucket if item.urgency >= URGENT_THRESHOLD),
            "top_theme": theme_counts.most_common(1)[0][0] if theme_counts else "",
        })
    deltas: dict[str, float] = {}
    if len(periods) >= 2:
        last, previous = periods[-1], periods[-2]
        themes = set(shares[last]) | set(shares[previous])
        for theme in themes:
            deltas[theme] = round(shares[last].get(theme, 0.0) - shares[previous].get(theme, 0.0), 3)
    return rows, deltas


def _priority(
    count: int, max_count: int, negative_share: float, mean_sentiment: float,
    urgent_share: float, revenue: float, revenue_total: float, trend_delta: float,
) -> tuple[float, list[str]]:
    volume = 25.0 * (count / max_count if max_count else 0.0)
    pain = 25.0 * (0.6 * negative_share + 0.4 * max(0.0, -mean_sentiment))
    urgency_part = 20.0 * urgent_share
    revenue_part = 20.0 * min(1.0, revenue / revenue_total) if revenue_total else 0.0
    trend_part = 10.0 * min(1.0, max(0.0, trend_delta) * 4)
    score = round(volume + pain + urgency_part + revenue_part + trend_part, 1)
    parts = [
        ("volume", volume), ("customer pain", pain), ("urgency", urgency_part),
        ("revenue weight", revenue_part), ("rising trend", trend_part),
    ]
    reasons = [name for name, value in sorted(parts, key=lambda pair: -pair[1]) if value >= 4][:3]
    return score, reasons or ["steady volume"]


def _quote(item: FeedbackItem) -> dict:
    return {
        "id": item.item_id,
        "text": item.text,
        "segment": item.segment,
        "channel": item.channel,
        "sentiment": item.sentiment,
        "urgency": item.urgency,
        "monthly_revenue": item.monthly_revenue,
        "date": item.created.isoformat() if item.created else "",
    }


def analyze(items: list[FeedbackItem]) -> Report:
    enrich(items)
    total = len(items)
    dated = [item for item in items if item.created]
    trend_rows, deltas = _trend(items)
    revenue_total = round(sum(item.monthly_revenue for item in items), 2)
    at_risk = [item for item in items if item.sentiment <= -0.15 or item.urgency >= URGENT_THRESHOLD]
    revenue_at_risk = round(sum(item.monthly_revenue for item in at_risk), 2)

    by_theme: dict[str, list[FeedbackItem]] = defaultdict(list)
    for item in items:
        if item.themes:
            by_theme[item.themes[0]].append(item)
    max_count = max((len(group) for group in by_theme.values()), default=0)

    themes: list[ThemeSummary] = []
    for name, group in by_theme.items():
        negative_share = sum(1 for item in group if item.sentiment_label == "negative") / len(group)
        urgent_share = sum(1 for item in group if item.urgency >= URGENT_THRESHOLD) / len(group)
        mean_sentiment = mean(item.sentiment for item in group)
        revenue = round(sum(item.monthly_revenue for item in group), 2)
        theme_at_risk = round(sum(
            item.monthly_revenue for item in group
            if item.sentiment <= -0.15 or item.urgency >= URGENT_THRESHOLD
        ), 2)
        ratings = [item.rating for item in group if item.rating is not None]
        delta = deltas.get(name, 0.0)
        priority, reasons = _priority(
            len(group), max_count, negative_share, mean_sentiment,
            urgent_share, revenue, revenue_total, delta,
        )
        ranked_quotes = sorted(
            group, key=lambda item: (-item.urgency, item.sentiment, -item.monthly_revenue)
        )
        themes.append(ThemeSummary(
            name=name,
            count=len(group),
            share=round(len(group) / total, 3),
            accounts=len({item.account for item in group if item.account}),
            mean_sentiment=round(mean_sentiment, 3),
            negative_share=round(negative_share, 3),
            urgent_share=round(urgent_share, 3),
            mean_urgency=round(mean(item.urgency for item in group), 1),
            revenue=revenue,
            revenue_at_risk=theme_at_risk,
            mean_rating=round(mean(ratings), 2) if ratings else None,
            trend_delta=delta,
            emerging=delta >= 0.08,
            priority=priority,
            priority_reasons=reasons,
            action=ACTIONS.get(name, "Read the quotes with the owning team and decide whether this becomes a roadmap item."),
            top_terms=top_terms([tokens(item.text) for item in group], 5),
            quotes=[_quote(item) for item in ranked_quotes[:3]],
            segments=dict(Counter(item.segment for item in group).most_common()),
        ))
    themes.sort(key=lambda theme: (-theme.priority, -theme.count, theme.name))

    def breakdown(field: str) -> list[dict]:
        groups: dict[str, list[FeedbackItem]] = defaultdict(list)
        for item in items:
            groups[getattr(item, field)].append(item)
        rows = []
        for name, group in groups.items():
            rows.append({
                "name": name,
                "count": len(group),
                "mean_sentiment": round(mean(item.sentiment for item in group), 3),
                "urgent": sum(1 for item in group if item.urgency >= URGENT_THRESHOLD),
                "revenue": round(sum(item.monthly_revenue for item in group), 2),
                "revenue_at_risk": round(sum(
                    item.monthly_revenue for item in group
                    if item.sentiment <= -0.15 or item.urgency >= URGENT_THRESHOLD
                ), 2),
            })
        return sorted(rows, key=lambda row: (-row["count"], row["name"]))

    urgent_items = sorted(
        (item for item in items if item.urgency >= URGENT_THRESHOLD),
        key=lambda item: (-item.urgency, -item.monthly_revenue),
    )
    return Report(
        total=total,
        dated=len(dated),
        period_start=min((item.created for item in dated), default=None).isoformat() if dated else "",
        period_end=max((item.created for item in dated), default=None).isoformat() if dated else "",
        mean_sentiment=round(mean(item.sentiment for item in items), 3),
        sentiment_split=dict(Counter(item.sentiment_label for item in items)),
        urgent_count=len(urgent_items),
        revenue_total=revenue_total,
        revenue_at_risk=revenue_at_risk,
        redactions=sum(item.redactions for item in items),
        themes=themes,
        segments=breakdown("segment"),
        channels=breakdown("channel"),
        trend=trend_rows,
        urgent_items=[{**_quote(item), "theme": item.themes[0] if item.themes else "unthemed",
                       "reasons": item.urgency_reasons} for item in urgent_items[:10]],
        unthemed=sum(1 for item in items if not item.themes),
    )
