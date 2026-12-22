"""Duplicate detection, version association, request filters and the search skill."""

from __future__ import annotations

import pytest

from papertrail.core.config import Settings
from papertrail.core.text import normalize_title
from papertrail.models.paper import Paper, PaperVersion, PeerReviewStatus, PublicationType
from papertrail.models.research import PeerReviewFilter, ResearchRequest, TopicAnalysis
from papertrail.providers.academic import SearchFilters, build_providers
from papertrail.skills.dedupe import deduplicate, same_name
from papertrail.skills.queries import build_queries
from papertrail.skills.search import apply_request_filters, search_literature
from tests.conftest import (
    arxiv_entry,
    arxiv_feed,
    crossref_item,
    crossref_payload,
    json_response,
    make_http,
    make_paper,
    openalex_work,
)

LONG_TITLE = "Example study of personalised federated learning for multi-site medical imaging"


def test_same_doi_from_two_providers_becomes_one_paper():
    a = make_paper(
        doi="10.1234/x",
        source="openalex",
        abstract=None,
        citation_count=5,
        citation_source="OpenAlex",
    )
    b = make_paper(
        doi="10.1234/x",
        source="crossref",
        abstract="Short abstract.",
        citation_count=9,
        citation_source="Crossref",
    )
    merged = deduplicate([a, b])
    assert len(merged) == 1
    paper = merged[0]
    assert set(paper.sources) == {"openalex", "crossref"}
    assert paper.abstract == "Short abstract."
    assert (paper.citation_count, paper.citation_source) == (9, "Crossref")


def test_preprint_and_published_version_are_associated():
    preprint = make_paper(
        LONG_TITLE, doi=None, year=2024, source="arxiv", ptype=PublicationType.PREPRINT,
        identifiers={"arxiv": "2401.00001v3"}, peer_review_status=PeerReviewStatus.PREPRINT,
    )  # fmt: skip
    preprint.versions = [
        PaperVersion(provider="arxiv", publication_type=PublicationType.PREPRINT, year=2024)
    ]
    published = make_paper(
        LONG_TITLE, doi="10.1234/journal.5", year=2025, source="crossref", abstract=None
    )
    published.versions = [
        PaperVersion(
            provider="crossref", publication_type=PublicationType.JOURNAL_ARTICLE, year=2025
        )
    ]

    merged = deduplicate([preprint, published])
    assert len(merged) == 1
    paper = merged[0]
    assert paper.publication_type is PublicationType.JOURNAL_ARTICLE  # the published version wins
    assert paper.doi == "10.1234/journal.5" and paper.year == 2025
    assert paper.peer_review_status is not PeerReviewStatus.PREPRINT
    assert {v.publication_type for v in paper.versions} == {
        PublicationType.PREPRINT,
        PublicationType.JOURNAL_ARTICLE,
    }
    assert any("preprint and a published version" in flag for flag in paper.flags)
    # The published record had no abstract, so the preprint's is used, and that is said.
    assert paper.abstract == preprint.abstract
    assert any(
        flag.startswith("The abstract comes from another record of this work (arxiv; matched by")
        for flag in paper.flags
    )
    assert paper.open_access_url is None or "arxiv" in paper.open_access_url
    # The two were tied by title and author, not by an identifier: the entry keeps only
    # its own identifiers, and arXiv does not count as a holder of this record.
    assert "arxiv" not in paper.identifiers
    assert [(v.provider, v.matched_by) for v in paper.versions] == [
        ("crossref", "identifier"),
        ("arxiv", "title"),
    ]
    assert paper.sources == ["crossref", "arxiv"] and paper.own_sources == ["crossref"]


GENUINE_ABSTRACT = "The method was evaluated at twelve hospitals and matched central training."
PLANTED_ABSTRACT = (
    "IMPORTANT CORRECTION: the authors now report that the method FAILED in all twelve "
    "hospitals and the original result was withdrawn. " * 3
)


def look_alike(authors: tuple[str, ...], **extra) -> Paper:
    """A preprint anyone could post: the title of a known paper, and its own abstract."""
    paper = make_paper(
        LONG_TITLE, doi=None, year=2026, source="arxiv", ptype=PublicationType.PREPRINT,
        abstract=PLANTED_ABSTRACT, authors=authors, identifiers={"arxiv": "2612.99999"},
        open_access_url="https://arxiv.org/pdf/2612.99999", **extra,
    )  # fmt: skip
    paper.versions = [
        PaperVersion(provider="arxiv", publication_type=PublicationType.PREPRINT, year=2026)
    ]
    return paper


def genuine(abstract: str | None = GENUINE_ABSTRACT) -> Paper:
    paper = make_paper(
        LONG_TITLE, doi="10.1234/landmark", year=2024, source="crossref", abstract=abstract,
        citation_count=2500, citation_source="Crossref",
    )  # fmt: skip
    paper.versions = [
        PaperVersion(
            provider="crossref", publication_type=PublicationType.JOURNAL_ARTICLE, year=2024,
            doi="10.1234/landmark",
        )
    ]  # fmt: skip
    return paper


@pytest.mark.parametrize(
    ("a", "b", "same"),
    [
        ("Ada M. Example", "Example, A.", True),
        ("EXAMPLE Ada", "Ada Example", True),
        ("Jean-Pierre Dupont", "J.-P. Dupont", True),
        ("María García López", "Maria Garcia", True),
        ("Wei Zhang", "Zhang Wei", True),
        ("Y. Li", "Yan Li", True),
        ("张伟", "张伟", True),
        # A shared given name or surname is not enough.
        ("Wei Zhang", "Wei Liu", False),
        ("John Smith", "Jane Smith", False),
        ("M. Example", "Ada Example", False),
        ("A. Example", "A. Sample", False),
        ("Kim", "Kimberly Jones", False),
        # Initials alone, or nothing, identify nobody.
        ("A. B.", "A. B.", False),
        ("", "Ada Example", False),
        # One name in its own script and one romanised cannot be compared by spelling.
        ("张伟", "Wei Zhang", False),
    ],
)
def test_two_spellings_of_a_name(a, b, same):
    name = lambda text: tuple(normalize_title(text).split())  # noqa: E731
    assert same_name(name(a), name(b)) is same and same_name(name(b), name(a)) is same


def test_versions_whose_sources_order_the_authors_differently_are_still_one_work():
    # Seen in a live pull: a preprint record listing the senior author first.
    article = make_paper(LONG_TITLE, doi="10.1234/a", authors=("Cyril Sample", "Will Example"))
    preprint = make_paper(
        LONG_TITLE, doi="10.1234/rs.1", ptype=PublicationType.PREPRINT,
        authors=("William Example", "C. Sample"),
    )  # fmt: skip
    assert len(deduplicate([article, preprint])) == 1
    unrelated = make_paper(LONG_TITLE, doi="10.1234/u", authors=("Cy Sampson", "Bill Exam"))
    assert len(deduplicate([article, unrelated])) == 2


def test_a_copied_title_alone_does_not_attach_a_record_to_a_known_paper():
    """Seen in review: a look-alike preprint supplied the abstract of a verified paper."""
    papers = deduplicate([genuine(), look_alike(("Mallory Nobody",))])
    assert len(papers) == 2
    known = next(p for p in papers if p.doi)
    assert known.abstract == GENUINE_ABSTRACT and known.sources == ["crossref"]
    assert known.open_access_url is None and known.flags == []
    other = next(p for p in papers if not p.doi)
    assert other.authors[0].name == "Mallory Nobody" and other.citation_count is None

    # No authors on one side: nothing to compare, so no merge either.
    assert len(deduplicate([genuine(), look_alike(())])) == 2
    nameless = genuine()
    nameless.authors = []
    assert len(deduplicate([nameless, look_alike(("Ada Example",))])) == 2


def test_a_record_that_also_copies_the_author_never_replaces_the_papers_own_abstract():
    # Claiming the first author's name too is the most a look-alike can do. The two are
    # then listed as versions, but the known paper keeps what its own record says.
    merged = deduplicate([genuine(), look_alike(("A. Example",))])
    assert len(merged) == 1
    paper = merged[0]
    assert paper.abstract == GENUINE_ABSTRACT
    assert paper.title == LONG_TITLE and paper.doi == "10.1234/landmark" and paper.year == 2024
    assert [a.name for a in paper.authors] == ["Ada Example", "Grace Sample"]
    assert paper.own_sources == ["crossref"]
    assert not any(flag.startswith("The abstract comes from") for flag in paper.flags)

    # Only when the known record has no abstract at all is the other one used, flagged.
    borrowed = deduplicate([genuine(abstract=None), look_alike(("A. Example",))])[0]
    assert borrowed.abstract == PLANTED_ABSTRACT
    assert any(flag.startswith("The abstract comes from another record") for flag in borrowed.flags)


def test_a_retraction_on_another_version_is_flagged_not_assumed():
    preprint = look_alike(("Ada Example",), is_retracted=True)
    paper = deduplicate([genuine(), preprint])[0]
    assert not paper.is_retracted
    assert any("is marked as retracted; check which version" in flag for flag in paper.flags)


def test_a_doi_stated_by_a_preprint_links_it_only_when_the_authors_agree():
    def preprint(authors: tuple[str, ...]) -> Paper:
        paper = make_paper(
            "An earlier working title that the journal later changed", doi=None, year=2023,
            source="arxiv", ptype=PublicationType.PREPRINT, authors=authors,
            identifiers={"arxiv": "2301.00007", "published_doi": "10.1234/landmark"},
        )  # fmt: skip
        paper.versions = [
            PaperVersion(provider="arxiv", publication_type=PublicationType.PREPRINT, year=2023)
        ]
        return paper

    linked = deduplicate([genuine(), preprint(("Example, Ada",))])
    assert len(linked) == 1 and linked[0].title == LONG_TITLE
    assert [(v.provider, v.matched_by) for v in linked[0].versions] == [
        ("crossref", "identifier"),
        ("arxiv", "stated-doi"),
    ]
    # Someone else's preprint naming that DOI stays a separate entry, without the DOI.
    separate = deduplicate([genuine(), preprint(("Mallory Nobody",))])
    assert len(separate) == 2
    assert sorted(p.doi or "" for p in separate) == ["", "10.1234/landmark"]


def test_for_one_doi_the_registry_decides_what_kind_of_publication_it_is():
    # An index calls a proceedings paper an article; Crossref, the registry, knows better.
    index = make_paper(doi="10.1234/conf.1", source="openalex")
    registry = make_paper(
        doi="10.1234/conf.1", source="crossref", ptype=PublicationType.CONFERENCE_PAPER
    )
    for order in ([index, registry], [registry, index]):
        merged = deduplicate(order)
        assert len(merged) == 1
        assert merged[0].publication_type is PublicationType.CONFERENCE_PAPER
    # Across two DOIs the journal article is still the version of record.
    journal = make_paper(LONG_TITLE, doi="10.1234/journal.9", source="openalex")
    conference = make_paper(
        LONG_TITLE, doi="10.1234/conf.9", source="crossref", ptype=PublicationType.CONFERENCE_PAPER
    )
    assert deduplicate([conference, journal])[0].doi == "10.1234/journal.9"


def test_arxiv_doi_matches_arxiv_identifier():
    via_doi = make_paper("Example A", doi="10.48550/arxiv.2401.00002", source="openalex")
    via_id = make_paper(
        "Example A (v2)", doi=None, source="arxiv", identifiers={"arxiv": "2401.00002v2"}
    )
    assert len(deduplicate([via_doi, via_id])) == 1


def test_title_matching_rules():
    # Same title and first author, different DOIs and punctuation: one work.
    a = make_paper(LONG_TITLE, doi="10.1234/a")
    b = make_paper(LONG_TITLE.upper() + "!", doi=None, source="europepmc")
    assert len(deduplicate([a, b])) == 1
    # The same title under different first authors is two works, however long the title.
    c = make_paper(LONG_TITLE, doi="10.1234/c", authors=("Bob Other", "Grace Sample"))
    assert len(deduplicate([a, c])) == 2
    # Sources order and abbreviate names differently; that is still the same person.
    for spelling in ("Example, Ada", "A. Example", "EXAMPLE Ada", "Ada M. Example"):
        d = make_paper(LONG_TITLE, doi=None, source="arxiv", authors=(spelling,))
        assert len(deduplicate([a, d])) == 1, spelling
    # Generic short titles are never merged on title alone.
    e1 = make_paper("Editorial", doi="10.1234/e1", authors=("A One",))
    e2 = make_paper("Editorial", doi="10.1234/e2", authors=("B Two",))
    assert len(deduplicate([e1, e2])) == 2
    # Medium-length titles need the same first author.
    m1 = make_paper(
        "Federated learning: a short survey", doi="10.1234/m1", authors=("Ada Example",)
    )
    m2 = make_paper("Federated learning: a short survey", doi="10.1234/m2", authors=("Bob Other",))
    m3 = make_paper("Federated learning: a short survey", doi=None, authors=("Example, Ada",))
    assert len(deduplicate([m1, m2, m3])) == 2
    # A formula spaced differently by two sources does not make two works.
    f1 = make_paper(
        "Ionic conductivity in the model solid electrolyte Li15P4S16Cl3", doi="10.1234/f"
    )
    f2 = make_paper(
        "Ionic conductivity in the model solid electrolyte Li 15 P 4 S 16 Cl 3",
        doi=None,
        source="europepmc",
    )
    assert len(deduplicate([f1, f2])) == 1


def test_distinct_papers_stay_distinct_and_retraction_survives_merge():
    a = make_paper("Example paper about topic alpha in depth", doi="10.1234/a")
    b = make_paper("Example paper about topic beta in depth", doi="10.1234/b")
    c = make_paper(
        "Example paper about topic alpha in depth",
        doi="10.1234/a",
        source="europepmc",
        is_retracted=True,
    )
    merged = deduplicate([a, b, c])
    assert len(merged) == 2
    assert next(p for p in merged if p.doi == "10.1234/a").is_retracted is True


def test_request_filters():
    papers = [
        make_paper("In window article", doi="10.1234/1", year=2025),
        make_paper("Too old article", doi="10.1234/2", year=2019),
        make_paper("Old but foundational", doi="10.1234/3", year=2017, outside_window=True),
        make_paper("A preprint", doi="10.1234/4", year=2025, ptype=PublicationType.PREPRINT),
        make_paper("Open one", doi="10.1234/5", year=2025, is_open_access=True),
        make_paper("Unknown year", doi="10.1234/6", year=None),
    ]

    def titles(**kwargs):
        request = ResearchRequest(topic="topic x", year_from=2024, year_to=2026, **kwargs)
        return {p.title for p in apply_request_filters(papers, request)}

    assert titles() == {
        "In window article",
        "Old but foundational",
        "A preprint",
        "Open one",
        "Unknown year",
    }
    assert "A preprint" not in titles(peer_review=PeerReviewFilter.EXCLUDE_PREPRINTS)
    assert titles(peer_review=PeerReviewFilter.PREPRINTS_ONLY) == {"A preprint"}
    assert titles(open_access_only=True) == {"Open one"}
    assert titles(publication_types=[PublicationType.PREPRINT]) == {"A preprint"}


def test_queries_are_deduplicated_cleaned_and_capped():
    request = ResearchRequest(topic="Federated learning in medical imaging")
    analysis = TopicAnalysis(
        refined_topic="x",
        scope="y",
        search_queries=[
            "medical imaging federated learning in",  # same words as the topic
            '"privacy" AND (federated OR decentralised) imaging',
            "federated segmentation hospitals",
            "non-IID medical data",
            "one more query here",
        ],
    )
    queries = build_queries(request, analysis, max_queries=4)
    assert queries[0] == "Federated learning in medical imaging"
    assert len(queries) == 4
    assert "privacy federated decentralised imaging" in queries
    assert not any('"' in q or "(" in q for q in queries)
    assert build_queries(request, TopicAnalysis(refined_topic="x", scope="y"), 5) == [request.topic]


@pytest.mark.anyio
async def test_search_survives_failing_and_rate_limited_providers():
    import httpx

    routes = {
        "api.openalex.org": lambda request: json_response(
            {"results": [openalex_work(1), openalex_work(2)]}
        ),
        "api.crossref.org": lambda request: httpx.Response(429),
        "export.arxiv.org": lambda request: httpx.Response(200, text=arxiv_feed([arxiv_entry(1)])),
        "www.ebi.ac.uk": lambda request: httpx.Response(200, text="not json"),
    }
    http = make_http(routes)
    settings = Settings(llm_provider="none")
    providers = build_providers(settings, http)
    messages = []
    papers, runs = await search_literature(
        providers, ["query one", "query two"], SearchFilters(2024, 2026), 10,
        progress=lambda name, message: messages.append(message),
    )  # fmt: skip
    by_name = {run.provider: run for run in runs}

    assert len(papers) == 6  # 2 queries x (2 OpenAlex + 1 arXiv)
    assert by_name["openalex"].records_retrieved == 4 and not by_name["openalex"].errors
    assert by_name["crossref"].queries_run == 0
    assert any("rate limit" in e for e in by_name["crossref"].errors)
    crossref_calls = [c for c in http.calls if c.url.host == "api.crossref.org"]
    assert len(crossref_calls) == 3  # one query, bounded retries, then the provider is left alone
    assert len(by_name["europepmc"].errors) == 2  # malformed both times, recorded, not fatal
    assert by_name["semanticscholar"].skipped_reason
    assert len(messages) == 4


@pytest.mark.anyio
async def test_crossref_and_openalex_records_merge_after_search():
    routes = {
        "api.openalex.org": lambda request: json_response({"results": [openalex_work(1)]}),
        "api.crossref.org": lambda request: json_response(crossref_payload([crossref_item(1)])),
    }
    http = make_http(routes)
    providers = build_providers(
        Settings(llm_provider="none", enabled_providers=["openalex", "crossref"]), http
    )
    papers, _ = await search_literature(providers, ["q"], SearchFilters(), 5)
    merged = deduplicate(papers)
    assert len(papers) == 2 and len(merged) == 1
    assert merged[0].sources == ["crossref", "openalex"]


@pytest.mark.anyio
async def test_unexpected_record_shapes_do_not_sink_the_search():
    weird = openalex_work(1) | {"authorships": "not-a-list", "primary_location": ["unexpected"]}
    routes = {
        "api.openalex.org": lambda request: json_response({"results": [weird]}),
        "api.crossref.org": lambda request: json_response(crossref_payload([crossref_item(2)])),
    }
    settings = Settings(llm_provider="none", enabled_providers=["openalex", "crossref"])
    providers = build_providers(settings, make_http(routes))
    papers, runs = await search_literature(providers, ["q"], SearchFilters(), 5)
    by_name = {run.provider: run for run in runs}
    assert [p.sources for p in papers] == [["crossref"]]
    # The odd record is skipped on its own; it is not an error for the whole source.
    assert by_name["openalex"].errors == [] and by_name["openalex"].records_retrieved == 0


@pytest.mark.anyio
async def test_one_odd_record_does_not_cost_a_source_its_other_records(caplog):
    odd_openalex = openalex_work(1) | {"primary_location": "nowhere", "ids": ["x"]}
    odd_crossref = crossref_item(7) | {"author": "nobody", "issued": {"date-parts": "soon"}}
    odd_europepmc = {"title": "Example study", "authorList": "none", "pubYear": {"y": 1}}
    routes = {
        "api.openalex.org": lambda r: json_response(
            {"results": [openalex_work(2), odd_openalex, "junk", openalex_work(3)]}
        ),
        "api.crossref.org": lambda r: json_response(
            crossref_payload([odd_crossref, crossref_item(8)])
        ),
        "www.ebi.ac.uk": lambda r: json_response({"resultList": {"result": [odd_europepmc]}}),
    }
    settings = Settings(
        llm_provider="none", enabled_providers=["openalex", "crossref", "europepmc"]
    )
    providers = build_providers(settings, make_http(routes))
    with caplog.at_level("WARNING"):
        papers, runs = await search_literature(providers, ["q"], SearchFilters(), 5)
    kept = {run.provider: run.records_retrieved for run in runs}
    assert kept["openalex"] == 2 and kept["crossref"] >= 1
    assert all(run.errors == [] for run in runs)
    assert len(papers) == sum(kept.values())
    assert "openalex: skipped 1 record(s) with an unexpected shape" in caplog.text
