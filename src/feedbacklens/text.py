"""Tokenisation and TF-IDF helpers shared by theme discovery."""

from __future__ import annotations

import math
import re
from collections import Counter

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "can",
    "could", "do", "does", "for", "from", "get", "got", "has", "have", "i",
    "if", "in", "is", "it", "its", "just", "me", "more", "my", "not", "of",
    "on", "or", "our", "please", "really", "so", "than", "that", "the",
    "their", "them", "then", "there", "they", "this", "to", "too", "us",
    "very", "was", "we", "when", "with", "would", "you", "your",
}

_TOKEN = re.compile(r"[a-z][a-z0-9']*")


def tokens(text: str) -> list[str]:
    words = []
    for raw in _TOKEN.findall(text.lower()):
        word = raw.strip("'")
        if len(word) < 3 or word in STOPWORDS:
            continue
        if word.endswith("ies") and len(word) > 4:
            word = word[:-3] + "y"
        elif word.endswith("s") and not word.endswith("ss") and len(word) > 4:
            word = word[:-1]
        words.append(word)
    return words


def tfidf_vectors(documents: list[list[str]]) -> list[dict[str, float]]:
    total = len(documents)
    document_frequency: Counter[str] = Counter()
    for document in documents:
        document_frequency.update(set(document))
    vectors: list[dict[str, float]] = []
    for document in documents:
        counts = Counter(document)
        vector: dict[str, float] = {}
        for term, count in counts.items():
            idf = math.log((total + 1) / (document_frequency[term] + 1)) + 1.0
            vector[term] = (1.0 + math.log(count)) * idf
        norm = math.sqrt(sum(value * value for value in vector.values())) or 1.0
        vectors.append({term: value / norm for term, value in vector.items()})
    return vectors


def cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if len(left) > len(right):
        left, right = right, left
    return sum(value * right.get(term, 0.0) for term, value in left.items())


def top_terms(documents: list[list[str]], limit: int = 5) -> list[str]:
    counts: Counter[str] = Counter()
    for document in documents:
        counts.update(document)
    return [term for term, _ in counts.most_common(limit)]
