"""Redaction applied at ingest, before any text is stored or exported."""

from __future__ import annotations

import re

_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[email]"),
    ("card", re.compile(r"\b(?:\d[ -]?){13,19}\b"), "[card]"),
    ("token", re.compile(r"\b(?:sk|ghp|gho|xox[baprs])[-_][A-Za-z0-9-]{8,}\b"), "[token]"),
    ("bearer", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._-]{8,}"), "bearer [token]"),
    (
        "secret",
        re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token)\s*[:=]\s*\S+"),
        r"\1=[redacted]",
    ),
    ("signed_link", re.compile(r"https?://\S*[?&](?:token|sig|signature|key)=\S+"), "[signed link]"),
    ("link", re.compile(r"https?://\S+"), "[link]"),
    ("phone", re.compile(r"(?<!\d)(?:\+?1[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]\d{3}[ .-]\d{4}(?!\d)"), "[phone]"),
    ("account_id", re.compile(r"\b(?:acct|cust|account|user)[_-][A-Za-z0-9]{6,}\b", re.I), "[account id]"),
    ("long_number", re.compile(r"\b\d{9,}\b"), "[number]"),
]


def _card_ok(match: re.Match[str]) -> bool:
    digits = re.sub(r"\D", "", match.group(0))
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for index, char in enumerate(reversed(digits)):
        value = int(char)
        if index % 2 == 1:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total % 10 == 0


def redact(text: str) -> tuple[str, int, list[str]]:
    """Return redacted text, replacement count, and kinds found."""
    count = 0
    kinds: list[str] = []
    result = text
    for kind, pattern, replacement in _PATTERNS:
        if kind == "card":
            def swap(match: re.Match[str]) -> str:
                nonlocal count
                if _card_ok(match):
                    count += 1
                    if kind not in kinds:
                        kinds.append(kind)
                    return replacement
                return match.group(0)

            result = pattern.sub(swap, result)
            continue

        def swap2(match: re.Match[str], kind: str = kind, replacement: str = replacement) -> str:
            nonlocal count
            count += 1
            if kind not in kinds:
                kinds.append(kind)
            return match.expand(replacement) if "\\" in replacement else replacement

        result = pattern.sub(swap2, result)
    return result, count, kinds
