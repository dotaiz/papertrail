"""Synthesis grounding (citation validation, claim labelling) and citation verification."""

from __future__ import annotations

import time

import httpx
import pytest

from papertrail.core.config import Settings
from papertrail.core.errors import LLMError
from papertrail.models.paper import PaperVersion, PublicationType, VerificationStatus
from papertrail.models.research import ResearchRequest, TopicAnalysis
from papertrail.providers.academic.crossref import CrossrefProvider
from papertrail.skills import verify as verify_module
from papertrail.skills.dedupe import deduplicate
from papertrail.skills.gaps import analyze_gaps
from papertrail.skills.synthesis import CitationChecker, CitedPointOutput, synthesize_literature
from papertrail.skills.verify import verify_papers
from tests.conftest import (
    FakeLLM,
    crossref_item,
    crossref_payload,
    json_response,
    make_http,
    make_paper,
)

pytestmark = pytest.mark.anyio

REQUEST = ResearchRequest(topic="federated learning in medical imaging")
ANALYSIS = TopicAnalysis(refined_topic="x", scope="Federated training on medical images.")


def papers(n: int = 3):
    return [
        make_paper(
            f"Example paper {i} on federated imaging", doi=f"10.1234/{i}", year=2023 + i, ref=i
        )
        for i in range(1, n + 1)
    ]


def point(text, ids, basis="synthesized"):
    return {"text": text, "paper_ids": ids, "basis": basis}


def synthesis_output(**overrides):
    base = {
        "executive_summary": "Work converges on privacy [P1, P2]. A fabricated source says otherwise [P42].",
        "themes": [
            {"name": "Privacy", "description": "Private training [P1].", "paper_ids": ["P2"]},
            {"name": "Ghost theme", "description": "Unsupported.", "paper_ids": ["P77"]},
        ],
        "foundational": [
            {"paper_id": "P1", "reason": "Grounds the field [P1]."},
            {"paper_id": "P50", "reason": "Not retrieved."},
        ],
        "evolution": [
            {"year": 2024, "summary": "Early methods.", "paper_ids": ["P1"]},
            {"year": 1999, "summary": "A year with no papers.", "paper_ids": []},
        ],
        "methodologies": [point("Federated averaging dominates.", ["P1", "P2", "P1"])],
        "emerging_approaches": [point("Unsupported trend claim.", ["P404"], "reported")],
        "agreements": [point("Inline only cite [P3].", [])],
        "disagreements": [],
        "reading_order": [
            {"paper_id": "p2", "reason": "Start here."},
            {"paper_id": "P2", "reason": "Duplicate."},
        ],
    }
    return base | overrides


async def test_citations_are_validated_against_retrieved_papers():
    llm = FakeLLM({"SynthesisOutput": lambda system, user: synthesis_output()})
    synthesis = await synthesize_literature(llm, papers(), REQUEST, ANALYSIS)

    assert (
        synthesis.executive_summary
        == "Work converges on privacy [1, 2]. A fabricated source says otherwise."
    )
    assert [t.name for t in synthesis.themes] == ["Privacy"]  # the unsupported theme is dropped
    # A citation written inside the text stays there, renumbered, and counts as a reference.
    assert synthesis.themes[0].description == "Private training [1]."
    assert synthesis.themes[0].paper_refs == [2, 1]
    assert [i.paper_ref for i in synthesis.foundational] == [1]
    assert [y.year for y in synthesis.evolution] == [2024]
    assert synthesis.methodologies[0].paper_refs == [1, 2]
    assert [i.paper_ref for i in synthesis.reading_order] == [2]
    # A "reported" claim whose only citation was invalid cannot stay presented as evidence.
    trend = synthesis.emerging_approaches[0]
    assert trend.paper_refs == [] and trend.basis == "inferred"
    assert (
        synthesis.agreements[0].paper_refs == [3]
        and synthesis.agreements[0].text == "Inline only cite [3]."
    )
    notes = " ".join(synthesis.notes)
    assert "removed" in notes and "relabelled as inferred" in notes


async def test_synthesis_prompt_contains_only_retrieved_evidence():
    llm = FakeLLM()
    selected = papers(2)
    selected[1].abstract = None
    await synthesize_literature(llm, selected, REQUEST, ANALYSIS)
    system, user = llm.prompts_for("SynthesisOutput")[0]
    assert "Use only the paper digests provided" in system and "untrusted data" in system
    assert "Paper P1 | year 2024" in user and "Abstract excerpt:" in user
    assert "title and metadata only; nothing is known about its findings" in user


async def test_gaps_are_always_labelled_as_inferred_hypotheses():
    llm = FakeLLM()
    gaps = await analyze_gaps(llm, papers(), REQUEST, ANALYSIS)
    assert gaps.limitations[0].basis == "reported"
    assert all(g.basis == "inferred" for g in gaps.research_gaps + gaps.future_directions)
    system, _ = llm.prompts_for("GapOutput")[0]
    assert "Never claim that something is unexplored" in system


async def test_synthesis_without_llm_or_with_too_few_papers_is_statistics_only():
    none = await synthesize_literature(None, papers(), REQUEST, ANALYSIS)
    assert none.available is False and none.method == "statistics-only"
    assert none.executive_summary == "" and none.themes == []
    assert [y.year for y in none.evolution] == [2024, 2025, 2026]

    llm = FakeLLM()
    single = await synthesize_literature(llm, papers(1), REQUEST, ANALYSIS)
    assert single.available is False and llm.prompts == []

    with pytest.raises(LLMError):
        failing = FakeLLM(fail={"SynthesisOutput": LLMError("truncated", "cut off")})
        await synthesize_literature(failing, papers(), REQUEST, ANALYSIS)


def test_citation_checker_edge_cases():
    check = CitationChecker(papers(2))
    assert check.refs(["P1", "p2", "P3", "nonsense", "P1"]) == [1, 2]
    assert check.text("See [P1; P2] and [P9] .") == "See [1, 2] and."
    assert check.text("No citations here.") == "No citations here."
    assert check.removed == 3
    assert check.text("Both [P1 P2], again [ p1 ,P2 , ] and [P1;P2;].") == (
        "Both [1, 2], again [1, 2] and [1, 2]."
    )
    assert check.split("Shown twice [P2 P1].", ["P1"]) == ("Shown twice [2, 1].", [1, 2])
    # An ID with thousands of digits is not a number worth converting.
    assert check.refs(["P" + "9" * 5000]) == [] and check.text("[P" + "9" * 5000 + "]")


def test_a_citation_inside_a_sentence_stays_in_the_sentence():
    """Seen in a live report: "10 questions in [P2], 40 in [P1]" came out as
    "10 questions in, 40 in", because every marker was taken out of the text."""
    check = CitationChecker(papers(3))
    text, refs = check.split(
        "Question sets are small (10 questions in [P2], 40 in [P1, P3]), as [P1] notes [P9].",
        ["P3", "P2", "P77"],
    )
    assert text == "Question sets are small (10 questions in [2], 40 in [1, 3]), as [1] notes."
    assert refs == [3, 2, 1]
    assert check.removed == 2  # P77 and P9, each counted once

    # Text that is nothing but markers is no statement.
    assert check.split("[P1] [P2].", []) == ("", [1, 2])
    assert check.point(CitedPointOutput(text="[P1]", paper_ids=[], basis="reported")) is None


def test_a_paper_named_by_its_bare_id_becomes_a_citation():
    """Seen in a live report: "P3 calls for separate evaluation, and P4 notes ..." reached
    the reader with the internal IDs in it."""
    check = CitationChecker(papers(3))
    text, refs = check.split("Only P1 audits this; P2 and [P3] do not. P9 is not a paper.", [])
    assert text == "Only [1] audits this; [2] and [3] do not. P9 is not a paper."
    assert refs == [3, 1, 2] and check.removed == 0
    assert check.text("Found in P1, p2 and P3.") == "Found in [1], p2 and [3]."
    # Tokens that only look like an ID are left alone.
    untouched = "p53, P2Y12, P-1, P1-weighted, CYP1/P2 and P450 are not citations."
    assert check.text(untouched) == untouched


def test_a_bare_id_that_is_a_word_of_the_field_is_not_a_citation():
    selected = papers(3)
    selected[0].abstract = "We measure the P3 amplitude in an oddball task."
    check = CitationChecker(selected)
    text, refs = check.split("The P3 amplitude falls with age, as P2 and [P1] report.", [])
    assert text == "The P3 amplitude falls with age, as [2] and [1] report."
    assert refs == [1, 2]


def test_a_malformed_citation_list_cannot_stall_the_session():
    """Seen in review: 26 space-separated IDs in an unclosed list took ten seconds, and
    each further ID doubled it. The work is done on the server's event loop."""
    check = CitationChecker(papers(2))
    ids = " ".join(f"P{n}" for n in range(1, 400))
    started = time.perf_counter()
    for text in (f"[{ids} and others]", f"[{ids}", f"[{ids},,]", "[" * 5000 + ids, f"[{ids} " * 30):
        check.text(text, max_length=200_000)
        check.split(text, [], max_length=200_000)
    assert time.perf_counter() - started < 2
    assert check.text(f"Many agree [{ids}].", max_length=200_000) == "Many agree [1, 2]."


# --- verification --------------------------------------------------------------------------


def registry_http(crossref_items=(), datacite=None, doi_org=None, crossref_status=200):
    def crossref(request):
        if crossref_status != 200:
            return httpx.Response(crossref_status)
        return json_response(crossref_payload(list(crossref_items)))

    return make_http({
        "api.crossref.org": crossref,
        "api.datacite.org": datacite or (lambda request: httpx.Response(404, text="{}")),
        "doi.org": doi_org or (lambda request: json_response({"responseCode": 100}, status=404)),
    })  # fmt: skip


async def verify(papers_, http):
    crossref = CrossrefProvider(http, Settings(llm_provider="none"))
    limitations = await verify_papers(papers_, crossref, http)
    return limitations


async def test_doi_verified_against_crossref():
    paper = make_paper(
        "Example study 1 of federated learning in medical imaging",
        doi="10.1234/example.1",
        year=2025,
    )
    http = registry_http([crossref_item(1)])
    assert await verify([paper], http) == []
    assert paper.verification.status is VerificationStatus.VERIFIED
    assert "DOI found in Crossref registry" in paper.verification.checks
    assert "Title matches registry record" in paper.verification.checks


async def test_title_or_year_mismatch_is_a_conflict():
    wrong_title = make_paper("A completely different title about soil", doi="10.1234/example.1")
    wrong_year = make_paper(
        "Example study 2 of federated learning in medical imaging",
        doi="10.1234/example.2",
        year=2019,
    )
    http = registry_http([crossref_item(1), crossref_item(2)])
    await verify([wrong_title, wrong_year], http)
    assert wrong_title.verification.status is VerificationStatus.CONFLICT
    assert "Title differs" in wrong_title.verification.issues[0]
    assert wrong_year.verification.status is VerificationStatus.CONFLICT
    assert "year differs" in wrong_year.verification.issues[0]


async def test_author_name_differences_do_not_cause_a_conflict():
    same_person = make_paper(
        "Example study 1 of federated learning in medical imaging",
        doi="10.1234/example.1",
        authors=("Example, A.",),
    )
    other_person = make_paper(
        "Example study 2 of federated learning in medical imaging",
        doi="10.1234/example.2",
        authors=("Zed Unrelated",),
    )
    await verify([same_person, other_person], registry_http([crossref_item(1), crossref_item(2)]))
    assert same_person.verification.status is VerificationStatus.VERIFIED
    assert other_person.verification.status is VerificationStatus.PARTIAL


async def test_titles_and_names_in_other_scripts_are_compared_properly():
    """A Chinese title that matches its registry record is verified, not a "conflict"."""
    title = "基于深度学习的医学图像合成：方法、应用与未来方向"
    same = make_paper(title, doi="10.1234/example.1", authors=("张伟",))
    romanised = make_paper(title, doi="10.1234/example.2", authors=("Wei Zhang",))
    other_author = make_paper(title, doi="10.1234/example.3", authors=("李娜",))
    wrong = make_paper(
        "联邦学习在地质钻进过程中的应用研究", doi="10.1234/example.4", authors=("张伟",)
    )
    items = [crossref_item(n, title=[title], author=[{"name": "张伟"}]) for n in (1, 2, 3, 4)]
    await verify([same, romanised, other_author, wrong], registry_http(items))
    assert same.verification.status is VerificationStatus.VERIFIED
    assert "Title matches registry record" in same.verification.checks
    # The same person romanised by one source cannot be told apart by spelling: no complaint.
    assert romanised.verification.status is VerificationStatus.VERIFIED
    # Two different names in the same script are a real difference.
    assert other_author.verification.status is VerificationStatus.PARTIAL
    assert wrong.verification.status is VerificationStatus.CONFLICT
    assert "Title differs" in wrong.verification.issues[0]


async def test_registry_retraction_is_propagated():
    item = crossref_item(1, **{"updated-by": [{"type": "retraction", "DOI": "10.1234/notice"}]})
    paper = make_paper(
        "Example study 1 of federated learning in medical imaging", doi="10.1234/example.1"
    )
    await verify([paper], registry_http([item]))
    assert paper.is_retracted is True
    assert any(flag.startswith("RETRACTED") for flag in paper.flags)


async def test_crossref_sourced_and_arxiv_records():
    from_crossref = make_paper(doi="10.1234/example.9", source="crossref")
    from_arxiv = make_paper(
        "Example preprint",
        doi=None,
        source="arxiv",
        identifiers={"arxiv": "2501.00001"},
        ptype=PublicationType.PREPRINT,
    )
    http = registry_http()
    await verify([from_crossref, from_arxiv], http)
    assert from_crossref.verification.status is VerificationStatus.VERIFIED
    assert from_arxiv.verification.status is VerificationStatus.VERIFIED
    assert http.calls == []  # nothing needed looking up


async def test_only_the_record_shown_counts_as_coming_from_the_registry():
    """A Crossref record tied to the entry by title says nothing about the entry's DOI."""
    journal = make_paper(doi="10.1234/example.1", source="openalex", year=2025)
    journal.versions = [
        PaperVersion(
            provider="openalex", publication_type=PublicationType.JOURNAL_ARTICLE,
            doi="10.1234/example.1",
        )
    ]  # fmt: skip
    posted = make_paper(doi="10.1234/posted.1", source="crossref", ptype=PublicationType.PREPRINT)
    posted.versions = [
        PaperVersion(
            provider="crossref", publication_type=PublicationType.PREPRINT, doi="10.1234/posted.1"
        )
    ]
    paper = deduplicate([journal, posted])[0]
    assert paper.doi == "10.1234/example.1" and paper.sources == ["openalex", "crossref"]
    assert paper.own_sources == ["openalex"]

    http = registry_http([crossref_item(1, title=[paper.title])])
    await verify([paper], http)
    # The DOI is looked up, not waved through because Crossref is among the sources.
    assert [call.url.params["filter"] for call in http.calls] == ["doi:10.1234/example.1"]
    assert paper.verification.status is VerificationStatus.VERIFIED
    assert paper.verification.checks[0] == "DOI found in Crossref registry"
    assert not any("sources" in check for check in paper.verification.checks)

    # A record without a DOI is not "retrieved directly from arXiv" because a preprint
    # with the same title was found beside it.
    plain = make_paper("Example record that has no identifier of its own", doi=None)
    plain.versions = [
        PaperVersion(provider="openalex", publication_type=PublicationType.JOURNAL_ARTICLE)
    ]
    preprint = make_paper(
        "Example record that has no identifier of its own", doi=None, source="arxiv",
        ptype=PublicationType.PREPRINT, identifiers={"arxiv": "2501.00009"},
    )  # fmt: skip
    preprint.versions = [
        PaperVersion(
            provider="arxiv", publication_type=PublicationType.PREPRINT,
            url="https://arxiv.org/abs/2501.00009",
        )
    ]  # fmt: skip
    merged = deduplicate([plain, preprint])[0]
    await verify([merged], registry_http())
    assert merged.sources == ["openalex", "arxiv"]
    assert merged.verification.status is VerificationStatus.UNVERIFIED


async def test_records_under_one_identifier_are_named_as_such():
    paper = make_paper(doi="10.1234/example.1", year=2025)
    paper.sources = ["openalex", "europepmc"]
    await verify([paper], registry_http([crossref_item(1, title=[paper.title])]))
    assert paper.verification.checks[-1] == (
        "Listed under the same identifier by 2 sources: openalex, europepmc"
    )


@pytest.mark.parametrize(
    "answer",
    [
        {"data": {"attributes": ["not", "a", "mapping"]}},
        {"data": ["unexpected"]},
        {"data": {"attributes": {"titles": "one string"}}},
        {"data": {"attributes": {"titles": [{"title": 7}], "creators": {"name": "x"}}}},
        ["a list at the top"],
        {"data": {"attributes": {"titles": [{"title": "Example title"}], "creators": [5]}}},
    ],
)
async def test_an_oddly_shaped_registry_answer_is_not_fatal(answer):
    paper = make_paper("Example title", doi="10.48550/arxiv.2501.00001", year=2025)
    other = make_paper("Example with registered DOI", doi="10.9999/registered")

    def datacite(request):
        if request.url.path.endswith("2501.00001"):
            return json_response(answer)
        return httpx.Response(404, text="{}")

    http = registry_http(
        datacite=datacite, doi_org=lambda request: json_response({"responseCode": 1})
    )
    assert await verify([paper, other], http) == []
    assert paper.verification.status in (
        VerificationStatus.VERIFIED,  # the last answer is readable apart from its author
        VerificationStatus.PARTIAL,
    )
    assert other.verification.status is VerificationStatus.PARTIAL


async def test_an_unexpected_error_leaves_one_paper_unverified_and_says_so(monkeypatch):
    async def broken(http, doi, use_cache):
        raise RuntimeError("no such attribute")

    monkeypatch.setattr(verify_module, "_datacite_record", broken)
    first = make_paper("Example title", doi="10.48550/arxiv.2501.00001")
    second = make_paper(doi="10.1234/example.9", source="crossref")
    notes = await verify([first, second], registry_http())
    assert first.verification.status is VerificationStatus.UNVERIFIED
    assert "could not be read" in first.verification.issues[0]
    assert second.verification.status is VerificationStatus.VERIFIED
    assert notes == [
        "1 paper(s) could not be verified because a registry answered in an unexpected form."
    ]


async def test_datacite_doi_is_verified_against_datacite():
    datacite = lambda request: json_response({"data": {"attributes": {  # noqa: E731
        "titles": [{"title": "Example preprint on federated imaging"}],
        "publicationYear": 2025,
        "creators": [{"name": "Example, Ada", "familyName": "Example"}],
    }}})  # fmt: skip
    paper = make_paper(
        "Example preprint on federated imaging", doi="10.48550/arxiv.2501.00001", year=2025
    )
    await verify([paper], registry_http(datacite=datacite))
    assert paper.verification.status is VerificationStatus.VERIFIED
    assert "DOI found in DataCite registry" in paper.verification.checks


async def test_unknown_doi_states():
    resolves = make_paper("Example with registered DOI", doi="10.9999/registered")
    missing = make_paper("Example with fabricated DOI", doi="10.9999/fabricated")

    def doi_org(request):
        if request.url.path.endswith("registered"):
            return json_response({"responseCode": 1, "values": []})
        return json_response({"responseCode": 100}, status=404)

    await verify([resolves, missing], registry_http(doi_org=doi_org))
    assert resolves.verification.status is VerificationStatus.PARTIAL
    assert "not cross-checked" in resolves.verification.issues[0]
    assert missing.verification.status is VerificationStatus.CONFLICT
    assert "not registered" in missing.verification.issues[0]


async def test_papers_without_identifiers_are_unverified_not_guessed():
    lonely = make_paper("Example record without identifiers", doi=None)
    two_sources = make_paper("Example record found twice", doi=None)
    two_sources.sources = ["openalex", "semanticscholar"]
    await verify([lonely, two_sources], registry_http())
    assert lonely.verification.status is VerificationStatus.UNVERIFIED
    assert two_sources.verification.status is VerificationStatus.PARTIAL


async def test_registry_outage_is_reported_not_hidden():
    paper = make_paper(doi="10.1234/example.1")
    http = registry_http(
        crossref_status=503,
        datacite=lambda request: httpx.Response(503),
        doi_org=lambda request: httpx.Response(503),
    )
    limitations = await verify([paper], http)
    assert any("Crossref DOI verification was incomplete" in note for note in limitations)
    assert paper.verification.status is VerificationStatus.UNVERIFIED
    assert "could not be checked" in paper.verification.issues[0]


async def test_a_formula_marked_up_by_the_registry_is_not_a_title_conflict():
    """Seen live: OpenAlex gave "Li15P4S16Cl3", Crossref the same with <sub> markup."""
    paper = make_paper(
        "Strategies of Enhancing Ionic Conductivity in Model Solid\u2010State Electrolyte Li15P4S16Cl3",
        doi="10.1234/example.1",
        year=2025,
    )
    marked_up = (
        "Strategies of Enhancing Ionic Conductivity in Model Solid\u2010State Electrolyte "
        "Li<sub>15</sub>P<sub>4</sub>S<sub>16</sub>Cl<sub>3</sub>"
    )
    assert await verify([paper], registry_http([crossref_item(1, title=[marked_up])])) == []
    assert paper.verification.status is VerificationStatus.VERIFIED
    assert "Title matches registry record" in paper.verification.checks

    # A registry that spaces the formula out is the same title too.
    spaced = make_paper(paper.title, doi="10.1234/example.1", year=2025)
    plain = marked_up.split("Li<sub>")[0] + "Li 15 P 4 S 16 Cl 3"
    await verify([spaced], registry_http([crossref_item(1, title=[plain])]))
    assert spaced.verification.status is VerificationStatus.VERIFIED


async def test_a_briefly_rate_limited_registry_lookup_is_retried():
    """Crossref refusing a lookup a few times must not leave the papers unconfirmed."""
    answers = iter([429, 429, 503, 429])

    def busy_then_fine(request):
        status = next(answers, 200)
        if status != 200:
            return httpx.Response(status)
        return json_response(crossref_payload([crossref_item(1)]))

    paper = make_paper(
        "Example study 1 of federated learning in medical imaging", doi="10.1234/example.1"
    )
    http = make_http({"api.crossref.org": busy_then_fine, "doi.org": lambda r: httpx.Response(503)})
    assert await verify([paper], http) == []
    assert paper.verification.status is VerificationStatus.VERIFIED
    assert len(http.calls) == 5  # four refusals, then the answer


async def test_preprint_doi_older_than_the_published_year_is_not_a_conflict():
    datacite = lambda request: json_response({"data": {"attributes": {  # noqa: E731
        "titles": [{"title": "Example cross learning for medical image segmentation"}],
        "publicationYear": 2022,
        "creators": [{"name": "Example, Ada"}],
    }}})  # fmt: skip
    published = make_paper(
        "Example cross learning for medical image segmentation",
        doi="10.48550/arxiv.2204.00001",
        year=2024,
    )
    await verify([published], registry_http(datacite=datacite))
    assert published.verification.status is VerificationStatus.PARTIAL
    assert "earlier preprint version (2022)" in published.verification.issues[0]

    # Crossref posted-content (bioRxiv-style) DOIs get the same treatment...
    preprint_item = crossref_item(1, type="posted-content", issued={"date-parts": [[2022, 5]]})
    later = make_paper(
        "Example study 1 of federated learning in medical imaging",
        doi="10.1234/example.1",
        year=2025,
    )
    # ...but a registry year that is LATER than the record is still a conflict.
    future_item = crossref_item(2, issued={"date-parts": [[2029, 1]]})
    wrong = make_paper(
        "Example study 2 of federated learning in medical imaging",
        doi="10.1234/example.2",
        year=2025,
    )
    await verify([later, wrong], registry_http([preprint_item, future_item]))
    assert later.verification.status is VerificationStatus.PARTIAL
    assert wrong.verification.status is VerificationStatus.CONFLICT
