"""Crossref (https://www.crossref.org): the DOI registration agency for most journals.

No key needed. Set CONTACT_EMAIL to join Crossref's "polite" pool.
Docs: https://www.crossref.org/documentation/retrieve-metadata/rest-api/
"""

from __future__ import annotations

from typing import Any

from papertrail.core.errors import ProviderError
from papertrail.core.http import USER_AGENT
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

API_URL = "https://api.crossref.org/works"
LOOKUP_ATTEMPTS = 5
SELECT = (
    "DOI,title,author,issued,container-title,type,is-referenced-by-count,abstract,URL,"
    "update-to,updated-by,publisher"
)

_TYPE_MAP = {
    "journal-article": PublicationType.JOURNAL_ARTICLE,
    "proceedings-article": PublicationType.CONFERENCE_PAPER,
    "posted-content": PublicationType.PREPRINT,
    "book-chapter": PublicationType.BOOK_CHAPTER,
    "book": PublicationType.BOOK,
    "edited-book": PublicationType.BOOK,
    "monograph": PublicationType.BOOK,
    "reference-book": PublicationType.BOOK,
    "dissertation": PublicationType.THESIS,
    "dataset": PublicationType.DATASET,
    "report": PublicationType.REPORT,
}
# Crossref record types that are containers or notices, not research works.
_SKIP_TYPES = {
    "journal",
    "journal-issue",
    "journal-volume",
    "proceedings",
    "proceedings-series",
    "book-series",
    "book-set",
    "component",
    "grant",
    "peer-review",
    "report-series",
    "standard",
    "database",
}
_RETRACTION_TYPES = {"retraction", "withdrawal", "removal"}


def update_notices(item: dict[str, Any]) -> tuple[bool, list[str]]:
    """Read Crossref update metadata. Returns (is_retracted, human-readable flags)."""
    retracted = False
    flags: list[str] = []
    for update in item.get("updated-by") or []:
        if not isinstance(update, dict):
            continue
        kind = str(update.get("type") or "update").lower()
        notice = update.get("DOI")
        if kind in _RETRACTION_TYPES:
            retracted = True
            flags.append(f"Retracted or withdrawn according to Crossref (notice DOI: {notice})")
        else:
            flags.append(
                f"Crossref records a {kind.replace('_', ' ')} for this work (DOI: {notice})"
            )
    for update in item.get("update-to") or []:
        if isinstance(update, dict):
            kind = str(update.get("type") or "update").lower().replace("_", " ")
            flags.append(f"This record is a {kind} notice for DOI {update.get('DOI')}")
    return retracted, flags


def parse_item(item: dict[str, Any]) -> Paper | None:
    raw_type = str(item.get("type") or "")
    if raw_type in _SKIP_TYPES:
        return None
    titles = item.get("title") or []
    title = clean_text(titles[0] if titles else None)
    doi = normalize_doi(item.get("DOI"))
    if not title or not doi:
        return None

    pub_type = _TYPE_MAP.get(raw_type, PublicationType.OTHER)
    if pub_type is PublicationType.PREPRINT:
        review = PeerReviewStatus.PREPRINT
    elif pub_type in {PublicationType.JOURNAL_ARTICLE, PublicationType.CONFERENCE_PAPER}:
        review = PeerReviewStatus.PUBLISHED_VENUE
    else:
        review = PeerReviewStatus.UNKNOWN

    authors = []
    for person in item.get("author") or []:
        if not isinstance(person, dict):
            continue
        name = " ".join(p for p in (person.get("given"), person.get("family")) if p) or person.get(
            "name"
        )
        name = clean_text(name)
        if name:
            orcid = person.get("ORCID")
            authors.append(
                Author(name=name, orcid=str(orcid).rsplit("/", 1)[-1] if orcid else None)
            )

    year = None
    date_parts = (item.get("issued") or {}).get("date-parts") or []
    publication_date = None
    if date_parts and date_parts[0] and isinstance(date_parts[0][0], int):
        year = date_parts[0][0]
        publication_date = "-".join(
            f"{part:02d}" for part in date_parts[0] if isinstance(part, int)
        )

    containers = item.get("container-title") or []
    venue = clean_text(containers[0] if containers else None)
    abstract = clean_text(item.get("abstract"))
    if abstract and abstract.lower().startswith("abstract "):
        abstract = abstract[9:]
    retracted, flags = update_notices(item)
    url = f"https://doi.org/{doi}"

    paper = Paper(
        key=paper_key(doi=doi, provider="crossref", native_id=doi, title=title),
        title=title,
        authors=authors,
        year=year,
        publication_date=publication_date,
        venue=venue,
        publication_type=pub_type,
        peer_review_status=review,
        doi=doi,
        url=url,
        citation_count=item.get("is-referenced-by-count"),
        citation_source="Crossref",
        abstract=abstract,
        sources=["crossref"],
        is_retracted=True if retracted else None,
        flags=flags,
        evidence_level=EvidenceLevel.ABSTRACT if abstract else EvidenceLevel.METADATA_ONLY,
    )
    paper.versions = [
        PaperVersion(
            provider="crossref", publication_type=pub_type, year=year, doi=doi, url=url, venue=venue
        )
    ]
    return paper


class CrossrefProvider(AcademicProvider):
    name = "crossref"
    label = "Crossref"
    coverage = "all fields: the DOI registry for most published work"

    def _headers(self) -> dict[str, str]:
        """Crossref gives better service to clients that name a contact address.

        It reads the address from the User-Agent header as well as from a "mailto"
        parameter. The header keeps it out of URLs, and so out of logs.
        """
        if not self.settings.contact_email:
            return {}
        return {"User-Agent": f"{USER_AGENT} (mailto:{self.settings.contact_email})"}

    async def _fetch_page(
        self,
        query: str,
        filters: SearchFilters,
        cursor: str | None,
        size: int,
        use_cache: bool,
    ) -> tuple[list[Paper], str | None]:
        offset = int(cursor) if cursor else 0
        filter_parts = []
        if filters.year_from:
            filter_parts.append(f"from-pub-date:{filters.year_from}-01-01")
        if filters.year_to:
            filter_parts.append(f"until-pub-date:{filters.year_to}-12-31")
        params: dict[str, str | int] = {
            "query.bibliographic": plain_query(query),
            "rows": size,
            "offset": offset,
            "select": SELECT,
        }
        if filter_parts:
            params["filter"] = ",".join(filter_parts)
        items = await self._items(params, use_cache)
        papers = parse_records(items, parse_item, self.name)
        return papers, (str(offset + size) if len(items) == size else None)

    async def lookup_dois(self, dois: list[str], *, use_cache: bool = True) -> dict[str, Paper]:
        """Fetch registry metadata for several DOIs in one request. Keyed by bare DOI."""
        if not dois:
            return {}
        params: dict[str, str | int] = {
            "filter": ",".join(f"doi:{doi}" for doi in dois),
            "rows": len(dois),
            "select": SELECT,
        }
        # Verification is worth waiting for: a refused lookup would leave up to 20 papers
        # unconfirmed, so this request gets more attempts than a search does.
        items = await self._items(params, use_cache, max_attempts=LOOKUP_ATTEMPTS)
        return {p.doi: p for p in parse_records(items, parse_item, self.name) if p.doi}

    async def _items(
        self, params: dict[str, str | int], use_cache: bool, max_attempts: int | None = None
    ) -> list[dict[str, Any]]:
        _, data = await self.http.get_json(
            self.name,
            API_URL,
            params,
            self._headers(),
            use_cache=use_cache,
            max_attempts=max_attempts,
        )
        message = data.get("message") if isinstance(data, dict) else None
        items = message.get("items") if isinstance(message, dict) else None
        if not isinstance(items, list):
            raise ProviderError(self.name, "malformed", "response has no 'items' list")
        return [item for item in items if isinstance(item, dict)]
