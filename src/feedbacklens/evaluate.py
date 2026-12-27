"""Labeled evaluation gates. Every gate checks an exact expected outcome."""

from __future__ import annotations

import json

from .analyze import analyze
from .export import to_html, to_json, to_markdown
from .ingest import Refusal, parse_feedback
from .sample import sample_json
from .sentiment import sentiment, urgency
from .themes import classify


def _items(rows: list[dict]):
    return parse_feedback(json.dumps(rows))


def run_eval() -> list[tuple[str, bool, str]]:
    gates: list[tuple[str, bool, str]] = []

    def gate(name: str, ok: bool, detail: str = "") -> None:
        gates.append((name, bool(ok), detail))

    labeled_themes = [
        ("The price per seat is expensive and billing is unclear", "pricing"),
        ("Onboarding setup and inviting the team took a week", "onboarding"),
        ("Dashboard loading is slow with constant timeout", "performance"),
        ("The app crash error is broken again", "reliability"),
        ("We need a Slack integration and webhook support", "integrations"),
        ("Export the report chart from the dashboard", "reporting"),
        ("Support ticket response time was poor", "support"),
        ("Navigation is confusing and hard to find settings", "usability"),
        ("The Android mobile app is laggy", "mobile"),
        ("SSO permission and audit log controls for compliance", "security"),
    ]
    correct = sum(1 for text, expected in labeled_themes
                  if classify(text) and classify(text)[0] == expected)
    gate("seed theme accuracy exact", correct == len(labeled_themes), f"{correct}/{len(labeled_themes)}")

    sentiment_cases = [
        ("We love it, fast and excellent", 5, "positive"),
        ("Terrible, broken and frustrating", 1, "negative"),
        ("It is not good and not fast", None, "negative"),
        ("The update arrived on Tuesday", None, "neutral"),
        ("Slightly slow but helpful support", 4, "positive"),
    ]
    correct = sum(1 for text, rating, expected in sentiment_cases
                  if sentiment(text, rating)[1] == expected)
    gate("sentiment labels exact", correct == len(sentiment_cases), f"{correct}/{len(sentiment_cases)}")

    churn_score, churn_reasons = urgency(
        "Urgent, we will cancel before renewal, the team is blocked", -0.6, 1)
    calm_score, _ = urgency("A small suggestion for the settings page", 0.1, 4)
    gate("urgency separates churn risk from calm feedback",
         churn_score >= 80 and "churn risk" in churn_reasons and calm_score < 20,
         f"churn {churn_score}, calm {calm_score}")

    report = analyze(parse_feedback(sample_json()))
    gate("sample volume exact", report.total == 40, str(report.total))
    theme_names = [theme.name for theme in report.themes]
    gate("pricing ranks first on rising revenue pain",
         theme_names and theme_names[0] == "pricing", ", ".join(theme_names[:3]))
    pricing = next(theme for theme in report.themes if theme.name == "pricing")
    gate("pricing trend emerging in last month",
         pricing.emerging and pricing.trend_delta > 0, f"delta {pricing.trend_delta:+.3f}")
    gate("emergent offline theme discovered",
         any(name.startswith("emerging:") and "offline" in name for name in theme_names),
         ", ".join(theme_names))
    gate("unthemed stays at zero on sample", report.unthemed == 0, str(report.unthemed))
    gate("redaction removes planted contact details",
         report.redactions >= 2
         and "ops@meridian.example" not in to_json(report)
         and "415-555-0132" not in to_markdown(report)
         and "415-555-0132" not in to_html(report),
         f"{report.redactions} redactions")
    gate("revenue at risk is a real subset of revenue",
         0 < report.revenue_at_risk < report.revenue_total,
         f"{report.revenue_at_risk:.0f} of {report.revenue_total:.0f}")
    gate("urgent items carry reasons",
         report.urgent_count >= 3 and all(item["reasons"] for item in report.urgent_items),
         str(report.urgent_count))
    gate("trend covers three months in order",
         [row["period"] for row in report.trend] == ["2026-09", "2026-10", "2026-11"],
         ", ".join(row["period"] for row in report.trend))
    enterprise = next(row for row in report.segments if row["name"] == "enterprise")
    gate("enterprise segment carries the most revenue at risk",
         enterprise["revenue_at_risk"] == max(row["revenue_at_risk"] for row in report.segments),
         f"{enterprise['revenue_at_risk']:.0f}")

    csv_report = analyze(parse_feedback(
        "created_at,segment,mrr,rating,text\n"
        "2026-11-01,smb,100,2,The price is expensive\n"
        "2026-11-02,smb,100,5,Reporting dashboard export is excellent\n"
    ))
    gate("csv ingest with aliases", csv_report.total == 2 and csv_report.revenue_total == 200)

    jsonl_report = analyze(parse_feedback(
        '{"text": "Support ticket had no reply", "segment": "smb"}\n'
        '{"text": "Mobile app on iOS is fast", "segment": "smb"}\n'
    ))
    gate("json lines ingest", jsonl_report.total == 2)

    invalid_inputs = [
        "",
        "segment,mrr\nsmb,100\n",
        json.dumps([{"text": "ok", "rating": 9}]),
        json.dumps([{"text": "ok", "mrr": -5}]),
        json.dumps([{"id": "x", "text": "one"}, {"id": "x", "text": "two"}]),
        json.dumps([{"text": "ok", "created_at": "not a date"}]),
        json.dumps([{"segment": "smb"}]),
    ]
    refused = 0
    for raw in invalid_inputs:
        try:
            parse_feedback(raw)
        except Refusal:
            refused += 1
    gate("invalid inputs refused", refused == len(invalid_inputs),
         f"{refused}/{len(invalid_inputs)}")

    try:
        parse_feedback(json.dumps([
            {"text": "", "rating": 9},
            {"text": "fine", "mrr": "lots"},
        ]))
        problems = []
    except Refusal as refusal:
        problems = refusal.problems
    gate("refusal lists every problem", len(problems) >= 2, "; ".join(problems))

    repeat = analyze(parse_feedback(sample_json()))
    gate("analysis is deterministic", to_json(report) == to_json(repeat))
    return gates
