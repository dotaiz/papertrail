"""OpenAlex (https://openalex.org): broad, cross-disciplinary scholarly index.

Works without a key on a small shared daily budget; a free key (OPENALEX_API_KEY)
raises the limits. Docs: https://help.openalex.org/how-to-use-the-api
"""

from __future__ import annotations

from typing import Any

from papertrail.core.errors import ProviderError
from papertrail.core.text import clean_text, normalize_doi
from papertrail.models.paper import (
    Author,
    EvidenceLevel,
    ImpactSignals,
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

API_URL = "https://api.openalex.org/works"
SELECT = (
    "id,doi,title,publication_year,publication_date,type,cited_by_count,is_retracted,language,"
    "primary_location,open_access,best_oa_location,ids,abstract_inverted_index,authorships,"
    "fwci,citation_normalized_percentile"
)
SOURCES_URL = "https://api.openalex.org/sources"
IMPACT_SELECT = "id,doi,cited_by_count,fwci,citation_normalized_percentile,primary_location"
MAX_ABSTRACT_WORDS = 1200

_TYPE_MAP = {
    "article": PublicationType.JOURNAL_ARTICLE,
    "data-paper": PublicationType.JOURNAL_ARTICLE,
    "software-paper": PublicationType.JOURNAL_ARTICLE,
    "conference-paper": PublicationType.CONFERENCE_PAPER,
    "review": PublicationType.REVIEW,
    "preprint": PublicationType.PREPRINT,
    "book": PublicationType.BOOK,
    "book-chapter": PublicationType.BOOK_CHAPTER,
    "dissertation": PublicationType.THESIS,
    "dataset": PublicationType.DATASET,
    "report": PublicationType.REPORT,
}
# OpenAlex record types that are notices or front matter, not research works.
_SKIP_TYPES = {
    "paratext",
    "peer-review",
    "supplementary-materials",
    "erratum",
    "retraction",
    "reference-entry",
    "book-review",
}


def abstract_from_inverted_index(index: object) -> str | None:
    """OpenAlex stores abstracts as {word: [positions]}; rebuild the text."""
    if not isinstance(index, dict) or not index:
        return None
    positions: list[tuple[int, str]] = []
    for word, places in index.items():
        if isinstance(word, str) and isinstance(places, list):
            positions.extend((p, word) for p in places if isinstance(p, int))
    if not positions:
        return None
    positions.sort()
    return clean_text(" ".join(word for _, word in positions[:MAX_ABSTRACT_WORDS]))


def _number(value: object) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def impact_from_work(work: dict[str, Any]) -> ImpactSignals:
    """Citation and venue indicators exactly as OpenAlex reports them (no level yet)."""
    percentile = work.get("citation_normalized_percentile")
    percentile = percentile if isinstance(percentile, dict) else {}
    location = work.get("primary_location")
    source = (location.get("source") if isinstance(location, dict) else None) or {}
    source = source if isinstance(source, dict) else {}
    share = _number(percentile.get("value"))
    top_1, top_10 = percentile.get("is_in_top_1_percent"), percentile.get("is_in_top_10_percent")
    core = source.get("is_core")
    cited = work.get("cited_by_count")
    return ImpactSignals(
        citation_percentile=round(share * 100, 1) if share is not None else None,
        fwci=_number(work.get("fwci")),
        top_1_percent=top_1 if isinstance(top_1, bool) else None,
        top_10_percent=top_10 if isinstance(top_10, bool) else None,
        record_citations=cited if isinstance(cited, int) and not isinstance(cited, bool) else None,
        venue_id=str(source.get("id") or "").rsplit("/", 1)[-1] or None,
        venue_type=source.get("type") if isinstance(source.get("type"), str) else None,
        venue_core_listed=core if isinstance(core, bool) else None,
    )


def parse_work(work: dict[str, Any]) -> Paper | None:
    title = clean_text(work.get("title"))
    if not title:
        return None
    location = work.get("primary_location") or {}
    source = location.get("source") or {}
    source_type = source.get("type")
    raw_type = work.get("type") or ""
    if raw_type in _SKIP_TYPES:
        return None

    pub_type = _TYPE_MAP.get(raw_type, PublicationType.OTHER)
    if pub_type is PublicationType.JOURNAL_ARTICLE:
        if source_type == "conference":
            pub_type = PublicationType.CONFERENCE_PAPER
        elif source_type == "repository" and location.get("version") == "submittedVersion":
            pub_type = PublicationType.PREPRINT

    if pub_type is PublicationType.PREPRINT:
        review = PeerReviewStatus.PREPRINT
    elif pub_type is PublicationType.CONFERENCE_PAPER or (
        source_type == "journal"
        and pub_type in {PublicationType.JOURNAL_ARTICLE, PublicationType.REVIEW}
    ):
        review = PeerReviewStatus.PUBLISHED_VENUE
    else:
        review = PeerReviewStatus.UNKNOWN

    ids = work.get("ids") or {}
    identifiers: dict[str, str] = {}
    openalex_id = str(work.get("id") or "").rsplit("/", 1)[-1]
    if openalex_id:
        identifiers["openalex"] = openalex_id
    if ids.get("pmid"):
        identifiers["pmid"] = str(ids["pmid"]).rstrip("/").rsplit("/", 1)[-1]
    if ids.get("pmcid"):
        identifiers["pmcid"] = "PMC" + str(ids["pmcid"]).rstrip("/").rsplit("/", 1)[
            -1
        ].removeprefix("PMC")
    arxiv_id = None
    if ids.get("arxiv"):
        arxiv_id = str(ids["arxiv"]).rstrip("/").rsplit("/abs/", 1)[-1]
        identifiers["arxiv"] = arxiv_id

    authors = []
    for entry in work.get("authorships") or []:
        person = entry.get("author") or {}
        name = clean_text(person.get("display_name"))
        if name:
            orcid = person.get("orcid")
            authors.append(
                Author(name=name, orcid=str(orcid).rsplit("/", 1)[-1] if orcid else None)
            )

    doi = normalize_doi(work.get("doi"))
    open_access = work.get("open_access") or {}
    abstract = abstract_from_inverted_index(work.get("abstract_inverted_index"))
    year = work.get("publication_year")
    venue = clean_text(source.get("display_name"))
    url = location.get("landing_page_url") or (f"https://doi.org/{doi}" if doi else work.get("id"))

    paper = Paper(
        key=paper_key(
            doi=doi,
            arxiv_id=arxiv_id,
            pmid=identifiers.get("pmid"),
            provider="openalex",
            native_id=openalex_id,
            title=title,
        ),
        title=title,
        authors=authors,
        year=year if isinstance(year, int) else None,
        publication_date=work.get("publication_date"),
        venue=venue,
        publication_type=pub_type,
        peer_review_status=review,
        doi=doi,
        url=url,
        open_access_url=open_access.get("oa_url"),
        is_open_access=open_access.get("is_oa"),
        citation_count=work.get("cited_by_count"),
        citation_source="OpenAlex",
        abstract=abstract,
        language=work.get("language"),
        identifiers=identifiers,
        sources=["openalex"],
        is_retracted=bool(work.get("is_retracted"))
        if work.get("is_retracted") is not None
        else None,
        evidence_level=EvidenceLevel.ABSTRACT if abstract else EvidenceLevel.METADATA_ONLY,
        impact=impact_from_work(work),
    )
    paper.versions = [
        PaperVersion(
            provider="openalex",
            publication_type=pub_type,
            year=paper.year,
            doi=doi,
            url=url,
            venue=venue,
        )
    ]
    return paper


class OpenAlexProvider(AcademicProvider):
    name = "openalex"
    label = "OpenAlex"
    coverage = "all fields: journal articles, conference papers, books and preprints"

    def _headers(self) -> dict[str, str]:
        key = self.settings.openalex_api_key
        return {"Authorization": f"Bearer {key}"} if key else {}

    async def _fetch_page(
        self,
        query: str,
        filters: SearchFilters,
        cursor: str | None,
        size: int,
        use_cache: bool,
    ) -> tuple[list[Paper], str | None]:
        page = int(cursor) if cursor else 1
        filter_parts = []
        if filters.year_from:
            filter_parts.append(f"from_publication_date:{filters.year_from}-01-01")
        if filters.year_to:
            filter_parts.append(f"to_publication_date:{filters.year_to}-12-31")
        if filters.open_access_only:
            filter_parts.append("is_oa:true")
        params: dict[str, str | int] = {
            "search": plain_query(query),
            "per_page": size,
            "page": page,
            "select": SELECT,
        }
        if filter_parts:
            params["filter"] = ",".join(filter_parts)
        papers = await self._request(params, use_cache)
        return papers, (str(page + 1) if len(papers) == size else None)

    async def search_foundational(
        self, query: str, before_year: int, limit: int, *, use_cache: bool = True
    ) -> list[Paper]:
        """Most-cited works matching the query in title/abstract, published before the window."""
        params: dict[str, str | int] = {
            "filter": (
                f"title_and_abstract.search:{plain_query(query, max_words=8)},"
                f"to_publication_date:{before_year - 1}-12-31"
            ),
            "sort": "cited_by_count:desc",
            "per_page": limit,
            "select": SELECT,
        }
        return await self._request(params, use_cache)

    async def lookup_impact(
        self, dois: list[str], *, use_cache: bool = True
    ) -> dict[str, tuple[ImpactSignals, int | None]]:
        """Impact signals and citation counts for up to 100 DOIs. Keyed by bare lower-case DOI."""
        if not dois:
            return {}
        params: dict[str, str | int] = {
            "filter": "doi:" + "|".join(dois),
            "per_page": 100,
            "select": IMPACT_SELECT,
        }
        found: dict[str, tuple[ImpactSignals, int | None]] = {}
        for work in await self._results(API_URL, params, use_cache):
            doi = normalize_doi(work.get("doi"))
            if not doi:
                continue
            cited = work.get("cited_by_count")
            count = cited if isinstance(cited, int) and not isinstance(cited, bool) else None
            known = found.get(doi)
            # OpenAlex occasionally holds two works under one DOI; the better-cited one
            # is the record people actually cite.
            if known is None or (count or 0) > (known[1] or 0):
                found[doi] = (impact_from_work(work), count)
        return found

    async def lookup_venue_citedness(
        self, source_ids: list[str], *, use_cache: bool = True
    ) -> dict[str, float]:
        """Two-year mean citedness (an impact-factor-style rate) for up to 100 venues."""
        if not source_ids:
            return {}
        params: dict[str, str | int] = {
            "filter": "openalex:" + "|".join(source_ids),
            "per_page": 100,
            "select": "id,summary_stats",
        }
        rates: dict[str, float] = {}
        for source in await self._results(SOURCES_URL, params, use_cache):
            stats = source.get("summary_stats")
            rate = _number(stats.get("2yr_mean_citedness")) if isinstance(stats, dict) else None
            source_id = str(source.get("id") or "").rsplit("/", 1)[-1]
            if source_id and rate is not None:
                rates[source_id] = rate
        return rates

    async def _results(
        self, url: str, params: dict[str, str | int], use_cache: bool
    ) -> list[dict[str, Any]]:
        _, data = await self.http.get_json(
            self.name, url, params, self._headers(), use_cache=use_cache
        )
        results = data.get("results") if isinstance(data, dict) else None
        if not isinstance(results, list):
            raise ProviderError(self.name, "malformed", "response has no 'results' list")
        return [item for item in results if isinstance(item, dict)]

    async def _request(self, params: dict[str, str | int], use_cache: bool) -> list[Paper]:
        _, data = await self.http.get_json(
            self.name, API_URL, params, self._headers(), use_cache=use_cache
        )
        results = data.get("results") if isinstance(data, dict) else None
        if not isinstance(results, list):
            raise ProviderError(self.name, "malformed", "response has no 'results' list")
        return parse_records((w for w in results if isinstance(w, dict)), parse_work, self.name)
