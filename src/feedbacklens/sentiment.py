"""Lexicon sentiment with negation handling, plus urgency scoring."""

from __future__ import annotations

import re

POSITIVE = {
    "amazing": 2.0, "awesome": 2.0, "beautiful": 1.5, "best": 1.5,
    "brilliant": 2.0, "clean": 1.0, "delighted": 2.0, "easy": 1.2,
    "excellent": 2.0, "fast": 1.2, "good": 1.0, "great": 1.6,
    "happy": 1.5, "helpful": 1.4, "improved": 1.2, "intuitive": 1.4,
    "love": 1.8, "loved": 1.8, "nice": 1.0, "perfect": 2.0,
    "pleased": 1.5, "powerful": 1.2, "quick": 1.0, "reliable": 1.4,
    "smooth": 1.3, "solid": 1.1, "thanks": 1.0, "thank": 1.0,
    "useful": 1.2, "valuable": 1.3, "works": 0.8,
}

NEGATIVE = {
    "annoying": 1.4, "awful": 2.0, "bad": 1.2, "blocked": 1.6,
    "broken": 1.8, "bug": 1.2, "buggy": 1.6, "confusing": 1.4,
    "crash": 1.8, "crashes": 1.8, "difficult": 1.2, "disappointed": 1.6,
    "down": 1.2, "error": 1.2, "expensive": 1.3, "fail": 1.5,
    "fails": 1.5, "failed": 1.5, "frustrated": 1.7, "frustrating": 1.7,
    "hard": 0.8, "hate": 1.8, "impossible": 1.6, "laggy": 1.4,
    "missing": 1.0, "painful": 1.6, "poor": 1.3, "problem": 1.1,
    "slow": 1.3, "stuck": 1.5, "terrible": 2.0, "timeout": 1.4,
    "unusable": 2.0, "useless": 1.8, "worst": 2.0, "wrong": 1.2,
}

NEGATORS = {"not", "no", "never", "cannot", "cant", "wont", "dont", "doesnt", "isnt", "arent"}
INTENSIFIERS = {"very": 1.4, "really": 1.3, "extremely": 1.6, "so": 1.2, "totally": 1.4}
DAMPENERS = {"slightly": 0.6, "somewhat": 0.7, "bit": 0.7, "little": 0.7}

URGENCY_SIGNALS: list[tuple[str, int, tuple[str, ...]]] = [
    ("churn risk", 30, ("cancel", "cancelling", "churn", "switching to", "leaving", "renewal at risk", "will not renew")),
    ("outage or data loss", 30, ("data loss", "lost data", "outage", "down for", "completely down", "deleted our")),
    ("blocked work", 24, ("blocked", "cannot work", "cant work", "stuck", "deadline", "launch is", "go live")),
    ("urgent wording", 20, ("urgent", "asap", "immediately", "critical", "emergency", "escalate")),
    ("security or compliance", 22, ("security breach", "compliance", "audit fail", "legal", "gdpr", "soc 2")),
    ("repeated failure", 16, ("again", "every time", "keeps failing", "third time", "still broken")),
    ("executive escalation", 16, ("ceo", "vp ", "executive", "leadership is asking")),
]


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower().replace("'", ""))


def sentiment(text: str, rating: float | None = None) -> tuple[float, str]:
    words = _words(text)
    score = 0.0
    weight = 0.0
    for index, word in enumerate(words):
        value = 0.0
        if word in POSITIVE:
            value = POSITIVE[word]
        elif word in NEGATIVE:
            value = -NEGATIVE[word]
        if not value:
            continue
        scale = 1.0
        window = words[max(0, index - 3):index]
        for prior in window:
            if prior in INTENSIFIERS:
                scale *= INTENSIFIERS[prior]
            if prior in DAMPENERS:
                scale *= DAMPENERS[prior]
        if any(prior in NEGATORS for prior in window):
            value = -value * 0.9
        score += value * scale
        weight += abs(value) * scale
    lexicon = score / (weight + 1.5) if weight else 0.0
    if rating is not None:
        # Ratings arrive on a 1 to 5 scale. Map to minus 1 to 1 and blend.
        rating_score = (rating - 3.0) / 2.0
        combined = 0.65 * lexicon + 0.35 * rating_score if weight else rating_score
    else:
        combined = lexicon
    combined = max(-1.0, min(1.0, combined))
    if combined >= 0.15:
        label = "positive"
    elif combined <= -0.15:
        label = "negative"
    else:
        label = "neutral"
    return round(combined, 3), label


def urgency(text: str, sentiment_score: float, rating: float | None = None) -> tuple[int, list[str]]:
    lowered = " " + text.lower().replace("'", "") + " "
    score = 0
    reasons: list[str] = []
    for label, points, phrases in URGENCY_SIGNALS:
        if any(phrase in lowered for phrase in phrases):
            score += points
            reasons.append(label)
    if sentiment_score <= -0.5:
        score += 14
        reasons.append("strongly negative")
    elif sentiment_score <= -0.25:
        score += 7
        reasons.append("negative")
    if rating is not None and rating <= 2:
        score += 12
        reasons.append("low rating")
    if "!" in text:
        score += 4
        reasons.append("emphasis")
    return min(100, score), reasons
