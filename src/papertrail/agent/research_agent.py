"""The research agent: one orchestrator that runs the skills in order.

The agent decides which skills to run from the task and the environment:
no LLM means keyword scoring and no written synthesis; a provider that is not
suited to the topic or not available is skipped and recorded; foundational
works are searched only when the request asks for them. Every decision and
failure is written to the report's search log.
"""

from __future__ import annotations

import asyncio
import logging
import secrets
from collections.abc import Callable, Mapping
from datetime import UTC, datetime

from papertrail import __version__
from papertrail.core.cache import Cache
from papertrail.core.config import Settings
from papertrail.core.errors import LLMError, PaperTrailError
from papertrail.core.http import HttpClient
from papertrail.core.store import SessionStore
from papertrail.models.paper import IMPACT_RANK, Paper, VerificationStatus
from papertrail.models.research import (
    ProgressEvent,
    ProviderRun,
    ResearchReport,
    ResearchRequest,
    SearchLog,
    Synthesis,
    TopicAnalysis,
    rank_key,
)
from papertrail.providers.academic import AcademicProvider, build_providers
from papertrail.providers.academic.crossref import CrossrefProvider
from papertrail.providers.academic.openalex import OpenAlexProvider
from papertrail.providers.llm import LLMProvider, build_llm
from papertrail.skills.dedupe import deduplicate
from papertrail.skills.gaps import analyze_gaps
from papertrail.skills.impact import assess_impact, enrich_impact, withhold_impact
from papertrail.skills.queries import build_queries
from papertrail.skills.relevance import prerank, score_papers
from papertrail.skills.search import (
    apply_request_filters,
    filters_for,
    is_notice,
    search_literature,
)
from papertrail.skills.summarize import summarize_papers
from papertrail.skills.synthesis import statistics_only_synthesis, synthesize_literature
from papertrail.skills.topic import heuristic_analysis, understand_topic
from papertrail.skills.verify import verify_papers

log = logging.getLogger(__name__)

ProgressCallback = Callable[[ProgressEvent], None]

# Cross-disciplinary indexes: never skipped because of the topic.
GENERAL_SOURCES = {"openalex", "crossref", "semanticscholar"}
MAX_FOUNDATIONAL = 5
FOUNDATIONAL_MIN_SCORE = 60
FOUNDATIONAL_CANDIDATES = 8
MAX_SCORED_CANDIDATES = 100
NOTICES_SHOWN = 3  # titles of dropped correction and retraction notices named in the record
# LLM failures that will not get better by trying the next batch.
FATAL_LLM_KINDS = {"auth"}
LLMFactory = Callable[[Settings, Cache | None], LLMProvider | None]


def new_session_id() -> str:
    return f"{datetime.now(UTC):%Y%m%d-%H%M%S}-{secrets.token_hex(3)}"


class ResearchAgent:
    def __init__(
        self,
        settings: Settings,
        *,
        http: HttpClient | None = None,
        cache: Cache | None = None,
        llm: LLMProvider | None = None,
        providers: Mapping[str, AcademicProvider] | None = None,
        store: SessionStore | None = None,
        llm_factory: LLMFactory = build_llm,
    ) -> None:
        self.settings = settings
        self._owns_http = http is None
        self.cache = cache
        if self.cache is None and http is None:
            self.cache = Cache(settings.data_dir / "cache.sqlite", settings.cache_ttl_hours * 3600)
        self.http = http or HttpClient(timeout=settings.http_timeout_seconds, cache=self.cache)
        self.llm = llm if llm is not None else llm_factory(settings, self.cache)
        self._llm_factory = llm_factory
        self._chosen_llms: dict[tuple[str, str | None], LLMProvider] = {}
        self.providers = (
            dict(providers) if providers is not None else build_providers(settings, self.http)
        )
        self.store = store

    async def aclose(self) -> None:
        if self._owns_http:
            await self.http.aclose()
        for llm in (self.llm, *self._chosen_llms.values()):
            if llm is not None:
                await llm.aclose()

    def llm_for(self, request: ResearchRequest) -> LLMProvider | None:
        """The LLM for one session: the configured one unless the request names another.

        Raises ConfigError when the request names a provider whose key is not configured.
        """
        if request.llm_provider is None and request.llm_model is None:
            return self.llm
        settings = self.settings.with_llm(request.llm_provider, request.llm_model)
        if not settings.llm_enabled:
            return None
        choice = (settings.llm_provider, settings.llm_model)
        if self.llm is not None and (self.llm.name, self.llm.model) == choice:
            return self.llm
        if choice not in self._chosen_llms:
            llm = self._llm_factory(settings, self.cache)
            if llm is None:
                return None
            self._chosen_llms[choice] = llm
        return self._chosen_llms[choice]

    async def run(
        self, request: ResearchRequest, on_progress: ProgressCallback | None = None
    ) -> ResearchReport:
        """Run a full research session and return the report."""

        def progress(stage: str, message: str, **detail: object) -> None:
            log.info("%s: %s", stage, message)
            if on_progress is not None:
                on_progress(ProgressEvent(stage=stage, message=message, detail=detail))

        if request.max_results > self.settings.max_search_results:
            request = request.model_copy(update={"max_results": self.settings.max_search_results})
        llm = self.llm_for(request)
        calls_before = llm.calls_made if llm else 0
        hits_before = llm.cache_hits if llm else 0
        tokens_before = (llm.input_tokens, llm.output_tokens) if llm else (0, 0)
        limitations: list[str] = []
        year_from, year_to = request.window

        # 1. Understand the topic -----------------------------------------------------------
        progress("understand", "Analysing the research topic")
        analysis, llm = await self._understand(request, llm, limitations)
        if llm is None:
            limitations.append(
                "No LLM was used: relevance is a keyword-overlap estimate and no summaries or "
                "written synthesis were generated."
            )

        # 2. Generate queries ---------------------------------------------------------------
        queries = build_queries(request, analysis, self.settings.max_search_queries)
        progress("queries", f"Generated {len(queries)} search queries", queries=queries)

        # 3. Search -------------------------------------------------------------------------
        active, skipped_runs = self._select_providers(request, analysis)
        usable = [p.label for p in active.values() if p.unavailable_reason() is None]
        progress(
            "search", f"Searching {', '.join(usable) or 'no providers'} for {year_from}-{year_to}"
        )
        per_query = max(10, min(50, request.max_results))
        found, runs = await search_literature(
            active,
            queries,
            filters_for(request),
            per_query,
            use_cache=request.use_cache,
            progress=lambda name, message: progress("search", message, provider=name),
        )
        runs += skipped_runs
        foundational = await self._search_foundational(request, analysis, limitations)
        retrieved = len(found) + len(foundational)
        if not any(run.records_retrieved for run in runs):
            failed = [run.provider for run in runs if run.errors]
            if failed:
                limitations.insert(
                    0,
                    "No academic source returned any records: "
                    f"{', '.join(failed)} could not be reached or reported an error. Check "
                    "your internet connection (and any proxy settings), then try again.",
                )
            else:
                limitations.append(
                    "No academic source returned any records for this search. Try broader "
                    "or different wording."
                )

        # 4. De-duplicate and filter ---------------------------------------------------------
        unique = deduplicate(found + foundational)
        candidates = apply_request_filters(unique, request)
        notices = [p.title for p in unique if is_notice(p.title)]
        if notices:
            shown = "; ".join(f"“{title[:90]}”" for title in notices[:NOTICES_SHOWN])
            more = (
                f" and {len(notices) - NOTICES_SHOWN} more" if len(notices) > NOTICES_SHOWN else ""
            )
            limitations.append(
                f"{len(notices)} record(s) were left out because the title marks a correction, "
                f"retraction or similar notice about another paper: {shown}{more}."
            )
        progress(
            "dedupe",
            f"{retrieved} records retrieved, {len(unique)} unique works, "
            f"{len(candidates)} after filters",
        )

        # 5. Score relevance ----------------------------------------------------------------
        pool_size = min(MAX_SCORED_CANDIDATES, max(30, request.max_results * 3))
        if request.min_impact is not None or request.min_citations:
            pool_size = MAX_SCORED_CANDIDATES  # a quality filter needs more to choose from
        in_window = [p for p in candidates if not p.outside_window]
        older = [p for p in candidates if p.outside_window][: FOUNDATIONAL_CANDIDATES * 2]
        reserve = pool_size // 5  # places kept for well-cited candidates
        pool_size = min(MAX_SCORED_CANDIDATES, pool_size + reserve)
        pool = prerank(in_window, request, analysis, pool_size, well_cited=reserve) + older
        if len(in_window) > pool_size:
            limitations.append(
                f"{len(in_window)} candidate works matched the filters; {pool_size} were "
                "assessed for relevance: those with the strongest keyword match, plus up to "
                f"{reserve} of the most cited among the rest."
            )
        progress("score", f"Scoring {len(pool)} candidate papers for relevance")
        limitations += await score_papers(llm, pool, request, analysis)

        # 5b. Impact signals (citations and venue), kept apart from relevance ------------------
        if pool:
            progress("impact", "Looking up citation and venue signals")
        openalex = active.get("openalex")
        usable_openalex = (
            openalex
            if isinstance(openalex, OpenAlexProvider) and openalex.unavailable_reason() is None
            else None
        )
        try:
            impact_notes = await enrich_impact(pool, usable_openalex, use_cache=request.use_cache)
        except Exception:  # noqa: BLE001 - impact is an extra and must not end a scored session
            log.exception("unexpected error while looking up impact signals")
            for paper in pool:
                assess_impact(paper)
            impact_notes = [
                "Impact signals could not be fully retrieved because of an unexpected error; "
                "the levels shown rest on the citation counts already known."
            ]
        limitations += impact_notes
        openalex_answered = usable_openalex is not None and not impact_notes

        # 6. Select and rank ----------------------------------------------------------------
        selected, held_back = self._select(pool, request)
        for ref, paper in enumerate(selected, start=1):
            paper.ref = ref
        progress("select", f"Selected {len(selected)} papers")
        if held_back:
            met_threshold = sum(1 for p in pool if p.score >= request.min_relevance)
            no_data = sum(1 for p in held_back if p.impact_rank == 0)
            why = (
                "they are too recent or not indexed by OpenAlex"
                if openalex_answered
                else "OpenAlex could not be fully consulted in this session"
            )
            limitations.append(
                f"Of the {met_threshold} assessed paper(s) that met the relevance threshold, the "
                f"impact or citation filter excluded {len(held_back)}."
                + (
                    f" {no_data} of those have no citation or venue data to judge by: {why}."
                    if no_data
                    else ""
                )
            )
        if len(selected) < request.max_results:
            from_window = sum(1 for p in selected if not p.outside_window)
            limitations.append(
                f"{from_window} paper(s) from the requested years met the relevance threshold of "
                f"{request.min_relevance}"
                + (" and the quality filters" if held_back else "")
                + f"; {request.max_results} were requested. Other papers were left out "
                "rather than padded in."
            )
        if any(p.impact is not None and p.impact.source == "OpenAlex" for p in selected):
            limitations.append(
                "Impact levels come from OpenAlex citation and venue data. They show how much "
                "attention a paper and its venue have received, not whether it is correct, and "
                "they say little about papers from the last year or two."
            )

        # 7. Verify citations ---------------------------------------------------------------
        progress("verify", "Verifying DOIs and metadata against registries")
        crossref = self.providers.get("crossref")
        if not isinstance(crossref, CrossrefProvider):
            crossref = CrossrefProvider(self.http, self.settings)
        limitations += await verify_papers(
            selected, crossref, self.http, use_cache=request.use_cache
        )
        for paper in selected:
            if paper.verification.status is VerificationStatus.CONFLICT:
                withhold_impact(paper)

        # 8. Summarize ----------------------------------------------------------------------
        if llm is not None and selected:
            progress("summarize", f"Summarising {sum(1 for p in selected if p.abstract)} abstracts")
        limitations += await summarize_papers(llm, selected, request)

        # 9. Synthesize and analyse gaps ----------------------------------------------------
        if llm is not None and selected:
            progress("synthesize", "Writing the literature synthesis and gap analysis")
        synthesis = await self._synthesize(llm, selected, request, analysis, limitations)

        without_abstract = sum(1 for p in selected if not p.abstract)
        if without_abstract:
            limitations.append(
                f"{without_abstract} selected paper(s) had no abstract available and were "
                "assessed on title and metadata only."
            )
        limitations.append(
            f"Results are limited to works published {year_from}-{year_to} that the searched "
            "providers index; this is not an exhaustive review."
        )
        if request.include_foundational and self._foundational_provider(request) is None:
            limitations.append(
                "Older background works were not searched: that search uses OpenAlex, which "
                "was not among the sources used."
            )
        elif request.include_foundational:
            limitations.append(
                f"Up to {MAX_FOUNDATIONAL} older, highly cited works may be included as "
                "background reading; that search is limited to OpenAlex and is not a complete "
                "history of the field."
            )
        else:
            limitations.append(
                "Older foundational works outside the publication window were not searched."
            )
        reused = (llm.cache_hits - hits_before) if llm else 0
        if reused:
            limitations.append(
                f"{reused} LLM answer(s) were reused from the local cache of an identical earlier "
                "request instead of being asked for again, so the call and token counts for "
                "this session cover only what was newly requested."
            )

        report = ResearchReport(
            id=new_session_id(),
            created_at=datetime.now(UTC).isoformat(timespec="seconds"),
            papertrail_version=__version__,
            request=request,
            analysis=analysis,
            papers=selected,
            synthesis=synthesis,
            search_log=SearchLog(
                searched_at=datetime.now(UTC).isoformat(timespec="seconds"),
                queries=queries,
                providers=runs,
                filters=request.model_dump(
                    mode="json", exclude={"topic", "question", "use_cache", "years_back"}
                ),
                candidates_retrieved=retrieved,
                candidates_after_dedup=len(unique),
                candidates_scored=len(pool),
                llm_provider=llm.name if llm else None,
                llm_model=llm.model if llm else None,
                llm_calls=(llm.calls_made - calls_before) if llm else 0,
                llm_input_tokens=(llm.input_tokens - tokens_before[0]) if llm else 0,
                llm_output_tokens=(llm.output_tokens - tokens_before[1]) if llm else 0,
                limitations=limitations,
            ),
        )
        if self.store is not None:
            self.store.save(report)
        progress("done", f"Report ready: {len(selected)} papers", session_id=report.id)
        return report

    # --- steps ------------------------------------------------------------------------------

    async def _understand(
        self, request: ResearchRequest, llm: LLMProvider | None, limitations: list[str]
    ) -> tuple[TopicAnalysis, LLMProvider | None]:
        descriptions = {name: f"{p.label} ({p.coverage})" for name, p in self.providers.items()}
        try:
            return await understand_topic(llm, request, descriptions), llm
        except LLMError as exc:
            if exc.kind == "model":
                raise  # a model that does not exist: say so now, not after a full search
            if exc.kind in FATAL_LLM_KINDS:
                limitations.append(f"The LLM could not be used: {exc.message}")
                return heuristic_analysis(request), None
            limitations.append(
                f"Topic analysis failed ({exc.kind}: {exc.message.rstrip('.')}); "
                "the topic text was used as the search query."
            )
            return heuristic_analysis(request), llm

    def _select_providers(
        self, request: ResearchRequest, analysis: TopicAnalysis
    ) -> tuple[dict[str, AcademicProvider], list[ProviderRun]]:
        """Choose providers: the user's explicit choice wins, then topic suitability."""
        active: dict[str, AcademicProvider] = {}
        skipped: list[ProviderRun] = []
        for name, provider in self.providers.items():
            if request.sources and name not in request.sources:
                skipped.append(
                    ProviderRun(provider=name, skipped_reason="not selected for this search")
                )
            elif (
                not request.sources
                and analysis.suggested_sources
                and name not in GENERAL_SOURCES
                and name not in analysis.suggested_sources
            ):
                skipped.append(
                    ProviderRun(
                        provider=name,
                        skipped_reason="topic analysis judged this source outside the topic's subject area",
                    )
                )
            else:
                active[name] = provider
        return active, skipped

    def _foundational_provider(self, request: ResearchRequest) -> OpenAlexProvider | None:
        """OpenAlex, if this session may use it to look for older background works."""
        provider = self.providers.get("openalex")
        if not isinstance(provider, OpenAlexProvider) or provider.unavailable_reason():
            return None
        if request.sources and "openalex" not in request.sources:
            return None
        return provider

    async def _search_foundational(
        self, request: ResearchRequest, analysis: TopicAnalysis, limitations: list[str]
    ) -> list[Paper]:
        provider = self._foundational_provider(request)
        if not request.include_foundational or provider is None:
            return []
        year_from, _ = request.window
        # The whole topic finds earlier work on the same problem; the leading concept
        # alone finds the work that introduced the underlying idea.
        queries = [request.topic]
        if analysis.method == "llm" and analysis.key_concepts:
            queries.append(analysis.key_concepts[0])
        papers: list[Paper] = []
        for query in dict.fromkeys(queries):
            try:
                papers += await provider.search_foundational(
                    query, year_from, FOUNDATIONAL_CANDIDATES, use_cache=request.use_cache
                )
            except PaperTrailError as exc:
                limitations.append(f"The search for older foundational works failed: {exc}")
                break
        for paper in papers:
            paper.outside_window = True
        return papers

    def _select(
        self, pool: list[Paper], request: ResearchRequest
    ) -> tuple[list[Paper], list[Paper]]:
        """Pick the final papers.

        A few places are reserved for older foundational works that score well, so a
        narrow year window does not silently push them out; the rest go to the
        highest-scoring papers inside the window.
        """
        relevant = [p for p in sorted(pool, key=rank_key) if p.score >= request.min_relevance]
        ranked = [p for p in relevant if self._passes_quality(p, request)]
        held_back = [p for p in relevant if not self._passes_quality(p, request)]
        reserve = 0
        if request.max_results >= 3:
            reserve = min(MAX_FOUNDATIONAL, max(1, request.max_results // 5))
        threshold = max(request.min_relevance, FOUNDATIONAL_MIN_SCORE)
        older = [p for p in ranked if p.outside_window and p.score >= threshold][:reserve]
        recent = [p for p in ranked if not p.outside_window]
        selected = recent[: request.max_results - len(older)] + older
        return sorted(selected, key=rank_key), held_back

    @staticmethod
    def _passes_quality(paper: Paper, request: ResearchRequest) -> bool:
        if request.min_impact is not None and paper.impact_rank < IMPACT_RANK[request.min_impact]:
            return False
        return not (request.min_citations and (paper.citation_count or 0) < request.min_citations)

    async def _synthesize(
        self,
        llm: LLMProvider | None,
        papers: list[Paper],
        request: ResearchRequest,
        analysis: TopicAnalysis,
        limitations: list[str],
    ) -> Synthesis:
        if llm is None or len(papers) < 2:
            return await synthesize_literature(llm, papers, request, analysis)
        result, gaps = await asyncio.gather(
            synthesize_literature(llm, papers, request, analysis),
            analyze_gaps(llm, papers, request, analysis),
            return_exceptions=True,
        )
        if isinstance(result, LLMError):
            limitations.append(
                f"The literature synthesis failed ({result.kind}: {result.message})."
            )
            overview = statistics_only_synthesis(
                papers, "The written synthesis could not be generated for this session."
            )
        elif isinstance(result, BaseException):
            raise result
        else:
            overview = result
        if isinstance(gaps, LLMError):
            limitations.append(f"The research gap analysis failed ({gaps.kind}: {gaps.message}).")
        elif isinstance(gaps, BaseException):
            raise gaps
        else:
            overview.limitations = gaps.limitations
            overview.research_gaps = gaps.research_gaps
            overview.future_directions = gaps.future_directions
            overview.notes = list(dict.fromkeys(overview.notes + gaps.notes))
        return overview
