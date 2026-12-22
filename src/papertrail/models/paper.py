"""Typed data models for publications.

Everything in ``Paper`` except ``relevance`` and ``analysis`` comes from an
academic data provider. The LLM never writes bibliographic metadata.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, field_validator

from papertrail.core.text import http_url, normalize_doi

# Far beyond anything a real record needs; a record that exceeds them is broken or hostile.
MAX_TITLE_CHARS = 1000
MAX_VENUE_CHARS = 500
MAX_NAME_CHARS = 300
MAX_ABSTRACT_CHARS = 20_000


# How a record was tied to the entry it is listed under (PaperVersion.matched_by).
MATCHED_BY_IDENTIFIER = "identifier"  # shares a DOI, arXiv id, PubMed id or OpenAlex id
MATCHED_BY_TITLE = "title"  # same title, and the first authors agree
MATCHED_BY_STATED_DOI = "stated-doi"  # a preprint names this DOI as its article; authors agree
# Key in Paper.identifiers for the DOI a preprint's submitter gives for the published
# article. It is that person's statement about another record, not this record's DOI.
STATED_DOI = "published_doi"


def _shorten(value: str | None, limit: int) -> str | None:
    if value is not None and len(value) > limit:
        return value[: limit - 1].rstrip() + "…"
    return value


class PublicationType(StrEnum):
    JOURNAL_ARTICLE = "journal-article"
    CONFERENCE_PAPER = "conference-paper"
    PREPRINT = "preprint"
    REVIEW = "review"
    BOOK = "book"
    BOOK_CHAPTER = "book-chapter"
    THESIS = "thesis"
    DATASET = "dataset"
    REPORT = "report"
    OTHER = "other"


class PeerReviewStatus(StrEnum):
    """What we can honestly say about peer review from metadata alone."""

    PUBLISHED_VENUE = "published-venue"  # journal/conference record; review presumed, not verified
    PREPRINT = "preprint"  # not peer reviewed in this version
    UNKNOWN = "unknown"


class EvidenceLevel(StrEnum):
    """How much of the paper PaperTrail actually had access to."""

    METADATA_ONLY = "metadata-only"
    ABSTRACT = "abstract"
    FULL_TEXT = "full-text"  # reserved; PaperTrail does not read full text yet


class VerificationStatus(StrEnum):
    VERIFIED = "verified"  # DOI/identifier confirmed against its registry and metadata agrees
    PARTIAL = "partially-verified"  # identifier exists, metadata not cross-checked
    UNVERIFIED = "unverified"  # nothing to check against
    CONFLICT = "conflict"  # registry disagrees with the retrieved metadata


class RelevanceBand(StrEnum):
    HIGH = "Highly relevant"
    STRONG = "Strongly relevant"
    MODERATE = "Moderately relevant"
    INDIRECT = "Indirectly relevant"
    LOW = "Low relevance"


class Author(BaseModel):
    name: str
    orcid: str | None = None

    @field_validator("name")
    @classmethod
    def _bounded_name(cls, value: str) -> str:
        return _shorten(value, MAX_NAME_CHARS) or ""


class PaperVersion(BaseModel):
    """One retrieved record of a work (a work may exist as preprint and published article)."""

    provider: str
    publication_type: PublicationType
    year: int | None = None
    doi: str | None = None
    url: str | None = None
    venue: str | None = None
    matched_by: str = MATCHED_BY_IDENTIFIER

    @field_validator("doi")
    @classmethod
    def _plain_doi(cls, value: str | None) -> str | None:
        return normalize_doi(value)

    @field_validator("url")
    @classmethod
    def _web_link(cls, value: str | None) -> str | None:
        return http_url(value)


class Verification(BaseModel):
    status: VerificationStatus = VerificationStatus.UNVERIFIED
    checks: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)


class RelevanceScore(BaseModel):
    """Rubric-based relevance estimate. The total is always computed in code."""

    topic_alignment: int = Field(ge=0, le=40)
    question_alignment: int = Field(ge=0, le=30)
    method_domain: int = Field(ge=0, le=20)
    scope_alignment: int = Field(ge=0, le=10)
    total: int = Field(ge=0, le=100)
    band: RelevanceBand
    explanation: str
    matched_concepts: list[str] = Field(default_factory=list)
    evidence_basis: str
    confidence: str  # "high" | "medium" | "low"
    method: str  # "llm-rubric" | "lexical-heuristic"


class PaperAnalysis(BaseModel):
    """LLM-written summary, grounded in the abstract only."""

    summary: str
    key_findings: list[str] = Field(default_factory=list)
    methodology: str | None = None
    limitations: str | None = None
    grounding_warnings: list[str] = Field(default_factory=list)


class ImpactLevel(StrEnum):
    """How much standing a paper has, judged only from citation and venue data."""

    EXCEPTIONAL = "exceptional"
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    TOO_EARLY = "too-early"
    UNKNOWN = "unknown"


# Order used for sorting and for the minimum-impact filter. "Too early" and
# "unknown" mean there is no evidence either way, so they sit below "low".
IMPACT_RANK: dict[ImpactLevel, int] = {
    ImpactLevel.EXCEPTIONAL: 4,
    ImpactLevel.HIGH: 3,
    ImpactLevel.MODERATE: 2,
    ImpactLevel.LOW: 1,
    ImpactLevel.TOO_EARLY: 0,
    ImpactLevel.UNKNOWN: 0,
}


class ImpactSignals(BaseModel):
    """Citation and venue indicators, kept apart from the relevance score.

    The numbers are copied from OpenAlex. ``level`` and ``basis`` are worked out
    in code from those numbers (see ``skills/impact.py``); no LLM is involved.
    """

    level: ImpactLevel = ImpactLevel.UNKNOWN
    basis: str = ""  # one sentence saying what the level rests on
    citation_percentile: float | None = None  # 0-100 within the same field, type and year
    fwci: float | None = None  # field-weighted citation impact; 1.0 is the world average
    top_1_percent: bool | None = None
    top_10_percent: bool | None = None
    record_citations: int | None = None  # citations of the record the percentile describes
    venue_id: str | None = None  # OpenAlex source ID
    venue_type: str | None = None  # journal, conference, repository, ...
    venue_citedness: float | None = None  # citations per paper over two years
    venue_core_listed: bool | None = None  # on the CWTS core source list
    source: str = "OpenAlex"


class Paper(BaseModel):
    key: str  # stable identity, e.g. "doi:10.1000/xyz" or "arxiv:2401.00001"
    ref: int | None = None  # citation number within a report, assigned after ranking
    title: str
    authors: list[Author] = Field(default_factory=list)
    year: int | None = None
    publication_date: str | None = None
    venue: str | None = None
    publication_type: PublicationType = PublicationType.OTHER
    peer_review_status: PeerReviewStatus = PeerReviewStatus.UNKNOWN
    doi: str | None = None
    url: str | None = None
    open_access_url: str | None = None
    is_open_access: bool | None = None
    citation_count: int | None = None
    citation_source: str | None = None
    abstract: str | None = None
    language: str | None = None
    identifiers: dict[str, str] = Field(default_factory=dict)
    sources: list[str] = Field(default_factory=list)
    versions: list[PaperVersion] = Field(default_factory=list)
    is_retracted: bool | None = None
    outside_window: bool = False  # older foundational work retrieved outside the year filter
    flags: list[str] = Field(default_factory=list)
    evidence_level: EvidenceLevel = EvidenceLevel.METADATA_ONLY
    verification: Verification = Field(default_factory=Verification)
    relevance: RelevanceScore | None = None
    impact: ImpactSignals | None = None
    analysis: PaperAnalysis | None = None

    # External records pass through here whatever provider they came from, so this is
    # where identifiers and links are held to a safe shape and text to a sane length.
    @field_validator("doi")
    @classmethod
    def _plain_doi(cls, value: str | None) -> str | None:
        return normalize_doi(value)

    @field_validator("url", "open_access_url")
    @classmethod
    def _web_link(cls, value: str | None) -> str | None:
        return http_url(value)

    @field_validator("title")
    @classmethod
    def _bounded_title(cls, value: str) -> str:
        return _shorten(value, MAX_TITLE_CHARS) or ""

    @field_validator("venue")
    @classmethod
    def _bounded_venue(cls, value: str | None) -> str | None:
        return _shorten(value, MAX_VENUE_CHARS)

    @field_validator("abstract")
    @classmethod
    def _bounded_abstract(cls, value: str | None) -> str | None:
        return _shorten(value, MAX_ABSTRACT_CHARS)

    @property
    def score(self) -> int:
        return self.relevance.total if self.relevance else 0

    @property
    def impact_level(self) -> ImpactLevel:
        return self.impact.level if self.impact else ImpactLevel.UNKNOWN

    @property
    def impact_rank(self) -> int:
        return IMPACT_RANK[self.impact_level]

    @property
    def own_sources(self) -> list[str]:
        """Sources that hold this very record, as opposed to another version of the work.

        A source counts when one of its records shares an identifier with this entry.
        One whose only record was associated by title, or through a DOI that a
        preprint's submitter stated, says nothing about this record's own metadata.
        """
        tied = {v.provider for v in self.versions if v.matched_by == MATCHED_BY_IDENTIFIER}
        loose = {v.provider for v in self.versions} - tied
        return [s for s in self.sources if s not in loose]

    @property
    def first_author_surname(self) -> str | None:
        if not self.authors:
            return None
        name = self.authors[0].name.strip()
        if "," in name:
            return name.split(",")[0].strip().lower() or None
        parts = name.split()
        return parts[-1].lower() if parts else None

    def add_flag(self, flag: str) -> None:
        if flag not in self.flags:
            self.flags.append(flag)
