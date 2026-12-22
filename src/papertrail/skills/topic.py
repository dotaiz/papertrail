"""Skill: research topic understanding.

Input:  the researcher's topic and optional question.
Output: a TopicAnalysis (scope, concepts, synonyms, related areas, candidate queries).
Failure handling: without an LLM, or if the LLM call fails, falls back to a
keyword heuristic and says so in ``TopicAnalysis.method``.
"""

from __future__ import annotations

from collections import Counter

from pydantic import BaseModel

from papertrail.core.errors import LLMError
from papertrail.core.text import clean_text, tokenize
from papertrail.models.research import ResearchRequest, TopicAnalysis
from papertrail.providers.llm.base import LLMProvider

SYSTEM_PROMPT = """You are a research librarian helping an academic plan a literature search.

Analyse the research topic and return:
- refined_topic: the topic restated precisely in one sentence.
- scope: two or three sentences on what is in scope and what is not.
- key_concepts: 4-8 core concepts or technical terms.
- synonyms: alternative terms, spellings and abbreviations researchers use for those concepts.
- related_areas: 2-5 adjacent research areas worth knowing about.
- search_queries: 4-6 short keyword queries (3-8 words each, no boolean operators or quotes)
  for academic search engines. Make them diverse: vary terminology, cover synonyms and the
  main sub-questions. Do not put years in queries.
- relevant_sources: which of the listed academic sources plausibly index this topic.
  Include every source that could hold relevant work; exclude one only if the topic is
  clearly outside its subject coverage.

Describe the search space only. Do not name specific papers, authors or findings."""


class TopicAnalysisOutput(BaseModel):
    refined_topic: str
    scope: str
    key_concepts: list[str]
    synonyms: list[str]
    related_areas: list[str]
    search_queries: list[str]
    relevant_sources: list[str]


def _clean_list(values: list[str], limit: int, max_length: int = 120) -> list[str]:
    seen: set[str] = set()
    cleaned = []
    for value in values:
        text = clean_text(value, max_length)
        if text and text.lower() not in seen:
            seen.add(text.lower())
            cleaned.append(text)
    return cleaned[:limit]


def heuristic_analysis(request: ResearchRequest) -> TopicAnalysis:
    """Keyword-only analysis used when no LLM is available."""
    tokens = tokenize(request.topic, split_unspaced=False)
    question_tokens = tokenize(request.question or "", split_unspaced=False)
    counts = Counter(tokens + question_tokens)
    concepts = [term for term, _ in counts.most_common(8)]
    queries = [request.topic]
    if request.question and question_tokens:
        queries.append(" ".join(dict.fromkeys(question_tokens))[:120])
    return TopicAnalysis(
        refined_topic=request.topic,
        scope="Keyword search for the topic as written (no LLM analysis was available).",
        key_concepts=concepts,
        search_queries=queries,
        method="heuristic",
    )


async def understand_topic(
    llm: LLMProvider | None,
    request: ResearchRequest,
    source_descriptions: dict[str, str],
) -> TopicAnalysis:
    """Analyse the topic with the LLM. Raises LLMError so the caller can decide what to do."""
    if llm is None:
        return heuristic_analysis(request)

    sources = "\n".join(f"- {name}: {label}" for name, label in source_descriptions.items())
    year_from, year_to = request.window
    user = (
        f"Research topic: {request.topic}\n"
        f"Research question: {request.question or '(none given)'}\n"
        f"Publication window of interest: {year_from}-{year_to}\n\n"
        f"Available academic sources:\n{sources}"
    )
    output = await llm.complete(
        system=SYSTEM_PROMPT,
        user=user,
        schema=TopicAnalysisOutput,
        max_output_tokens=4000,
        use_cache=request.use_cache,
    )
    refined = clean_text(output.refined_topic, 400)
    if not refined:
        raise LLMError("invalid_output", "topic analysis was empty")
    return TopicAnalysis(
        refined_topic=refined,
        scope=clean_text(output.scope, 1200) or "",
        key_concepts=_clean_list(output.key_concepts, 10),
        synonyms=_clean_list(output.synonyms, 16),
        related_areas=_clean_list(output.related_areas, 6),
        search_queries=_clean_list(output.search_queries, 8, max_length=160),
        suggested_sources=[
            s.strip().lower()
            for s in output.relevant_sources
            if s.strip().lower() in source_descriptions
        ],
        method="llm",
    )
