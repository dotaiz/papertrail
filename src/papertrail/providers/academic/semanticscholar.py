"""Semantic Scholar (https://www.semanticscholar.org): AI-focused scholarly graph.

Keyless access shares one heavily used rate limit across all anonymous users and
is rejected most of the time, so PaperTrail only queries Semantic Scholar when
SEMANTIC_SCHOLAR_API_KEY is set. Docs: https://api.semanticscholar.org/api-docs/graph
"""

from __future__ import annotations

from typing import Any

from papertrail.core.errors import ProviderError
from papertrail.core.text import clean_text, normalize_doi
from papertrail.models.paper import (
    Author,
    EvidenceLevel,
    Paper,
    PaperVersion,
    PeerReviewStatus,
    PublicationType,
)
from papertrail.providers.academic.base import (
    AcademicProvider,
    SearchFilters,
    paper_key,
    parse_records,
    plain_query,
)

API_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
FIELDS = (
    "title,abstract,year,authors,venue,externalIds,citationCount,openAccessPdf,"
    "publicationTypes,publicationDate,url,journal,isOpenAccess"
)


def parse_paper(record: dict[str, Any]) -> Paper | None:
    title = clean_text(record.get("title"))
    native_id = record.get("paperId")
    if not title or not native_id:
        return None
    external = record.get("externalIds") or {}
    raw_doi = external.get("DOI")
    doi = normalize_doi(raw_doi)
    arxiv_id = str(external["ArXiv"]) if external.get("ArXiv") else None
    if doi and doi.startswith("10.48550/arxiv."):
        doi = None  # the arXiv identifier already covers this; keep DOIs for published versions

    types = {str(t) for t in (record.get("publicationTypes") or [])}
    venue = clean_text((record.get("journal") or {}).get("name")) or clean_text(record.get("venue"))
    if "Review" in types:
        pub_type, review = PublicationType.REVIEW, PeerReviewStatus.PUBLISHED_VENUE
    elif "Conference" in types:
        pub_type, review = PublicationType.CONFERENCE_PAPER, PeerReviewStatus.PUBLISHED_VENUE
    elif "JournalArticle" in types and not (arxiv_id and not doi):
        pub_type, review = PublicationType.JOURNAL_ARTICLE, PeerReviewStatus.PUBLISHED_VENUE
    elif arxiv_id and not doi:
        pub_type, review = PublicationType.PREPRINT, PeerReviewStatus.PREPRINT
    elif "Book" in types:
        pub_type, review = PublicationType.BOOK, PeerReviewStatus.UNKNOWN
    elif "Dataset" in types:
        pub_type, review = PublicationType.DATASET, PeerReviewStatus.UNKNOWN
    else:
        pub_type, review = PublicationType.OTHER, PeerReviewStatus.UNKNOWN

    identifiers: dict[str, str] = {"semanticscholar": str(native_id)}
    if arxiv_id:
        identifiers["arxiv"] = arxiv_id
    if external.get("PubMed"):
        identifiers["pmid"] = str(external["PubMed"])
    if external.get("PubMedCentral"):
        identifiers["pmcid"] = "PMC" + str(external["PubMedCentral"]).removeprefix("PMC")

    authors = [
        Author(name=name)
        for name in (
            clean_text(a.get("name")) for a in record.get("authors") or [] if isinstance(a, dict)
        )
        if name
    ]
    abstract = clean_text(record.get("abstract"))
    oa_pdf = (record.get("openAccessPdf") or {}).get("url") or None
    year = record.get("year") if isinstance(record.get("year"), int) else None
    url = record.get("url") or f"https://www.semanticscholar.org/paper/{native_id}"

    paper = Paper(
        key=paper_key(
            doi=doi,
            arxiv_id=arxiv_id,
            pmid=identifiers.get("pmid"),
            provider="semanticscholar",
            native_id=str(native_id),
            title=title,
        ),
        title=title,
        authors=authors,
        year=year,
        publication_date=record.get("publicationDate"),
        venue=venue,
        publication_type=pub_type,
        peer_review_status=review,
        doi=doi,
        url=f"https://doi.org/{doi}" if doi else url,
        open_access_url=oa_pdf,
        is_open_access=record.get("isOpenAccess"),
        citation_count=record.get("citationCount"),
        citation_source="Semantic Scholar",
        abstract=abstract,
        identifiers=identifiers,
        sources=["semanticscholar"],
        evidence_level=EvidenceLevel.ABSTRACT if abstract else EvidenceLevel.METADATA_ONLY,
    )
    paper.versions = [
        PaperVersion(
            provider="semanticscholar",
            publication_type=pub_type,
            year=year,
            doi=doi,
            url=paper.url,
            venue=venue,
        )
    ]
    return paper


class SemanticScholarProvider(AcademicProvider):
    name = "semanticscholar"
    label = "Semantic Scholar"
    coverage = "all fields"
    requires_key = True

    def unavailable_reason(self) -> str | None:
        if not self.settings.semantic_scholar_api_key:
            return "SEMANTIC_SCHOLAR_API_KEY is not set (keyless access is rate limited)"
        return None

    async def _fetch_page(
        self,
        query: str,
        filters: SearchFilters,
        cursor: str | None,
        size: int,
        use_cache: bool,
    ) -> tuple[list[Paper], str | None]:
        offset = int(cursor) if cursor else 0
        params: dict[str, str | int] = {
            "query": plain_query(query),
            "limit": size,
            "offset": offset,
            "fields": FIELDS,
        }
        if filters.year_from or filters.year_to:
            params["year"] = f"{filters.year_from or ''}-{filters.year_to or ''}"
        if filters.open_access_only:
            params["openAccessPdf"] = ""
        headers = {"x-api-key": self.settings.semantic_scholar_api_key or ""}
        _, data = await self.http.get_json(self.name, API_URL, params, headers, use_cache=use_cache)
        records = data.get("data") if isinstance(data, dict) else None
        if not isinstance(records, list):
            if isinstance(data, dict) and data.get("total") == 0:
                return [], None
            raise ProviderError(self.name, "malformed", "response has no 'data' list")
        papers = parse_records((r for r in records if isinstance(r, dict)), parse_paper, self.name)
        next_offset = data.get("next")
        return papers, (str(next_offset) if isinstance(next_offset, int) else None)
