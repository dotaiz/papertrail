"""Typed data models for a research session: request, intermediate results, report."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from papertrail.models.paper import (
    IMPACT_RANK,
    ImpactLevel,
    Paper,
    PublicationType,
    VerificationStatus,
)

# Hard product limits. The result cap is enforced here, in the core model, so no
# interface (CLI, web, MCP) can exceed it.
MAX_RESULTS_HARD_CAP = 50
DEFAULT_YEARS_BACK = 2
BEST_BET_MIN_RELEVANCE = 75
LEXICAL_METHOD = "lexical-heuristic"  # RelevanceScore.method when no LLM assessed the paper
MAX_YEARS_BACK = 100
EARLIEST_YEAR = 1900

LLMChoice = Literal["openai", "anthropic", "none"]
# A model name can be typed into the page, so it is held to the characters model names
# use: it is sent to the provider and printed in reports.
MODEL_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}")


def _clock_year() -> int:
    return datetime.now(UTC).year


def current_year() -> int:
    """This calendar year (UTC).

    Reads the clock through ``_clock_year`` so that tests can pin the year in one
    place, however many modules have imported this function by name.
    """
    return _clock_year()


class PeerReviewFilter(StrEnum):
    ANY = "any"
    EXCLUDE_PREPRINTS = "exclude-preprints"
    PREPRINTS_ONLY = "preprints-only"


class ResearchRequest(BaseModel):
    """What the researcher asked for.

    If no explicit year range is given, the window is ``years_back`` years:
    from 1 January of (current year - years_back) to the current year.
    """

    topic: str = Field(min_length=3, max_length=1000)
    question: str | None = Field(default=None, max_length=2000)
    years_back: int = Field(default=DEFAULT_YEARS_BACK, ge=0, le=MAX_YEARS_BACK)
    year_from: int | None = Field(default=None, ge=EARLIEST_YEAR)
    year_to: int | None = Field(default=None, ge=EARLIEST_YEAR)
    max_results: int = Field(default=MAX_RESULTS_HARD_CAP, ge=1, le=MAX_RESULTS_HARD_CAP)
    min_relevance: int = Field(default=40, ge=0, le=100)
    publication_types: list[PublicationType] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    peer_review: PeerReviewFilter = PeerReviewFilter.ANY
    open_access_only: bool = False
    # Optional quality filters. They rest on citation and venue data, so recent
    # papers and preprints, which have little of either yet, are the first to go.
    min_impact: ImpactLevel | None = None
    min_citations: int | None = Field(default=None, ge=0, le=1_000_000)
    include_foundational: bool = True
    use_cache: bool = True
    # The LLM for this session. Nothing given means the configured one. A provider can
    # only be chosen if its key is configured; "none" asks for search-only mode.
    llm_provider: LLMChoice | None = None
    llm_model: str | None = None

    @field_validator("llm_model")
    @classmethod
    def _plain_model_name(cls, value: str | None) -> str | None:
        value = (value or "").strip() or None
        if value is not None and not MODEL_NAME_RE.fullmatch(value):
            raise ValueError(
                "a model name is up to 100 letters, digits, dots, dashes, colons or slashes"
            )
        return value

    @model_validator(mode="after")
    def _resolve_window(self) -> ResearchRequest:
        self.topic = " ".join(self.topic.split())
        if self.question is not None:
            self.question = " ".join(self.question.split()) or None
        this_year = current_year()
        if self.year_to is None:
            self.year_to = this_year
        if self.year_from is None:
            self.year_from = max(EARLIEST_YEAR, self.year_to - self.years_back)
        if self.year_from > self.year_to:
            raise ValueError("year_from must not be after year_to")
        self.sources = [s.strip().lower() for s in self.sources if s.strip()]
        if self.min_impact in (ImpactLevel.TOO_EARLY, ImpactLevel.UNKNOWN, ImpactLevel.LOW):
            raise ValueError("min_impact must be 'moderate', 'high' or 'exceptional'")
        return self

    @property
    def window(self) -> tuple[int, int]:
        assert self.year_from is not None and self.year_to is not None
        return self.year_from, self.year_to


class TopicAnalysis(BaseModel):
    """Output of the topic-understanding skill."""

    refined_topic: str
    scope: str
    key_concepts: list[str] = Field(default_factory=list)
    synonyms: list[str] = Field(default_factory=list)
    related_areas: list[str] = Field(default_factory=list)
    search_queries: list[str] = Field(default_factory=list)
    suggested_sources: list[str] = Field(default_factory=list)
    method: str = "llm"  # "llm" | "heuristic"


Basis = Literal["reported", "synthesized", "inferred"]


class CitedPoint(BaseModel):
    """One synthesis statement with the papers that support it.

    ``basis`` separates what authors reported, what PaperTrail synthesized across
    papers, and what it merely inferred (hypotheses, possible gaps).
    """

    text: str
    paper_refs: list[int] = Field(default_factory=list)
    basis: Basis = "synthesized"


class Theme(BaseModel):
    name: str
    description: str
    paper_refs: list[int] = Field(default_factory=list)


class YearSummary(BaseModel):
    year: int
    summary: str
    paper_refs: list[int] = Field(default_factory=list)


class ReadingItem(BaseModel):
    paper_ref: int
    reason: str


class Synthesis(BaseModel):
    available: bool = True
    method: str = "llm"  # "llm" | "statistics-only"
    executive_summary: str = ""
    themes: list[Theme] = Field(default_factory=list)
    foundational: list[ReadingItem] = Field(default_factory=list)
    evolution: list[YearSummary] = Field(default_factory=list)
    methodologies: list[CitedPoint] = Field(default_factory=list)
    emerging_approaches: list[CitedPoint] = Field(default_factory=list)
    agreements: list[CitedPoint] = Field(default_factory=list)
    disagreements: list[CitedPoint] = Field(default_factory=list)
    limitations: list[CitedPoint] = Field(default_factory=list)
    research_gaps: list[CitedPoint] = Field(default_factory=list)
    future_directions: list[CitedPoint] = Field(default_factory=list)
    reading_order: list[ReadingItem] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ProviderRun(BaseModel):
    """What happened with one academic provider during a session."""

    provider: str
    queries_run: int = 0
    records_retrieved: int = 0
    errors: list[str] = Field(default_factory=list)
    skipped_reason: str | None = None


class SearchLog(BaseModel):
    """Reproducibility record: what was searched, when, and what went wrong."""

    searched_at: str
    queries: list[str] = Field(default_factory=list)
    providers: list[ProviderRun] = Field(default_factory=list)
    filters: dict[str, object] = Field(default_factory=dict)
    candidates_retrieved: int = 0
    candidates_after_dedup: int = 0
    candidates_scored: int = 0
    llm_provider: str | None = None
    llm_model: str | None = None
    llm_calls: int = 0
    llm_input_tokens: int = 0  # as reported by the provider, for estimating cost
    llm_output_tokens: int = 0
    limitations: list[str] = Field(default_factory=list)


class ResearchReport(BaseModel):
    """The complete, exportable result of a research session."""

    id: str
    created_at: str
    papertrail_version: str
    request: ResearchRequest
    analysis: TopicAnalysis
    papers: list[Paper] = Field(default_factory=list)  # ranked by relevance, refs assigned
    synthesis: Synthesis = Field(default_factory=Synthesis)
    search_log: SearchLog

    def papers_by_year(self) -> list[tuple[int | None, list[Paper]]]:
        """Newest year first; within a year, highest relevance first."""
        groups: dict[int | None, list[Paper]] = {}
        for paper in self.papers:
            groups.setdefault(paper.year, []).append(paper)
        ordered_years = sorted(groups, key=lambda y: (y is not None, y or 0), reverse=True)
        return [(year, sorted(groups[year], key=rank_key)) for year in ordered_years]

    def top_papers(self, n: int = 10) -> list[Paper]:
        return sorted(self.papers, key=rank_key)[:n]

    @property
    def search_failed(self) -> bool:
        """No source returned anything and at least one reported an error (often: no network)."""
        runs = self.search_log.providers
        return not any(r.records_retrieved for r in runs) and any(r.errors for r in runs)

    def best_bets(self, n: int = 5) -> list[Paper]:
        """Papers that are both a strong match and well regarded: a place to start reading.

        Needs a relevance score of at least 75 given by the LLM (a keyword-overlap
        estimate cannot show a strong match) and an impact level of high or
        exceptional. Retracted papers and papers whose record conflicts with the
        registry are left out.
        """
        picks = [
            p
            for p in self.papers
            if p.score >= BEST_BET_MIN_RELEVANCE
            and p.relevance is not None
            and p.relevance.method != LEXICAL_METHOD
            and p.impact_rank >= IMPACT_RANK[ImpactLevel.HIGH]
            and not p.is_retracted
            and p.verification.status is not VerificationStatus.CONFLICT
        ]
        return sorted(picks, key=lambda p: (-p.impact_rank, -p.score, p.title.lower()))[:n]

    def paper_by_ref(self, ref: int) -> Paper | None:
        for paper in self.papers:
            if paper.ref == ref:
                return paper
        return None


def rank_key(paper: Paper) -> tuple[int, int, str]:
    """Order by relevance; impact only breaks ties between equal relevance scores."""
    return (-paper.score, -paper.impact_rank, paper.title.lower())


class ProgressEvent(BaseModel):
    """A real progress update emitted by the agent as each skill runs."""

    stage: str
    message: str
    detail: dict[str, object] = Field(default_factory=dict)
    at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds"))
