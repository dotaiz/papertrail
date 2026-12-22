"""Impact signals: citation and venue indicators, kept separate from relevance."""

from __future__ import annotations

import csv
import io

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from papertrail import cli
from papertrail.agent.research_agent import ResearchAgent
from papertrail.core.config import Settings
from papertrail.core.store import SessionStore
from papertrail.models.paper import ImpactLevel, ImpactSignals, PublicationType
from papertrail.models.research import ResearchReport, ResearchRequest
from papertrail.providers.academic.openalex import OpenAlexProvider, impact_from_work, parse_work
from papertrail.skills.dedupe import deduplicate
from papertrail.skills.export import to_csv
from papertrail.skills.impact import IMPACT_LABELS, assess_impact, enrich_impact
from papertrail.skills.report import render_markdown
from papertrail.skills.search import apply_request_filters
from papertrail.ui.app import create_app
from tests.conftest import (
    FakeLLM,
    make_http,
    make_paper,
    openalex_impact_work,
    openalex_router,
    openalex_work,
)
from tests.test_agent_end_to_end import default_routes, make_agent, request

anyio = pytest.mark.anyio


def signals(**kwargs) -> ImpactSignals:
    return ImpactSignals(**kwargs)


def journal(rate: float | None, core: bool = False, **kwargs) -> ImpactSignals:
    return ImpactSignals(
        venue_id="S1", venue_type="journal", venue_citedness=rate, venue_core_listed=core, **kwargs
    )


# --- level rules (pure) --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("year", "cites", "impact", "level", "phrase"),
    [
        # Field-normalised citation percentiles, each with a minimum citation count.
        (2022, 400, signals(citation_percentile=99.9, top_1_percent=True, top_10_percent=True), "exceptional", "top 1%"),
        (2026, 4, signals(citation_percentile=99.9, top_1_percent=True, top_10_percent=True), "moderate", "cited 4 times"),
        (2026, 2, signals(citation_percentile=99.9, top_1_percent=True, top_10_percent=True), "too-early", "too recent"),
        (2024, 34, signals(citation_percentile=95.0, top_10_percent=True), "high", "top 10%"),
        (2024, 4, signals(citation_percentile=95.0, top_10_percent=True), "moderate", "more than 95%"),
        (2023, 6, signals(citation_percentile=60.0), "moderate", "more than 60%"),
        (2026, 1, signals(citation_percentile=69.0), "too-early", "too recent to judge by citations (cited once so far)"),
        (2021, 1, signals(citation_percentile=20.0), "low", "cited once since 2021"),
        # No percentile (preprints): absolute counts only.
        (2025, 60, signals(venue_type="repository", venue_citedness=5.8), "high", "cited 60 times (no field-normalised"),
        (2026, 18, signals(venue_type="repository"), "moderate", "cited 18 times"),
        (2026, 2, signals(venue_type="repository", venue_citedness=5.8), "too-early", "too recent"),
        # Venue standing carries recent papers; a repository never counts as a venue.
        (2026, 0, journal(27.2), "high", "highly cited venue (27.2"),
        (2026, 0, journal(4.9), "moderate", "venue averages 4.9"),
        (2026, 0, journal(1.4, core=True), "moderate", "CWTS core list"),
        (2026, 0, journal(0.6), "low", "venue averages 0.6"),
        (2026, 0, journal(None), "too-early", "too recent to judge by citations (not cited so far)"),
        (2020, 0, signals(citation_percentile=0.0), "low", "not cited since 2020"),
        # The higher of the two parts wins, and leads the explanation.
        (2024, 34, journal(0.6, citation_percentile=95.0, top_10_percent=True), "high", "In the top 10%"),
        (2021, 0, journal(9.0, citation_percentile=0.0), "high", "Published in a highly cited venue"),
        # A merged paper whose count comes from another, more cited version: the record's
        # own percentile says nothing about that count, so it is judged as a plain number.
        (2025, 36, signals(citation_percentile=0.0, record_citations=0), "moderate", "its most cited version has been cited 36 times"),
        (2024, 122, signals(citation_percentile=60.0, record_citations=5), "high", "most cited version has been cited 122 times (no field-normalised figure is available for that version)"),
        (2022, 900, signals(citation_percentile=99.9, top_1_percent=True, record_citations=400), "exceptional", "top 1% most cited for its field and year (cited 400 times)"),
        # Sources that merely count a little differently are not treated as another version.
        (2024, 45, signals(citation_percentile=95.0, top_10_percent=True, record_citations=40), "high", "top 10% most cited for its field and year (cited 45 times)"),
        (2021, 9, signals(citation_percentile=20.0, record_citations=2), "low", "cited 9 times since 2021"),
        # Nothing known.
        (None, None, signals(), "unknown", "no citation or venue data"),
    ],
)  # fmt: skip
def test_impact_levels(year, cites, impact, level, phrase):
    paper = make_paper(year=year, citation_count=cites, impact=impact)
    result = assess_impact(paper, this_year=2026)
    assert result.level.value == level
    assert phrase.lower() in result.basis.lower() and result.basis.endswith(".")
    assert paper.impact is result


def test_unknown_is_not_low_and_labels_cover_every_level():
    never_looked_up = make_paper(year=2020, citation_count=None)
    assert assess_impact(never_looked_up, this_year=2026).level is ImpactLevel.UNKNOWN
    assert never_looked_up.impact_rank == 0
    assert set(IMPACT_LABELS) == set(ImpactLevel)


def test_openalex_record_carries_raw_impact_fields():
    paper = parse_work(openalex_work(1))
    assert paper.impact == ImpactSignals(
        citation_percentile=80.0, fwci=2.0, top_1_percent=False, top_10_percent=False,
        record_citations=10, venue_id="S500", venue_type="journal", venue_core_listed=True,
    )  # fmt: skip
    assert paper.impact.level is ImpactLevel.UNKNOWN  # no level until it is assessed

    odd = impact_from_work(
        {"fwci": "high", "citation_normalized_percentile": ["x"], "primary_location": None}
    )
    assert odd == ImpactSignals()
    assert impact_from_work({"fwci": True, "primary_location": {"source": "nope"}}).fwci is None


# --- enrichment ----------------------------------------------------------------------------


def openalex(route, **settings) -> OpenAlexProvider:
    return OpenAlexProvider(
        make_http({"api.openalex.org": route}), Settings(llm_provider="none", **settings)
    )


@anyio
async def test_enrichment_looks_up_missing_papers_and_venues():
    route = openalex_router(
        search=[],
        by_doi={
            "10.1234/crossref-only": openalex_impact_work("10.1234/crossref-only", cites=40, percentile=0.97, top_10=True, source_id="S9"),
            "10.48550/arxiv.2501.00001": openalex_impact_work("10.48550/arxiv.2501.00001", cites=60, source_id="S7", source_type="repository"),
        },
        venue_rates={"S500": 8.0, "S9": 0.4, "S7": 5.8},
    )  # fmt: skip
    provider = openalex(route)
    from_search = parse_work(openalex_work(1))
    crossref_only = make_paper(
        "Example crossref-only paper",
        doi="10.1234/Crossref-Only",
        year=2024,
        citation_count=7,
        source="crossref",
    )
    preprint = make_paper(
        "Example preprint",
        doi=None,
        source="arxiv",
        ptype=PublicationType.PREPRINT,
        identifiers={"arxiv": "2501.00001v3"},
    )
    not_in_openalex = make_paper(
        "Example unknown paper", doi="10.1234/unknown", citation_count=None
    )
    no_identifier = make_paper("Example paper without identifiers", doi=None)

    notes = await enrich_impact(
        [from_search, crossref_only, preprint, not_in_openalex, no_identifier], provider
    )
    calls = provider.http.calls

    assert notes == []
    assert [c.url.path for c in calls] == ["/works", "/sources"]
    # One by-DOI request for exactly the papers the search did not cover.
    assert (
        calls[0].url.params["filter"]
        == "doi:10.1234/crossref-only|10.48550/arxiv.2501.00001|10.1234/unknown"
    )
    assert "search" not in calls[0].url.params
    # Venue rates are requested for journals and conferences, never for repositories.
    assert calls[1].url.params["filter"] == "openalex:S500|S9"

    assert (
        from_search.impact.level is ImpactLevel.HIGH and from_search.impact.venue_citedness == 8.0
    )
    assert (
        crossref_only.impact.level is ImpactLevel.HIGH and "top 10%" in crossref_only.impact.basis
    )
    assert (crossref_only.citation_count, crossref_only.citation_source) == (40, "OpenAlex")
    assert preprint.impact.level is ImpactLevel.HIGH and preprint.impact.venue_citedness is None
    assert preprint.doi is None  # the arXiv DOI is a lookup key only, never written to the paper
    assert not_in_openalex.impact.level is ImpactLevel.UNKNOWN
    assert no_identifier.impact.level is ImpactLevel.UNKNOWN


@anyio
async def test_enrichment_batches_large_pools():
    provider = openalex(openalex_router(search=[]))
    papers = [make_paper(f"Example paper {i}", doi=f"10.1/p{i}") for i in range(120)]
    await enrich_impact(papers, provider)
    sizes = [len(c.url.params["filter"].split("|")) for c in provider.http.calls]
    assert sizes == [50, 50, 20]


@anyio
async def test_spent_openalex_allowance_fails_fast_and_says_what_to_do():
    def exhausted(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "63762"}, text="{}")

    keyless = openalex(exhausted)
    papers = [
        make_paper(f"Example paper {i}", doi=f"10.1/p{i}", citation_count=None) for i in range(120)
    ]
    notes = await enrich_impact(papers, keyless)
    assert len(keyless.http.calls) == 1  # no retries, no further batches, no venue request
    assert len(notes) == 1 and "rate" in notes[0].lower() and "OPENALEX_API_KEY" in notes[0]
    assert all(p.impact.level is ImpactLevel.UNKNOWN for p in papers)

    with_key = openalex(exhausted, openalex_api_key="oa-key")
    notes = await enrich_impact([make_paper(citation_count=None)], with_key)
    assert "OPENALEX_API_KEY" not in notes[0] and "oa-key" not in notes[0]


@anyio
async def test_without_openalex_impact_is_unavailable_not_guessed():
    paper = make_paper(citation_count=None)
    notes = await enrich_impact([paper], None)
    assert "unavailable" in notes[0]
    assert paper.impact.level is ImpactLevel.UNKNOWN
    assert await enrich_impact([], None) == []


def test_impact_is_reused_only_for_the_same_version_of_a_work():
    title = "Example study of personalised federated learning for multi-site medical imaging"
    preprint = parse_work(
        openalex_work(
            5, title=title, doi="https://doi.org/10.48550/arxiv.2501.00009", type="preprint"
        )
    )
    published = make_paper(title, doi="10.1234/journal.5", source="crossref", abstract=None)
    merged = deduplicate([preprint, published])[0]
    assert merged.doi == "10.1234/journal.5"
    assert merged.impact is None  # the preprint's figures are not passed off as the journal's

    # A conference abstract and the journal article that followed it: the article is the
    # version of record, so its DOI, and therefore its impact data, describe the paper.
    talk = parse_work(openalex_work(7, title=title + " at scale", type="article", cited_by_count=0,
                                    primary_location={"source": {"id": "https://openalex.org/S1", "type": "conference"}}))  # fmt: skip
    article = parse_work(openalex_work(8, title=title + " at scale", cited_by_count=36))
    both = deduplicate([talk, article])[0]
    assert (both.doi, both.citation_count, both.impact.record_citations) == (
        "10.1234/example.8",
        36,
        36,
    )

    same_a = parse_work(openalex_work(6))
    same_b = make_paper(
        "Example study 6 of federated learning in medical imaging",
        doi="10.1234/example.6",
        source="crossref",
    )
    assert deduplicate([same_b, same_a])[0].impact is not None


# --- request filters -----------------------------------------------------------------------


def test_request_accepts_only_meaningful_impact_floors():
    assert ResearchRequest(topic="topic x", min_impact="high").min_impact is ImpactLevel.HIGH
    assert ResearchRequest(topic="topic x").min_impact is None
    for bad in ("low", "too-early", "unknown", "superb"):
        with pytest.raises(ValidationError):
            ResearchRequest(topic="topic x", min_impact=bad)
    with pytest.raises(ValidationError):
        ResearchRequest(topic="topic x", min_citations=-1)


def test_correction_and_retraction_notices_are_not_treated_as_papers():
    titles = [
        "Correction: Intelligent automated code review",
        "Correction to: Federated learning in hospitals",
        "Author Correction: Deep learning for imaging",
        "Erratum to “A study of things”",
        "Retraction Note: A withdrawn study",
        "Expression of Concern: A doubtful study",
        "Correction of motion artefacts in cardiac MRI",  # a real research topic
        "Corrections to scaling in federated optimisation",  # also real
        "Addendum-free training of segmentation models",  # also real
    ]
    papers = [make_paper(title, doi=f"10.1/{i}") for i, title in enumerate(titles)]
    kept = apply_request_filters(
        papers, ResearchRequest(topic="topic x", year_from=2024, year_to=2026)
    )
    assert [p.title for p in kept] == titles[6:]


# --- through the agent ---------------------------------------------------------------------


@anyio
async def test_agent_attaches_impact_without_touching_relevance(tmp_path):
    agent = make_agent(tmp_path, FakeLLM())
    report = await agent.run(request())
    by_title = {p.title: p for p in report.papers}
    levels = {title[:34]: p.impact_level.value for title, p in by_title.items()}

    assert levels["Example study 1 of federated learn"] == "high"  # venue averages 8.0
    assert levels["Example foundational paper on fede"] == "exceptional"
    assert levels["Example study 4 of federated learn"] == "low"  # Crossref-only, looked up by DOI
    assert levels["Example preprint 1 on federated le"] == "high"  # looked up by arXiv DOI
    assert levels["Example preprint 2 on federated le"] == "unknown"  # OpenAlex has no record
    assert all(p.relevance.total == 82 for p in report.papers)  # the fake LLM's score, unchanged
    # Equal relevance everywhere, so impact decides the order and the reference numbers.
    ranks = [p.impact_rank for p in report.papers]
    assert ranks == sorted(ranks, reverse=True) and report.papers[0].outside_window
    assert [p.ref for p in report.top_papers(3)] == [1, 2, 3]
    assert {p.impact_level for p in report.best_bets()} <= {
        ImpactLevel.HIGH,
        ImpactLevel.EXCEPTIONAL,
    }
    assert len(report.best_bets()) == 5 and report.best_bets()[0].ref == 1
    assert any("Impact levels come from OpenAlex" in n for n in report.search_log.limitations)
    # The synthesis prompt sees the label as trusted header metadata.
    assert "| impact: exceptional" in agent.llm.prompts_for("SynthesisOutput")[0][1]


@anyio
async def test_minimum_impact_filter_backfills_and_reports_what_it_dropped(tmp_path):
    agent = make_agent(tmp_path, FakeLLM())
    report = await agent.run(request(min_impact="high", max_results=10))
    assert report.papers and all(p.impact_rank >= 3 for p in report.papers)
    assert len(report.papers) == 5  # studies 1-3, preprint 1 and the older work
    notes = " | ".join(report.search_log.limitations)
    assert "impact or citation filter left out 3 paper(s)" in notes
    assert "2 of them are too recent" in notes  # preprint 2 and the Europe PMC record
    assert "relevance threshold of 40 and the quality filters" in notes

    cited = await agent.run(request(min_citations=25, max_results=10))
    assert all(p.citation_count >= 25 for p in cited.papers) and len(cited.papers) == 3


@anyio
async def test_no_openalex_means_no_impact_lookups(tmp_path):
    agent = make_agent(tmp_path, FakeLLM())
    report = await agent.run(request(sources=["arxiv"], include_foundational=False))
    assert not [c for c in agent.http.calls if c.url.host == "api.openalex.org"]
    assert all(p.impact_level is ImpactLevel.UNKNOWN for p in report.papers)
    assert any("Impact signals come from OpenAlex" in n for n in report.search_log.limitations)


@anyio
async def test_spent_allowance_during_a_session_is_reported_not_fatal(tmp_path):
    def budget_gone(req: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "63762"}, text="{}")

    agent = make_agent(tmp_path, FakeLLM(), default_routes() | {"api.openalex.org": budget_gone})
    report = await agent.run(request())
    assert report.papers  # Crossref, arXiv and Europe PMC still delivered
    # One refused request per OpenAlex step (search, background search, impact lookup),
    # none retried and none waited out.
    refused = [c.url for c in agent.http.calls if c.url.host == "api.openalex.org"]
    assert (
        len(refused) == 3 and len({(u.path, u.params.get("filter", "")[:4]) for u in refused}) == 3
    )
    notes = " | ".join(report.search_log.limitations)
    assert "OPENALEX_API_KEY" in notes
    openalex_run = next(r for r in report.search_log.providers if r.provider == "openalex")
    assert any("rate limit" in e for e in openalex_run.errors)
    assert all(
        p.impact_level in (ImpactLevel.UNKNOWN, ImpactLevel.TOO_EARLY) for p in report.papers
    )


# --- outputs -------------------------------------------------------------------------------


@anyio
async def test_impact_appears_in_every_output_and_old_sessions_still_load(tmp_path):
    agent = make_agent(tmp_path, FakeLLM())
    report = await agent.run(request())

    markdown = render_markdown(report)
    assert "| # | Relevance | Impact | Year | Title | Verification |" in markdown
    assert "### Where to start" in markdown
    assert "**Impact:** Exceptional impact. In the top 1% most cited" in markdown
    assert (
        "**Impact data (OpenAlex):** citation percentile 80; field-weighted citation impact 2.00"
        in markdown
    )
    assert "venue citation rate 8.0; venue on the CWTS core list" in markdown
    assert "neither says whether a paper is correct" in markdown

    rows = list(csv.DictReader(io.StringIO(to_csv(report))))
    first = next(r for r in rows if r["title"].startswith("Example study 1"))
    assert (
        first["impact_level"],
        first["citation_percentile"],
        first["venue_citation_rate_2yr"],
    ) == ("high", "80.0", "8.0")
    unknown = next(r for r in rows if r["title"].startswith("Example preprint 2"))
    assert (unknown["impact_level"], unknown["citation_percentile"]) == ("unknown", "")

    # A session saved before impact signals existed has no such field and must still open.
    data = report.model_dump(mode="json")
    for paper in data["papers"]:
        del paper["impact"]
    data["request"].pop("min_impact"), data["request"].pop("min_citations")
    old = ResearchReport.model_validate(data)
    assert all(p.impact is None and p.impact_level is ImpactLevel.UNKNOWN for p in old.papers)
    assert "No impact data" in render_markdown(old) and old.best_bets() == []
    assert to_csv(old).count("\n") == len(old.papers) + 1


def test_cli_and_web_accept_the_quality_filters(tmp_path):
    args = cli.build_parser().parse_args(
        ["research", "topic words", "--min-impact", "high", "--min-citations", "5"]
    )
    built = cli.build_request(args, Settings(llm_provider="none"), interactive=False)
    assert (built.min_impact, built.min_citations) == (ImpactLevel.HIGH, 5)
    with pytest.raises(SystemExit):
        cli.build_parser().parse_args(["research", "topic words", "--min-impact", "low"])

    settings = Settings(data_dir=tmp_path, llm_provider="none")
    agent = ResearchAgent(
        settings, http=make_http(default_routes()), llm=FakeLLM(), store=SessionStore(tmp_path)
    )
    with TestClient(create_app(settings, agent)) as client:
        page = client.get("/").text
        assert (
            'id="min-impact"' in page and 'id="min-citations"' in page and 'value="impact"' in page
        )
        assert (
            client.post(
                "/api/research", json={"topic": "valid topic", "min_impact": "low"}
            ).status_code
            == 422
        )
        started = client.post(
            "/api/research", json={"topic": "valid topic", "min_impact": "high", "max_results": 4}
        )
        assert started.status_code == 202
        with client.stream("GET", f"/api/research/{started.json()['job_id']}/events") as events:
            body = "".join(events.iter_text())
        assert "Looking up citation and venue signals" in body and '"error": null' in body
        session = client.get("/api/sessions").json()[0]["id"]
        papers = client.get(f"/api/sessions/{session}").json()["papers"]
        assert papers and all(p["impact"]["level"] in ("high", "exceptional") for p in papers)
