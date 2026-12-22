"""Export accuracy: Markdown report, CSV, JSON and BibTeX all stay faithful to the data."""

from __future__ import annotations

import csv
import io
import json

import pytest

from papertrail.core.store import SessionStore
from papertrail.models.paper import (
    PaperAnalysis,
    PublicationType,
    RelevanceBand,
    RelevanceScore,
    Verification,
    VerificationStatus,
)
from papertrail.models.research import (
    CitedPoint,
    ReadingItem,
    ResearchReport,
    ResearchRequest,
    SearchLog,
    Synthesis,
    Theme,
    TopicAnalysis,
    YearSummary,
)
from papertrail.skills.export import (
    EXPORT_FORMATS,
    bibtex_escape,
    export_report,
    format_reference,
    to_bibtex,
    to_csv,
)
from papertrail.skills.report import render_markdown
from tests.conftest import make_paper


def relevance(total: int) -> RelevanceScore:
    return RelevanceScore(
        topic_alignment=min(40, total), question_alignment=0, method_domain=0, scope_alignment=0,
        total=min(40, total), band=RelevanceBand.INDIRECT, explanation="Matches the topic | closely.",
        matched_concepts=["federated learning"], evidence_basis="Title and abstract",
        confidence="high", method="llm-rubric",
    )  # fmt: skip


@pytest.fixture
def report() -> ResearchReport:
    first = make_paper(
        "Example: 50% better & cheaper_models {for} imaging", doi="10.1234/example.1", year=2025, ref=1,
        authors=("Ada Example", "José Sámple"), venue="Journal of R&D", citation_count=12, citation_source="OpenAlex",
        open_access_url="https://example.org/oa.pdf",
    )  # fmt: skip
    first.relevance = relevance(40)
    first.analysis = PaperAnalysis(
        summary="The abstract reports a federated approach.",
        key_findings=["Dice of 0.87."],
        methodology="Federated averaging.",
        grounding_warnings=["Figure '99' does not appear in the abstract; check the paper"],
    )
    first.verification = Verification(
        status=VerificationStatus.VERIFIED, checks=["DOI found in Crossref registry"]
    )

    second = make_paper(
        "Example preprint without a DOI", doi=None, year=2025, ref=2, authors=("Ada Example",),
        abstract=None, ptype=PublicationType.PREPRINT, identifiers={"arxiv": "2501.00001"}, source="arxiv",
    )  # fmt: skip
    second.url = "https://arxiv.org/abs/2501.00001"
    second.relevance = relevance(30)

    third = make_paper(
        "=HYPERLINK(\"http://evil.example\") retracted example", doi="10.1234/example.3", year=2019, ref=3,
        authors=(), outside_window=True, is_retracted=True,
    )  # fmt: skip
    third.relevance = relevance(20)
    third.flags = ["RETRACTED: at least one source marks this work as retracted"]

    synthesis = Synthesis(
        executive_summary="Work converges on privacy [1, 2].",
        themes=[Theme(name="Privacy", description="Private training.", paper_refs=[1])],
        foundational=[ReadingItem(paper_ref=3, reason="Older grounding work.")],
        evolution=[YearSummary(year=2025, summary="Recent methods.", paper_refs=[1, 2])],
        methodologies=[
            CitedPoint(text="Federated averaging is common.", paper_refs=[1], basis="reported")
        ],
        research_gaps=[
            CitedPoint(
                text="The retrieved papers do not appear to address X.",
                paper_refs=[2],
                basis="inferred",
            )
        ],
        reading_order=[ReadingItem(paper_ref=1, reason="Start here.")],
    )
    return ResearchReport(
        id="20250101-000000-abc123",
        created_at="2025-01-01T00:00:00+00:00",
        papertrail_version="0.1.0",
        request=ResearchRequest(topic="federated learning in medical imaging", year_from=2024, year_to=2026),
        analysis=TopicAnalysis(refined_topic="x", scope="Federated training on medical images.", key_concepts=["privacy"]),
        papers=[first, second, third],
        synthesis=synthesis,
        search_log=SearchLog(
            searched_at="2025-01-01T00:00:00+00:00", queries=["federated learning imaging"],
            limitations=["Not an exhaustive review."], llm_provider="fake", llm_model="fake-model",
        ),
    )  # fmt: skip


def test_markdown_report_structure_and_traceability(report):
    text = render_markdown(report)
    for heading in (
        "## Executive summary", "## Most relevant publications", "## Publications by year",
        "## Literature synthesis", "### Potential research gaps", "### Recommended reading order",
        "## References", "## How this search was run", "### Limitations of this search",
    ):  # fmt: skip
        assert heading in text
    assert text.index("### 2025") < text.index("### 2019")  # newest year first
    assert text.index("#### [1]") < text.index("#### [2]")  # higher relevance first within a year
    assert "[10.1234/example.1](https://doi.org/10.1234/example.1)" in text
    assert "https://arxiv.org/abs/2501.00001" in text
    assert "**Relevance:** 40/100" in text and "topic 40/40" in text
    assert "Abstract available; full text not reviewed." in text
    assert "Metadata only; no abstract was available" in text
    assert "_(inferred by PaperTrail)_" in text and "_(reported by authors)_" in text
    assert "hypotheses inferred from the papers retrieved" in text
    assert "**Retracted.**" in text and "outside the requested year range" in text
    assert "**Check:** Figure '99'" in text
    assert "Matches the topic \\| closely." in text  # table-breaking characters are escaped
    assert "**Citations:** 12 (source: OpenAlex)" in text and "**Citations:** unavailable" in text


def test_references_use_only_retrieved_metadata(report):
    first, second, third = report.papers
    assert format_reference(first) == (
        "Ada Example, José Sámple (2025). Example: 50% better & cheaper_models {for} imaging. "
        "Journal of R&D. https://doi.org/10.1234/example.1"
    )
    assert format_reference(second).endswith("https://arxiv.org/abs/2501.00001")
    assert format_reference(third).startswith(
        "Unknown author (2019)."
    ) and "[RETRACTED]" in format_reference(third)
    many = make_paper(authors=tuple(f"Author {i}" for i in range(9)))
    assert "Author 5, et al." in format_reference(many)


def test_bibtex_export(report):
    bib = to_bibtex(report)
    assert bib.count("@") == 3
    assert "@article{example2025example," in bib
    assert "@misc{example2025examplea," in bib  # key collision resolved
    assert "@article{anon2019hyperlink," in bib
    assert r"title = {{Example: 50\% better \& cheaper\_models \{for\} imaging}}" in bib
    assert "author = {Ada Example and José Sámple}" in bib
    assert r"journal = {Journal of R\&D}" in bib
    assert "doi = {10.1234/example.1}" in bib
    assert "eprint = {2501.00001}" in bib and "archiveprefix = {arXiv}" in bib
    assert "note = {RETRACTED}" in bib
    assert (
        bibtex_escape("a_b & 10% #1 ~x^")
        == r"a\_b \& 10\% \#1 \textasciitilde{}x\textasciicircum{}"
    )


def test_csv_export_is_complete_and_safe_for_spreadsheets(report):
    rows = list(csv.DictReader(io.StringIO(to_csv(report))))
    assert len(rows) == 3
    first, second, third = rows
    assert first["doi"] == "10.1234/example.1" and first["relevance_score"] == "40"
    assert first["authors"] == "Ada Example; José Sámple"
    assert first["topic_alignment_40"] == "40" and first["verification_status"] == "verified"
    assert (
        second["doi"] == ""
        and second["evidence_level"] == "metadata-only"
        and second["summary"] == ""
    )
    assert third["title"].startswith("'=HYPERLINK")  # formula injection neutralised
    assert third["is_retracted"] == "True" and third["outside_requested_window"] == "True"


def test_json_export_round_trips(report):
    restored = ResearchReport.model_validate_json(export_report(report, "json"))
    assert restored == report
    data = json.loads(export_report(report, "json"))
    assert data["papers"][0]["relevance"]["total"] == 40
    assert data["search_log"]["queries"] == ["federated learning imaging"]


def test_every_format_renders_and_unknown_formats_fail(report):
    for fmt in EXPORT_FORMATS:
        assert export_report(report, fmt).strip()
    with pytest.raises(ValueError, match="Unknown export format"):
        export_report(report, "docx")


def test_empty_report_renders(report):
    empty = report.model_copy(
        update={"papers": [], "synthesis": Synthesis(available=False, notes=["No LLM."])}
    )
    text = render_markdown(empty)
    assert "No publications met the search filters" in text and "_No LLM._" in text
    assert to_csv(empty).count("\n") == 1
    assert "@" not in to_bibtex(empty)


def test_session_store_round_trip_and_safe_ids(report, tmp_path):
    store = SessionStore(tmp_path)
    assert store.list() == []
    store.save(report)
    assert store.load(report.id) == report
    summary = store.list()[0]
    assert (summary.id, summary.paper_count, summary.topic) == (report.id, 3, report.request.topic)
    assert store.load("../../etc/passwd") is None and store.delete("../x") is False
    (tmp_path / "sessions" / "broken.json").write_text("{not json")
    assert [s.id for s in store.list()] == [report.id]
    assert store.delete(report.id) is True and store.load(report.id) is None
