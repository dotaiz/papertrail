"""Common interface for academic data providers.

To add a provider: subclass ``AcademicProvider``, implement ``_fetch_page`` and a
pure ``parse_*`` function that turns one raw record into a ``Paper``, add the
API host to ``papertrail.core.trust`` and register the class in ``__init__``.
"""

from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import ClassVar, TypeVar

from papertrail.core.config import Settings
from papertrail.core.http import HttpClient
from papertrail.core.text import normalize_doi, normalize_title
from papertrail.models.paper import Paper

log = logging.getLogger(__name__)

RecordT = TypeVar("RecordT")

_QUERY_SAFE_RE = re.compile(r"[^\w\s\-]", re.UNICODE)


def parse_records(
    records: Iterable[RecordT], parse: Callable[[RecordT], Paper | None], provider: str
) -> list[Paper]:
    """Parse raw records one at a time.

    A record whose shape the parser did not expect is skipped and counted in the log,
    so that one odd record does not cost the search every other record in the response.
    """
    papers: list[Paper] = []
    skipped = 0
    for record in records:
        try:
            paper = parse(record)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            skipped += 1
            continue
        if paper is not None:
            papers.append(paper)
    if skipped:
        log.warning("%s: skipped %d record(s) with an unexpected shape", provider, skipped)
    return papers


@dataclass(frozen=True)
class SearchFilters:
    """Filters every provider can apply server-side. Other filters run in code."""

    year_from: int | None = None
    year_to: int | None = None
    open_access_only: bool = False


def plain_query(query: str, max_words: int = 24) -> str:
    """Strip provider query-syntax characters so user text cannot alter the query."""
    words = _QUERY_SAFE_RE.sub(" ", query).split()
    return " ".join(words[:max_words])


def paper_key(
    *,
    doi: str | None = None,
    arxiv_id: str | None = None,
    pmid: str | None = None,
    provider: str,
    native_id: str | None,
    title: str,
) -> str:
    """Stable identity for a record, preferring global identifiers."""
    bare = normalize_doi(doi)
    if bare:
        return f"doi:{bare}"
    if arxiv_id:
        return f"arxiv:{arxiv_id.lower()}"
    if pmid:
        return f"pmid:{pmid}"
    if native_id:
        return f"{provider}:{native_id}"
    return f"title:{normalize_title(title)[:120]}"


MIN_TOP_UP = 5


class AcademicProvider(ABC):
    name: ClassVar[str]
    label: ClassVar[str]
    coverage: ClassVar[str]  # what the source indexes, in words a model can judge a topic by
    page_size: ClassVar[int] = 50
    requires_key: ClassVar[bool] = False

    def __init__(self, http: HttpClient, settings: Settings) -> None:
        self.http = http
        self.settings = settings

    def unavailable_reason(self) -> str | None:
        """Return why this provider cannot be used right now, or None if it can."""
        return None

    async def search(
        self, query: str, filters: SearchFilters, limit: int, *, use_cache: bool = True
    ) -> list[Paper]:
        """Search and paginate until ``limit`` records are collected or results run out.

        A page can yield fewer usable records than requested (editorials, records
        without a title). Another request is made only if at least ``MIN_TOP_UP``
        records are still missing, so a slow API is not called again for one or two.
        """
        papers: list[Paper] = []
        cursor: str | None = None
        while len(papers) < limit:
            size = min(self.page_size, limit - len(papers))
            page, cursor = await self._fetch_page(query, filters, cursor, size, use_cache)
            papers.extend(page)
            if cursor is None or not page or limit - len(papers) < MIN_TOP_UP:
                break
        return papers[:limit]

    @abstractmethod
    async def _fetch_page(
        self,
        query: str,
        filters: SearchFilters,
        cursor: str | None,
        size: int,
        use_cache: bool,
    ) -> tuple[list[Paper], str | None]:
        """Fetch one page. Returns (papers, cursor for the next page or None)."""
