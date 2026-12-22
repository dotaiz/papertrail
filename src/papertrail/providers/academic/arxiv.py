"""arXiv (https://arxiv.org): preprints in physics, maths, computer science and more.

No key needed. The API terms ask for at most one request every three seconds
on a single connection; the shared HTTP client enforces that.
Docs: https://info.arxiv.org/help/api/user-manual.html
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET  # noqa: S405 - input is checked for DTDs before parsing

from papertrail.core.text import clean_text, normalize_doi, tokenize
from papertrail.models.paper import (
    STATED_DOI,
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

API_URL = "https://export.arxiv.org/api/query"
ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV = "{http://arxiv.org/schemas/atom}"
_ID_RE = re.compile(r"arxiv\.org/abs/(?P<id>.+?)(?:v(?P<version>\d+))?$")


def build_search_query(query: str, filters: SearchFilters) -> str:
    """Translate free text into arXiv query syntax.

    Short queries require every term; longer ones match any term and rely on
    arXiv's relevance ordering, so a long query does not return nothing.
    """
    terms = list(dict.fromkeys(tokenize(plain_query(query), split_unspaced=False)))[:8]
    if not terms:
        terms = plain_query(query).lower().split()[:8]
    joiner = " AND " if len(terms) <= 4 else " OR "
    expression = "(" + joiner.join(f"all:{term}" for term in terms) + ")"
    if filters.year_from or filters.year_to:
        start = f"{filters.year_from or 1991}01010000"
        end = f"{filters.year_to or 2100}12312359"
        expression += f" AND submittedDate:[{start} TO {end}]"
    return expression


def parse_feed(xml_text: str) -> list[Paper]:
    """Parse an arXiv Atom feed into papers. Raises ValueError on malformed input."""
    if "<!DOCTYPE" in xml_text or "<!ENTITY" in xml_text:
        raise ValueError("unexpected DTD in arXiv response")
    try:
        root = ET.fromstring(xml_text)  # noqa: S314 - DTDs rejected above
    except ET.ParseError as exc:
        raise ValueError("arXiv response is not valid XML") from exc
    if root.tag != f"{ATOM}feed":
        raise ValueError("arXiv response is not an Atom feed")
    return parse_records(root.findall(f"{ATOM}entry"), parse_entry, "arxiv")


def parse_entry(entry: ET.Element) -> Paper | None:
    title = clean_text(entry.findtext(f"{ATOM}title"))
    match = _ID_RE.search(entry.findtext(f"{ATOM}id") or "")
    if not title or not match or title.lower() == "error":
        return None
    arxiv_id = match.group("id")
    published = entry.findtext(f"{ATOM}published") or ""
    year = int(published[:4]) if published[:4].isdigit() else None
    authors = [
        Author(name=name)
        for name in (clean_text(a.findtext(f"{ATOM}name")) for a in entry.findall(f"{ATOM}author"))
        if name
    ]
    abstract = clean_text(entry.findtext(f"{ATOM}summary"))
    published_doi = normalize_doi(entry.findtext(f"{ARXIV}doi"))
    journal_ref = clean_text(entry.findtext(f"{ARXIV}journal_ref"))
    url = f"https://arxiv.org/abs/{arxiv_id}"
    category = entry.find(f"{ARXIV}primary_category")

    identifiers = {"arxiv": arxiv_id}
    if category is not None and category.get("term"):
        identifiers["arxiv_category"] = str(category.get("term"))
    flags = []
    if published_doi:
        # The submitter typed this DOI in; arXiv does not check it. It is kept as a
        # statement about another record and is never used as this record's own DOI.
        identifiers[STATED_DOI] = published_doi
    if published_doi or journal_ref:
        where = ", ".join(filter(None, [journal_ref, published_doi and f"DOI {published_doi}"]))
        flags.append(
            f"The arXiv record names a published version of this preprint: {where} "
            "(as entered by the submitter)"
        )

    paper = Paper(
        key=paper_key(arxiv_id=arxiv_id, provider="arxiv", native_id=arxiv_id, title=title),
        title=title,
        authors=authors,
        year=year,
        publication_date=published[:10] or None,
        venue="arXiv",
        publication_type=PublicationType.PREPRINT,
        peer_review_status=PeerReviewStatus.PREPRINT,
        url=url,
        open_access_url=f"https://arxiv.org/pdf/{arxiv_id}",
        is_open_access=True,
        abstract=abstract,
        identifiers=identifiers,
        sources=["arxiv"],
        flags=flags,
        evidence_level=EvidenceLevel.ABSTRACT if abstract else EvidenceLevel.METADATA_ONLY,
    )
    paper.versions = [
        PaperVersion(
            provider="arxiv",
            publication_type=PublicationType.PREPRINT,
            year=year,
            url=url,
            venue="arXiv",
        )
    ]
    return paper


class ArxivProvider(AcademicProvider):
    name = "arxiv"
    label = "arXiv"
    coverage = (
        "preprints in physics, mathematics, computer science and machine learning, statistics, "
        "electrical engineering, quantitative biology, quantitative finance and economics"
    )

    async def _fetch_page(
        self,
        query: str,
        filters: SearchFilters,
        cursor: str | None,
        size: int,
        use_cache: bool,
    ) -> tuple[list[Paper], str | None]:
        start = int(cursor) if cursor else 0
        params: dict[str, str | int] = {
            "search_query": build_search_query(query, filters),
            "start": start,
            "max_results": size,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        _, papers = await self.http.get_parsed(
            self.name,
            API_URL,
            params,
            parse=parse_feed,
            what="arXiv data (an Atom feed without a DTD)",
            use_cache=use_cache,
        )
        return papers, (str(start + size) if len(papers) == size else None)
