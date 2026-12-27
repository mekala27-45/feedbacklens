"""Data model for feedback items and the analysis report."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass
class FeedbackItem:
    item_id: str
    text: str
    created: date | None = None
    segment: str = "unknown"
    channel: str = "unknown"
    account: str = ""
    monthly_revenue: float = 0.0
    rating: float | None = None
    votes: int = 1
    themes: list[str] = field(default_factory=list)
    sentiment: float = 0.0
    sentiment_label: str = "neutral"
    urgency: int = 0
    urgency_reasons: list[str] = field(default_factory=list)
    redactions: int = 0


@dataclass
class ThemeSummary:
    name: str
    count: int
    share: float
    accounts: int
    mean_sentiment: float
    negative_share: float
    urgent_share: float
    mean_urgency: float
    revenue: float
    revenue_at_risk: float
    mean_rating: float | None
    trend_delta: float
    emerging: bool
    priority: float
    priority_reasons: list[str]
    action: str
    top_terms: list[str]
    quotes: list[dict]
    segments: dict[str, int]


@dataclass
class Report:
    total: int
    dated: int
    period_start: str
    period_end: str
    mean_sentiment: float
    sentiment_split: dict[str, int]
    urgent_count: int
    revenue_total: float
    revenue_at_risk: float
    redactions: int
    themes: list[ThemeSummary]
    segments: list[dict]
    channels: list[dict]
    trend: list[dict]
    urgent_items: list[dict]
    unthemed: int
