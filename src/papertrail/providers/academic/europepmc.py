"""Europe PMC (https://europepmc.org): life-science literature.

Indexes PubMed/MEDLINE, PubMed Central and life-science preprints, so PaperTrail
does not query PubMed separately. No key needed.
Docs: https://europepmc.org/RestfulWebService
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

API_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
_SKIP_SOURCES = {"PAT"}  # patents are not publications


def parse_result(result: dict[str, Any]) -> Paper | None:
    source = str(result.get("source") or "")
    native_id = str(result.get("id") or "")
    title = clean_text(result.get("title"))
    if not title or not native_id or source in _SKIP_SOURCES:
        return None
    if title.endswith(".") and not title.endswith(".."):
        title = title[:-1]

    pub_types = {
        str(t).lower() for t in ((result.get("pubTypeList") or {}).get("pubType") or []) if t
    }
    if source == "PPR" or "preprint" in pub_types:
        pub_type, review = PublicationType.PREPRINT, PeerReviewStatus.PREPRINT
    elif "review" in pub_types or "systematic review" in pub_types:
        pub_type, review = PublicationType.REVIEW, PeerReviewStatus.PUBLISHED_VENUE
    elif source in {"MED", "PMC"}:
        pub_type, review = PublicationType.JOURNAL_ARTICLE, PeerReviewStatus.PUBLISHED_VENUE
    else:
        pub_type, review = PublicationType.OTHER, PeerReviewStatus.UNKNOWN

    authors = []
    for person in (result.get("authorList") or {}).get("author") or []:
        if not isinstance(person, dict):
            continue
        full = " ".join(p for p in (person.get("firstName"), person.get("lastName")) if p)
        name = clean_text(full or person.get("fullName") or person.get("collectiveName"))
        if name:
            author_id = person.get("authorId") or {}
            orcid = author_id.get("value") if author_id.get("type") == "ORCID" else None
            authors.append(Author(name=name, orcid=orcid))

    identifiers: dict[str, str] = {"europepmc": f"{source}/{native_id}"}
    if result.get("pmid"):
        identifiers["pmid"] = str(result["pmid"])
    if result.get("pmcid"):
        identifiers["pmcid"] = str(result["pmcid"])

    doi = normalize_doi(result.get("doi"))
    year_text = str(result.get("pubYear") or "")
    year = int(year_text) if year_text.isdigit() else None
    journal = ((result.get("journalInfo") or {}).get("journal") or {}).get("title")
    venue = clean_text(journal) or (
        clean_text((result.get("bookOrReportDetails") or {}).get("publisher"))
        if pub_type is PublicationType.PREPRINT
        else None
    )
    abstract = clean_text(result.get("abstractText"))
    url = f"https://europepmc.org/article/{source}/{native_id}"

    oa_url = None
    for link in (result.get("fullTextUrlList") or {}).get("fullTextUrl") or []:
        if isinstance(link, dict) and link.get("availabilityCode") in {"OA", "F"}:
            oa_url = link.get("url")
            if link.get("documentStyle") == "pdf":
                break

    flags = []
    retracted: bool | None = None
    if "retracted publication" in pub_types:
        retracted = True
        flags.append("Marked as a retracted publication in Europe PMC")
    if "retraction of publication" in pub_types:
        flags.append("This record is a retraction notice")
    if "published erratum" in pub_types:
        flags.append("This record is a published erratum")

    is_oa = str(result.get("isOpenAccess") or "").upper() == "Y"
    paper = Paper(
        key=paper_key(
            doi=doi,
            pmid=identifiers.get("pmid"),
            provider="europepmc",
            native_id=f"{source}/{native_id}",
            title=title,
        ),
        title=title,
        authors=authors,
        year=year,
        publication_date=result.get("firstPublicationDate"),
        venue=venue,
        publication_type=pub_type,
        peer_review_status=review,
        doi=doi,
        url=url,
        open_access_url=oa_url,
        is_open_access=True if is_oa else (True if oa_url else None),
        citation_count=result.get("citedByCount"),
        citation_source="Europe PMC",
        abstract=abstract,
        identifiers=identifiers,
        sources=["europepmc"],
        is_retracted=retracted,
        flags=flags,
        evidence_level=EvidenceLevel.ABSTRACT if abstract else EvidenceLevel.METADATA_ONLY,
    )
    paper.versions = [
        PaperVersion(
            provider="europepmc",
            publication_type=pub_type,
            year=year,
            doi=doi,
            url=url,
            venue=venue,
        )
    ]
    return paper


class EuropePMCProvider(AcademicProvider):
    name = "europepmc"
    label = "Europe PMC"
    coverage = (
        "life sciences and medicine, including everything in PubMed: biology, biomedicine, "
        "clinical research, pharmacology and drug discovery, bioinformatics, public health, "
        "and bioRxiv and medRxiv preprints"
    )

    async def _fetch_page(
        self,
        query: str,
        filters: SearchFilters,
        cursor: str | None,
        size: int,
        use_cache: bool,
    ) -> tuple[list[Paper], str | None]:
        expression = f"({plain_query(query)})"
        if filters.year_from or filters.year_to:
            expression += (
                f" AND PUB_YEAR:[{filters.year_from or 1800} TO {filters.year_to or 2100}]"
            )
        if filters.open_access_only:
            expression += " AND OPEN_ACCESS:y"
        params: dict[str, str | int] = {
            "query": expression,
            "format": "json",
            "resultType": "core",
            "pageSize": size,
            "cursorMark": cursor or "*",
        }
        _, data = await self.http.get_json(self.name, API_URL, params, use_cache=use_cache)
        result_list = data.get("resultList") if isinstance(data, dict) else None
        results = result_list.get("result") if isinstance(result_list, dict) else None
        if not isinstance(results, list):
            raise ProviderError(self.name, "malformed", "response has no result list")
        papers = parse_records((r for r in results if isinstance(r, dict)), parse_result, self.name)
        next_cursor = data.get("nextCursorMark")
        has_more = len(results) == size and next_cursor and next_cursor != (cursor or "*")
        return papers, (str(next_cursor) if has_more else None)
