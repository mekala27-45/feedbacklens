"""Seed theme classification plus emergent theme discovery.

Seed themes cover the areas product teams track every week. Feedback that
matches no seed theme goes through TF-IDF leader clustering so a new topic
surfaces as its own theme instead of disappearing into an other bucket.
"""

from __future__ import annotations

from collections import Counter

from .text import cosine, tfidf_vectors, tokens, top_terms

SEED_THEMES: dict[str, tuple[str, ...]] = {
    "pricing": ("price", "pricing", "cost", "expensive", "discount", "billing", "invoice", "per seat", "seat price", "renewal quote", "charge"),
    "onboarding": ("onboarding", "setup", "getting started", "sign up", "signup", "invite", "import data", "migration", "first week", "activate"),
    "performance": ("slow", "latency", "loading", "timeout", "speed", "lag", "takes forever", "performance"),
    "reliability": ("crash", "crashes", "error", "bug", "broken", "outage", "fails", "failed", "down", "sync fails", "data loss"),
    "integrations": ("integration", "api", "webhook", "slack", "salesforce", "zapier", "connect to", "connector"),
    "reporting": ("report", "dashboard", "export", "chart", "analytics", "metrics", "csv download"),
    "support": ("support", "ticket", "response time", "help desk", "no reply", "agent"),
    "usability": ("confusing", "hard to find", "navigation", "cluttered", "too many clicks", "workflow", "where is", "unclear"),
    "mobile": ("mobile", "android", "ios", "phone app", "tablet"),
    "security": ("security", "sso", "permission", "audit log", "compliance", "password", "access control", "two factor"),
}

ACTIONS = {
    "pricing": "Review packaging and renewal pricing with sales before the next renewal cycle.",
    "onboarding": "Walk the first week journey with new accounts and remove the slowest setup step.",
    "performance": "Profile the slowest screens named in quotes and set a latency budget.",
    "reliability": "Triage the failure quotes as defects and publish a status note to affected accounts.",
    "integrations": "Check connector health and the top requested integration against the roadmap.",
    "reporting": "Ship the most requested export or chart and announce it in the changelog.",
    "support": "Review ticket response times for the segments named and add coverage where waits cluster.",
    "usability": "Run five moderated sessions on the confusing flow and simplify the top task path.",
    "mobile": "Test the named mobile flows on real devices and fix the blocking screen first.",
    "security": "Confirm the control gap with the security owner and reply to affected accounts directly.",
}


def classify(text: str) -> list[str]:
    lowered = " " + text.lower() + " "
    scored: list[tuple[int, str]] = []
    for theme, phrases in SEED_THEMES.items():
        score = 0
        for phrase in phrases:
            if phrase in lowered:
                score += 2 if " " in phrase else 1
        if score:
            scored.append((score, theme))
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    if not scored:
        return []
    best = scored[0][0]
    # Keep the primary theme plus any theme scoring at least half of it.
    return [theme for score, theme in scored if score >= max(1, best // 2)][:3]


def discover_emergent(texts: list[str]) -> dict[int, str]:
    """Cluster unthemed feedback. Returns index to emergent theme name."""
    if len(texts) < 2:
        return {}
    documents = [tokens(text) for text in texts]
    vectors = tfidf_vectors(documents)
    clusters: list[list[int]] = []
    for index, vector in enumerate(vectors):
        placed = False
        for cluster in clusters:
            leader = vectors[cluster[0]]
            if cosine(vector, leader) >= 0.20:
                cluster.append(index)
                placed = True
                break
        if not placed:
            clusters.append([index])
    result: dict[int, str] = {}
    used_names: Counter[str] = Counter()
    for cluster in clusters:
        if len(cluster) < 2:
            continue
        terms = [term for term in top_terms([documents[i] for i in cluster], 4)
                 if term not in {"need", "want", "wish", "add", "feature", "request"}]
        if not terms:
            continue
        name = "emerging: " + " ".join(terms[:2])
        used_names[name] += 1
        if used_names[name] > 1:
            name = f"{name} {used_names[name]}"
        for index in cluster:
            result[index] = name
    return result
