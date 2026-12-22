"""Skill: duplicate detection and version association.

Input:  papers retrieved from several providers and queries.
Output: one Paper per work. Records that are the same work (same DOI, arXiv id,
        PubMed id, or same title and first author) are merged; a preprint and its
        published article become one entry whose ``versions`` lists both.
Failure handling: pure function. Short titles are never merged on title alone
(they also need the same first author; very short ones are not title-matched at
all), to avoid collapsing generic titles such as "Editorial".
"""

from __future__ import annotations

from papertrail.core.text import normalize_title, title_key
from papertrail.models.paper import (
    EvidenceLevel,
    Paper,
    PaperVersion,
    PeerReviewStatus,
    PublicationType,
)

MIN_TITLE_CHARS = 25
LONG_TITLE_CHARS = 45
_PRIMARY_TYPE_RANK = {
    PublicationType.JOURNAL_ARTICLE: 0,
    PublicationType.REVIEW: 0,
    PublicationType.CONFERENCE_PAPER: 1,  # a later journal article is the version of record
    PublicationType.BOOK_CHAPTER: 2,
    PublicationType.BOOK: 2,
    PublicationType.THESIS: 3,
    PublicationType.REPORT: 3,
    PublicationType.OTHER: 4,
    PublicationType.DATASET: 4,
    PublicationType.PREPRINT: 5,
}
_SOURCE_RANK = {"crossref": 0, "openalex": 1, "europepmc": 2, "semanticscholar": 3, "arxiv": 4}


def identity_keys(paper: Paper) -> list[str]:
    """Every key under which this record could match another record of the same work."""
    keys = []
    if paper.doi:
        keys.append(f"doi:{paper.doi}")
        if paper.doi.startswith("10.48550/arxiv."):
            keys.append(f"arxiv:{_strip_version(paper.doi.removeprefix('10.48550/arxiv.'))}")
    for name in ("arxiv", "pmid", "pmcid", "openalex"):
        value = paper.identifiers.get(name)
        if value:
            value = _strip_version(value.lower()) if name == "arxiv" else value.lower()
            keys.append(f"{name}:{value}")
    length = len(normalize_title(paper.title))
    title = title_key(paper.title)  # the same however a source spaces "Li15P4" or "GPT4"
    if length >= LONG_TITLE_CHARS:
        keys.append(f"title:{title}")  # long titles are distinctive on their own
    elif length >= MIN_TITLE_CHARS and paper.first_author_surname:
        keys.append(f"title:{title}|{paper.first_author_surname}")
    return keys


def _strip_version(arxiv_id: str) -> str:
    head, sep, tail = arxiv_id.rpartition("v")
    return head if sep and tail.isdigit() and head else arxiv_id


def deduplicate(papers: list[Paper]) -> list[Paper]:
    """Group records of the same work (union-find over identity keys) and merge each group."""
    parent = list(range(len(papers)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner: dict[str, int] = {}
    for index, paper in enumerate(papers):
        for key in identity_keys(paper):
            if key in owner:
                parent[find(index)] = find(owner[key])
            else:
                owner[key] = index

    groups: dict[int, list[Paper]] = {}
    for index, paper in enumerate(papers):
        groups.setdefault(find(index), []).append(paper)
    return [merge_group(group) for group in groups.values()]


def _primary_rank(paper: Paper) -> tuple[int, int, int]:
    return (
        _PRIMARY_TYPE_RANK.get(paper.publication_type, 4),
        0 if paper.doi else 1,
        min((_SOURCE_RANK.get(s, 9) for s in paper.sources), default=9),
    )


def merge_group(group: list[Paper]) -> Paper:
    """Merge records of one work. The published version wins; gaps are filled from the rest."""
    ordered = sorted(group, key=_primary_rank)
    merged = ordered[0].model_copy(deep=True)

    for other in ordered[1:]:
        if not merged.authors and other.authors:
            merged.authors = other.authors
        if len(other.abstract or "") > len(merged.abstract or ""):
            merged.abstract = other.abstract
        for field in ("venue", "publication_date", "language", "url", "open_access_url"):
            if getattr(merged, field) is None and getattr(other, field) is not None:
                setattr(merged, field, getattr(other, field))
        if (
            merged.doi is None
            and other.doi is not None
            and other.publication_type
            in (
                merged.publication_type,
                PublicationType.OTHER,
            )
        ):
            merged.doi = other.doi
        if merged.year is None:
            merged.year = other.year
        if other.is_open_access:
            merged.is_open_access = True
        elif merged.is_open_access is None:
            merged.is_open_access = other.is_open_access
        if other.is_retracted:
            merged.is_retracted = True
        # Impact data describes one version of a work. Reuse it only from a record of
        # the same version; otherwise it is looked up again for the merged paper's DOI.
        if merged.impact is None and other.impact is not None and other.doi == merged.doi:
            merged.impact = other.impact.model_copy()
        if (
            merged.peer_review_status is PeerReviewStatus.UNKNOWN
            and other.peer_review_status is PeerReviewStatus.PUBLISHED_VENUE
        ):
            merged.peer_review_status = other.peer_review_status
        if (other.citation_count or 0) > (merged.citation_count or -1):
            merged.citation_count = other.citation_count
            merged.citation_source = other.citation_source
        merged.outside_window = merged.outside_window and other.outside_window
        for name, value in other.identifiers.items():
            merged.identifiers.setdefault(name, value)
        for source in other.sources:
            if source not in merged.sources:
                merged.sources.append(source)
        for flag in other.flags:
            merged.add_flag(flag)

    merged.versions = _distinct_versions([v for paper in ordered for v in paper.versions])
    merged.evidence_level = (
        EvidenceLevel.ABSTRACT if merged.abstract else EvidenceLevel.METADATA_ONLY
    )

    years = sorted({v.year for v in merged.versions if v.year is not None})
    types = {v.publication_type for v in merged.versions}
    if PublicationType.PREPRINT in types and len(types) > 1:
        merged.add_flag("A preprint and a published version of this work were both found")
    elif len(years) > 1 and years[-1] - years[0] > 1:
        merged.add_flag(f"Sources disagree on the publication year ({years[0]} to {years[-1]})")
    return merged


def _distinct_versions(versions: list[PaperVersion]) -> list[PaperVersion]:
    seen: set[tuple[str, str | None, str | None]] = set()
    distinct = []
    for version in versions:
        signature = (version.provider, version.doi, version.url)
        if signature not in seen:
            seen.add(signature)
            distinct.append(version)
    return distinct
