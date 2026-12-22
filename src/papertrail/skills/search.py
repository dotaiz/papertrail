"""Skill: academic literature search.

Input:  providers, queries and filters.
Output: all retrieved papers plus a per-provider record of what happened.
Failure handling: a failing provider never stops the search. Errors are recorded
in its ProviderRun; a rate-limited provider is not asked again in this session.
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Callable, Mapping

from papertrail.core.errors import PaperTrailError, ProviderError
from papertrail.models.paper import Paper, PeerReviewStatus, PublicationType
from papertrail.models.research import PeerReviewFilter, ProviderRun, ResearchRequest
from papertrail.providers.academic.base import AcademicProvider, SearchFilters

log = logging.getLogger(__name__)

ProgressFn = Callable[[str, str], None]


def filters_for(request: ResearchRequest) -> SearchFilters:
    year_from, year_to = request.window
    return SearchFilters(
        year_from=year_from, year_to=year_to, open_access_only=request.open_access_only
    )


async def _run_provider(
    provider: AcademicProvider,
    queries: list[str],
    filters: SearchFilters,
    per_query_limit: int,
    use_cache: bool,
    progress: ProgressFn | None,
) -> tuple[list[Paper], ProviderRun]:
    run = ProviderRun(provider=provider.name)
    reason = provider.unavailable_reason()
    if reason:
        run.skipped_reason = reason
        return [], run

    papers: list[Paper] = []
    for query in queries:
        try:
            found = await provider.search(query, filters, per_query_limit, use_cache=use_cache)
        except ProviderError as exc:
            run.errors.append(f"{exc.message} (query: {query!r})")
            if exc.kind == "rate_limited":
                run.errors.append("stopped querying this provider after a rate limit response")
                break
            continue
        except PaperTrailError as exc:
            run.errors.append(str(exc))
            break
        except Exception as exc:  # noqa: BLE001 - one provider's bug must not sink the search
            log.exception("unexpected error from provider %s", provider.name)
            run.errors.append(f"unexpected {type(exc).__name__} while reading the response")
            continue
        run.queries_run += 1
        run.records_retrieved += len(found)
        papers.extend(found)
    if progress:
        status = f"{run.records_retrieved} records" + (
            f", {len(run.errors)} problem(s)" if run.errors else ""
        )
        progress(provider.name, f"{provider.label}: {status}")
    return papers, run


async def search_literature(
    providers: Mapping[str, AcademicProvider],
    queries: list[str],
    filters: SearchFilters,
    per_query_limit: int,
    *,
    use_cache: bool = True,
    progress: ProgressFn | None = None,
) -> tuple[list[Paper], list[ProviderRun]]:
    """Run every query against every provider. Providers run concurrently."""
    results = await asyncio.gather(
        *(
            _run_provider(provider, queries, filters, per_query_limit, use_cache, progress)
            for provider in providers.values()
        )
    )
    papers = [paper for found, _ in results for paper in found]
    return papers, [run for _, run in results]


# Titles of notices about another paper ("Correction to: ...", "Erratum: ...").
# The rules are narrow on purpose. Plenty of research is about corrections ("Correction
# for multiple comparisons in ...", "Correction to the Bethe-Bloch formula ...",
# "Corrections: policy and practice"), and dropping a real paper is worse than keeping
# a notice.
_NOTICE_WORD = (
    r"(?:(?:author|publisher|editorial)\s+)?(?:correction|corrigend(?:um|a)|errat(?:um|a)"
    r"|addend(?:um|a)|retraction(?:\s+not(?:e|ice))?|expression\s+of\s+concern)"
)
_NOTICE_TITLES = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        # "Correction: X", "Correction to: X", "Retraction Note: X", "Expression of Concern: X"
        rf"^\W*{_NOTICE_WORD}(?:\s+to)?\s*:",
        # These words never start a research title when "to" or "for" follows.
        r"^\W*(?:corrigend(?:um|a)|errat(?:um|a)|retraction\s+not(?:e|ice))\s+(?:to|for)\b",
        # "Correction to “Title”", "Correction for Smith et al., ...", "Correction to Lancet 2024; ..."
        r"^\W*(?:(?:author|publisher)\s+)?correction\s+(?:to|for)\s+"
        r"(?:[\"'“‘«]|.{1,80}?\bet\s+al\b|.{1,60}?\b(?:19|20)\d\d\s*;)",
        r"^\W*department\s+of\s+error\W*$",
    )
]


def is_notice(title: str) -> bool:
    """True when a title marks a correction, retraction or similar notice about another paper."""
    return any(pattern.search(title) for pattern in _NOTICE_TITLES)


def apply_request_filters(papers: list[Paper], request: ResearchRequest) -> list[Paper]:
    """Apply the filters providers cannot all apply server-side."""
    year_from, year_to = request.window
    wanted_types = set(request.publication_types)
    kept = []
    for paper in papers:
        if is_notice(paper.title):
            continue  # a correction or retraction notice, not a research work
        if (
            paper.year is not None
            and not paper.outside_window
            and not (year_from <= paper.year <= year_to)
        ):
            continue
        if wanted_types and paper.publication_type not in wanted_types:
            continue
        is_preprint = (
            paper.peer_review_status is PeerReviewStatus.PREPRINT
            or paper.publication_type is PublicationType.PREPRINT
        )
        if request.peer_review is PeerReviewFilter.EXCLUDE_PREPRINTS and is_preprint:
            continue
        if request.peer_review is PeerReviewFilter.PREPRINTS_ONLY and not is_preprint:
            continue
        if request.open_access_only and paper.is_open_access is not True:
            continue
        kept.append(paper)
    return kept
