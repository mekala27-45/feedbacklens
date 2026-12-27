"""Ingest feedback from CSV, JSON lists, and JSON lines.

Invalid rows are refused with every problem listed at once. Guessing at a
broken export hides exactly the rows a product team needs to see.
"""

from __future__ import annotations

import csv
import io
import json
import math
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from .models import FeedbackItem
from .redact import redact

ALIASES = {
    "text": ("text", "comment", "feedback", "body", "message", "verbatim", "review"),
    "created": ("created", "created_at", "date", "timestamp", "submitted_at"),
    "segment": ("segment", "plan", "tier", "customer_segment"),
    "channel": ("channel", "source", "origin"),
    "account": ("account", "company", "customer", "organisation", "organization"),
    "monthly_revenue": ("monthly_revenue", "mrr", "revenue", "account_value"),
    "annual_revenue": ("arr",),
    "rating": ("rating", "score", "stars", "csat"),
    "votes": ("votes", "upvotes", "count"),
    "item_id": ("id", "item_id", "feedback_id"),
}


class Refusal(Exception):
    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


def _pick(row: dict, field: str):
    lowered = {str(key).strip().lower(): value for key, value in row.items()}
    for alias in ALIASES[field]:
        if alias in lowered and lowered[alias] not in (None, ""):
            return lowered[alias]
    return None


def _parse_date(value, label: str, problems: list[str]) -> date | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text[:19], fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        problems.append(f"{label}: unreadable date")
        return None


def _rows_from_text(raw: str, problems: list[str]) -> list[dict]:
    stripped = raw.strip()
    if not stripped:
        problems.append("input is empty")
        return []
    if stripped.startswith("["):
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError as error:
            problems.append(f"invalid JSON: {error.msg}")
            return []
        if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
            problems.append("JSON input must be a list of objects")
            return []
        return data
    if stripped.startswith("{"):
        rows = []
        for number, line in enumerate(stripped.splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                problems.append(f"line {number}: invalid JSON")
                continue
            if not isinstance(row, dict):
                problems.append(f"line {number}: JSON line must be an object")
                continue
            rows.append(row)
        if rows and len(rows) == 1 and "feedback" in rows[0] and isinstance(rows[0]["feedback"], list):
            return rows[0]["feedback"]
        return rows
    reader = csv.DictReader(io.StringIO(raw))
    if not reader.fieldnames:
        problems.append("CSV input has no header row")
        return []
    headers = [name.strip().lower() for name in reader.fieldnames if name]
    if not any(alias in headers for alias in ALIASES["text"]):
        problems.append("CSV input has no feedback text column")
        return []
    return [dict(row) for row in reader]


def parse_feedback(raw: str) -> list[FeedbackItem]:
    problems: list[str] = []
    rows = _rows_from_text(raw, problems)
    items: list[FeedbackItem] = []
    seen_ids: set[str] = set()
    report_ids: set[str] = set()
    for index, row in enumerate(rows, 1):
        label = f"row {index}"
        if not isinstance(row, dict):
            problems.append(f"{label}: expected an object")
            continue
        text_value = _pick(row, "text")
        if text_value is None or not str(text_value).strip():
            problems.append(f"{label}: missing feedback text")
            continue
        supplied_id = _pick(row, "item_id")
        raw_id = str(supplied_id).strip() if supplied_id is not None else ""
        if raw_id and raw_id in seen_ids:
            problems.append(f"{label}: duplicate id")
            continue
        seen_ids.add(raw_id)
        # Match duplicates on the source value. Never expose a masked ID or
        # merge two distinct customers under the same redaction placeholder.
        item_id, id_hits, _ = redact(raw_id)
        if not item_id or id_hits or item_id in report_ids:
            item_id = f"fb-{index}"
            while item_id in report_ids:
                item_id += "-"
        report_ids.add(item_id)
        created = _parse_date(_pick(row, "created"), label, problems)
        revenue = 0.0
        revenue_value = _pick(row, "monthly_revenue")
        use_annual = revenue_value is None
        if use_annual:
            revenue_value = _pick(row, "annual_revenue")
        if revenue_value not in (None, ""):
            try:
                revenue = float(str(revenue_value).replace("$", "").replace(",", ""))
                if not math.isfinite(revenue):
                    problems.append(f"{label}: revenue must be finite")
                elif revenue < 0:
                    problems.append(f"{label}: revenue must not be negative")
                elif use_annual:
                    revenue /= 12
            except ValueError:
                problems.append(f"{label}: unreadable revenue")
        rating = None
        rating_value = _pick(row, "rating")
        if rating_value not in (None, ""):
            try:
                rating = float(str(rating_value))
                if not 1 <= rating <= 5:
                    problems.append(f"{label}: rating {rating} outside 1 to 5")
            except (TypeError, ValueError):
                problems.append(f"{label}: unreadable rating")
        votes = 1
        votes_value = _pick(row, "votes")
        if votes_value not in (None, ""):
            try:
                value = Decimal(str(votes_value))
                if not math.isfinite(value) or value < 1 or value != value.to_integral_value():
                    problems.append(f"{label}: votes must be a positive integer")
                else:
                    votes = int(value)
            except (InvalidOperation, ValueError, OverflowError):
                problems.append(f"{label}: unreadable votes")
        clean_text, redactions, _kinds = redact(str(text_value).strip())
        account_value = _pick(row, "account")
        account, account_redactions, _ = redact(str(account_value).strip()) if account_value else ("", 0, [])
        segment, segment_hits, _ = redact(str(_pick(row, "segment") or "unknown").strip())
        channel, channel_hits, _ = redact(str(_pick(row, "channel") or "unknown").strip())
        items.append(FeedbackItem(
            item_id=item_id,
            text=clean_text,
            created=created,
            segment=segment.lower() or "unknown",
            channel=channel.lower() or "unknown",
            account=account,
            monthly_revenue=revenue,
            rating=rating,
            votes=votes,
            redactions=redactions + account_redactions + id_hits + segment_hits + channel_hits,
        ))
    if problems:
        raise Refusal(problems)
    if not items:
        raise Refusal(["no feedback rows found"])
    if not math.isfinite(sum(item.monthly_revenue for item in items)):
        raise Refusal(["monthly revenue total exceeds the supported range"])
    return items
