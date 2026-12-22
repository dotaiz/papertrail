"""Typed data models for a research session: request, intermediate results, report."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from papertrail.models.paper import Paper, PublicationType

# Hard product limits. The result cap is enforced here, in the core model, so no
# interface (CLI, web, MCP) can exceed it.
MAX_RESULTS_HARD_CAP = 50
DEFAULT_YEARS_BACK = 2
MAX_YEARS_BACK = 100
EARLIEST_YEAR = 1900


def current_year() -> int:
    return datetime.now(UTC).year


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
    include_foundational: bool = True
    use_cache: bool = True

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
        return [
            (year, sorted(groups[year], key=lambda p: (-p.score, p.title.lower())))
            for year in ordered_years
        ]

    def top_papers(self, n: int = 10) -> list[Paper]:
        return sorted(self.papers, key=lambda p: (-p.score, p.title.lower()))[:n]

    def paper_by_ref(self, ref: int) -> Paper | None:
        for paper in self.papers:
            if paper.ref == ref:
                return paper
        return None


class ProgressEvent(BaseModel):
    """A real progress update emitted by the agent as each skill runs."""

    stage: str
    message: str
    detail: dict[str, object] = Field(default_factory=dict)
    at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds"))
