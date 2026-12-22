"""Typed data models for publications.

Everything in ``Paper`` except ``relevance`` and ``analysis`` comes from an
academic data provider. The LLM never writes bibliographic metadata.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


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


class PaperVersion(BaseModel):
    """One retrieved record of a work (a work may exist as preprint and published article)."""

    provider: str
    publication_type: PublicationType
    year: int | None = None
    doi: str | None = None
    url: str | None = None
    venue: str | None = None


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
    analysis: PaperAnalysis | None = None

    @property
    def score(self) -> int:
        return self.relevance.total if self.relevance else 0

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
