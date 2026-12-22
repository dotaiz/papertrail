"""Skill: research query generation.

Input:  the request and its TopicAnalysis.
Output: a short, de-duplicated list of search queries, the researcher's own
        wording always first.
Failure handling: pure function; always returns at least the topic itself.
"""

from __future__ import annotations

import re

from papertrail.core.text import normalize_title
from papertrail.models.research import ResearchRequest, TopicAnalysis

MAX_QUERY_WORDS = 12
_OPERATOR_RE = re.compile(r"\b(AND|OR|NOT)\b")
_PUNCT_RE = re.compile(r"[^\w\s\-]", re.UNICODE)


def _tidy(query: str) -> str:
    text = _OPERATOR_RE.sub(" ", query)
    text = _PUNCT_RE.sub(" ", text)
    return " ".join(text.split()[:MAX_QUERY_WORDS])


def build_queries(request: ResearchRequest, analysis: TopicAnalysis, max_queries: int) -> list[str]:
    candidates = [request.topic, *analysis.search_queries]
    if len(analysis.search_queries) < 2 and analysis.key_concepts:
        candidates.append(" ".join(analysis.key_concepts[:5]))

    queries: list[str] = []
    seen: set[frozenset[str]] = set()
    for candidate in candidates:
        query = _tidy(candidate)
        signature = frozenset(normalize_title(query).split())
        if len(query) < 3 or not signature or signature in seen:
            continue
        seen.add(signature)
        queries.append(query)
        if len(queries) >= max_queries:
            break
    return queries or [_tidy(request.topic) or request.topic]
