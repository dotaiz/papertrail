"""Skill: duplicate detection and version association.

Input:  papers retrieved from several providers and queries.
Output: one Paper per work, in two steps.

        1. Records that share an identifier (DOI, arXiv id, PubMed id, OpenAlex id)
           are one record seen through several sources, and are merged.
        2. What is left is compared by title. Two entries with the same title are
           taken as versions of one work, typically a preprint and its published
           article, if the first author of one is among the authors of the other.
           So are a preprint and the article its arXiv record names as the published
           version, on the same condition. They become one entry whose ``versions``
           lists both.

        An entry built in step 2 shows the published version. What it takes from the
        other version is limited and marked: an abstract only if the published record
        came without one (with a flag saying so), and an open-access link.
Failure handling: pure function. A title never merges two records on its own, and
titles too short to be distinctive ("Editorial") are not compared at all, so two
different works are not collapsed into one. The cost is that the same work can
appear twice when its sources write the author names too differently to compare
(one in Chinese characters and one romanised, for example).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from papertrail.core.text import normalize_title, title_key
from papertrail.models.paper import (
    MATCHED_BY_STATED_DOI,
    MATCHED_BY_TITLE,
    STATED_DOI,
    EvidenceLevel,
    Paper,
    PaperVersion,
    PeerReviewStatus,
    PublicationType,
)

MIN_TITLE_CHARS = 25
MAX_AUTHORS_COMPARED = 200
_HOW = {
    MATCHED_BY_TITLE: "matched by title and author",
    MATCHED_BY_STATED_DOI: (
        "named as the published version by the preprint record, with a matching author"
    ),
}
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
    """The identifiers under which this record is the same record as another."""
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
    return keys


def version_keys(paper: Paper) -> list[tuple[str, str]]:
    """Keys under which this record may be another version of the same work.

    Each comes with the way the match was made. None of them is enough alone: the
    two records must share an author as well.
    """
    keys = []
    if len(normalize_title(paper.title)) >= MIN_TITLE_CHARS:
        # title_key is the same however a source spaces "Li15P4" or "GPT4"
        keys.append((f"title:{title_key(paper.title)}", MATCHED_BY_TITLE))
    for doi in (paper.doi, paper.identifiers.get(STATED_DOI)):
        if doi:
            keys.append((f"stated:{doi}", MATCHED_BY_STATED_DOI))
    return keys


def _strip_version(arxiv_id: str) -> str:
    head, sep, tail = arxiv_id.rpartition("v")
    return head if sep and tail.isdigit() and head else arxiv_id


Name = tuple[str, ...]


def _name(text: str) -> Name:
    return tuple(normalize_title(text).split())


def same_name(a: Name, b: Name) -> bool:
    """Whether two spellings can be one person's name.

    Sources order and abbreviate names differently ("Ada M. Example", "Example, A.",
    "EXAMPLE Ada"), so order is ignored and an initial stands for any word it begins.
    Every part of the shorter spelling must find a partner in the longer one, and at
    least one whole word must be shared. "Wei Zhang" and "Wei Liu" are two people.
    """
    short, long = sorted((a, b), key=len)
    left = list(long)
    whole_word = False
    for part in sorted(short, key=len, reverse=True):  # whole words choose before initials
        partner = part if part in left else None
        if partner is None:
            partner = next(
                (
                    other
                    for other in left
                    if (len(part) == 1 and other.startswith(part))
                    or (len(other) == 1 and part.startswith(other))
                ),
                None,
            )
        if partner is None:
            return False
        left.remove(partner)
        whole_word = whole_word or (partner == part and len(part) > 1)
    return whole_word


class _People:
    """The authors of one entry, as each of its sources spells them."""

    def __init__(self, records: list[Paper]) -> None:
        self.first = [_name(p.authors[0].name) for p in records if p.authors]
        self.everyone = [
            _name(author.name) for p in records for author in p.authors[:MAX_AUTHORS_COMPARED]
        ]

    def shares_an_author_with(self, other: _People) -> bool:
        """The first author of one entry is among the authors of the other."""
        return any(
            same_name(lead, name)
            for mine, theirs in ((self, other), (other, self))
            for lead in mine.first
            for name in theirs.everyone
        )


class _Groups:
    """Union-find over list positions."""

    def __init__(self, size: int) -> None:
        self._parent = list(range(size))

    def find(self, i: int) -> int:
        while self._parent[i] != i:
            self._parent[i] = self._parent[self._parent[i]]
            i = self._parent[i]
        return i

    def join(self, a: int, b: int) -> None:
        self._parent[self.find(a)] = self.find(b)

    def members(self) -> list[list[int]]:
        groups: dict[int, list[int]] = {}
        for index in range(len(self._parent)):
            groups.setdefault(self.find(index), []).append(index)
        return list(groups.values())


def _by_identifier(papers: list[Paper], keys: Callable[[Paper], Iterable[str]]) -> list[list[int]]:
    groups = _Groups(len(papers))
    owner: dict[str, int] = {}
    for index, paper in enumerate(papers):
        for key in keys(paper):
            if key in owner:
                groups.join(index, owner[key])
            else:
                owner[key] = index
    return groups.members()


def deduplicate(papers: list[Paper]) -> list[Paper]:
    """One entry per work: merge shared identifiers, then associate versions."""
    # 1. The same record from several sources.
    clusters = [[papers[i] for i in group] for group in _by_identifier(papers, identity_keys)]
    works = [merge_group(cluster) for cluster in clusters]
    people = [_People(cluster) for cluster in clusters]

    # 2. Versions of one work: same title or a stated published DOI, and a shared author.
    candidates: dict[str, list[tuple[int, str]]] = {}
    for index, cluster in enumerate(clusters):
        seen: set[str] = set()
        for paper in cluster:
            for key, how in version_keys(paper):
                if key not in seen:
                    seen.add(key)
                    candidates.setdefault(key, []).append((index, how))
    groups = _Groups(len(works))
    how_matched: dict[frozenset[int], str] = {}
    for entries in candidates.values():
        for position, (a, how) in enumerate(entries):
            for b, _ in entries[position + 1 :]:
                if people[a].shares_an_author_with(people[b]):
                    groups.join(a, b)
                    how_matched.setdefault(frozenset((a, b)), how)

    merged = []
    for group in groups.members():
        if len(group) == 1:
            merged.append(works[group[0]])
            continue
        ordered = sorted(group, key=lambda i: _primary_rank(works[i]))
        primary = ordered[0]
        others = [
            (works[i], how_matched.get(frozenset((primary, i)), MATCHED_BY_TITLE))
            for i in ordered[1:]
        ]
        merged.append(merge_versions(works[primary], others))
    return merged


def _primary_rank(paper: Paper, publication_type: PublicationType | None = None) -> tuple[int, ...]:
    return (
        _PRIMARY_TYPE_RANK.get(publication_type or paper.publication_type, 4),
        0 if paper.doi else 1,
        min((_SOURCE_RANK.get(s, 9) for s in paper.sources), default=9),
    )


def _flag_versions(merged: Paper) -> None:
    years = sorted({v.year for v in merged.versions if v.year is not None})
    types = {v.publication_type for v in merged.versions}
    if PublicationType.PREPRINT in types and len(types) > 1:
        merged.add_flag("A preprint and a published version of this work were both found")
    elif len(years) > 1 and years[-1] - years[0] > 1:
        merged.add_flag(f"Sources disagree on the publication year ({years[0]} to {years[-1]})")


def merge_group(group: list[Paper]) -> Paper:
    """Merge records that share an identifier. The published one wins; gaps are filled."""
    # Two sources can type one DOI differently (a proceedings paper that an index calls
    # an article). For the same DOI the registry's type is the one to go by.
    registry_type = {p.doi: p.publication_type for p in group if p.doi and "crossref" in p.sources}
    ordered = sorted(
        group, key=lambda p: _primary_rank(p, registry_type.get(p.doi) if p.doi else None)
    )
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
    _flag_versions(merged)
    return merged


def merge_versions(primary: Paper, others: list[tuple[Paper, str]]) -> Paper:
    """Attach other versions of a work to the entry for its best version.

    ``others`` pairs each version with how it was matched. Nothing here rests on a
    shared identifier, so the entry keeps its own title, authors, venue, DOI and
    identifiers, and whatever it borrows is said out loud.
    """
    merged = primary.model_copy(deep=True)
    versions = list(merged.versions)
    for other, how in others:
        source = ", ".join(other.sources) or "another source"
        if not merged.abstract and other.abstract:
            merged.abstract = other.abstract
            merged.add_flag(
                f"The abstract comes from another record of this work ({source}; {_HOW[how]}), "
                "because the record shown here has none"
            )
        if merged.open_access_url is None and other.open_access_url is not None:
            merged.open_access_url = other.open_access_url
        if other.is_open_access and merged.open_access_url is not None:
            merged.is_open_access = True
        if merged.url is None:
            merged.url = other.url
        if merged.year is None:
            merged.year = other.year
        if merged.language is None:
            merged.language = other.language
        if other.is_retracted and not merged.is_retracted:
            merged.add_flag(
                f"Another record of this work ({source}) is marked as retracted; check which "
                "version the retraction applies to"
            )
        if (other.citation_count or 0) > (merged.citation_count or -1):
            merged.citation_count = other.citation_count
            merged.citation_source = other.citation_source
        merged.outside_window = merged.outside_window and other.outside_window
        for name in other.sources:
            if name not in merged.sources:
                merged.sources.append(name)
        for flag in other.flags:
            merged.add_flag(flag)
        versions += [v.model_copy(update={"matched_by": how}) for v in other.versions]

    merged.versions = _distinct_versions(versions)
    merged.evidence_level = (
        EvidenceLevel.ABSTRACT if merged.abstract else EvidenceLevel.METADATA_ONLY
    )
    _flag_versions(merged)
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
