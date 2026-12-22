"""Academic providers: metadata normalisation, request parameters, pagination, bad responses."""

from __future__ import annotations

import httpx
import pytest

from papertrail.core.cache import Cache
from papertrail.core.config import Settings
from papertrail.core.errors import ProviderError
from papertrail.models.paper import EvidenceLevel, PeerReviewStatus, PublicationType
from papertrail.providers.academic import (
    PROVIDER_CLASSES,
    SearchFilters,
    arxiv,
    build_providers,
    crossref,
    europepmc,
    openalex,
    semanticscholar,
)
from papertrail.providers.academic.base import plain_query
from tests.conftest import (
    arxiv_entry,
    arxiv_feed,
    crossref_item,
    crossref_payload,
    epmc_payload,
    epmc_result,
    json_response,
    make_http,
    openalex_work,
)

pytestmark = pytest.mark.anyio
FILTERS = SearchFilters(year_from=2024, year_to=2026)


def settings_with(**kwargs) -> Settings:
    return Settings(llm_provider="none", **kwargs)


# --- OpenAlex ------------------------------------------------------------------------------


def test_openalex_record_is_normalised():
    paper = openalex.parse_work(openalex_work(1))
    assert paper.key == "doi:10.1234/example.1"
    assert paper.doi == "10.1234/example.1"
    assert paper.abstract == "Federated learning for medical imaging study1."
    assert paper.evidence_level is EvidenceLevel.ABSTRACT
    assert [a.name for a in paper.authors] == ["Ada Example", "Grace Sample"]
    assert paper.authors[0].orcid == "0000-0001-0000-0001"
    assert paper.publication_type is PublicationType.JOURNAL_ARTICLE
    assert paper.peer_review_status is PeerReviewStatus.PUBLISHED_VENUE
    assert (paper.citation_count, paper.citation_source) == (10, "OpenAlex")
    assert paper.open_access_url == "https://example.org/oa/1.pdf"
    assert paper.identifiers["openalex"] == "W1001"


def test_openalex_types_preprints_and_missing_fields():
    repo = {"landing_page_url": "https://arxiv.org/abs/2501.00001", "version": "submittedVersion",
            "source": {"display_name": "arXiv", "type": "repository"}}  # fmt: skip
    preprint = openalex.parse_work(openalex_work(2, primary_location=repo, doi=None,
                                                 ids={"arxiv": "https://arxiv.org/abs/2501.00001"}))  # fmt: skip
    assert preprint.publication_type is PublicationType.PREPRINT
    assert preprint.peer_review_status is PeerReviewStatus.PREPRINT
    assert preprint.key == "arxiv:2501.00001"

    conference = openalex.parse_work(openalex_work(3, type="conference-paper"))
    assert conference.publication_type is PublicationType.CONFERENCE_PAPER

    bare = openalex.parse_work(
        {
            "id": "https://openalex.org/W9",
            "title": "Example title only",
            "abstract_inverted_index": None,
        }
    )
    assert bare.abstract is None and bare.year is None and bare.authors == []
    assert bare.evidence_level is EvidenceLevel.METADATA_ONLY

    assert openalex.parse_work({"id": "https://openalex.org/W9", "title": None}) is None
    assert openalex.parse_work(openalex_work(4, type="paratext")) is None
    assert openalex.parse_work(openalex_work(5, is_retracted=True)).is_retracted is True


async def test_openalex_sends_filters_and_keeps_the_key_out_of_the_url():
    http = make_http(
        {"api.openalex.org": lambda request: json_response({"results": [openalex_work(1)]})}
    )
    provider = openalex.OpenAlexProvider(http, settings_with(openalex_api_key="oa-secret"))
    papers = await provider.search(
        "federated learning: imaging, (2025)", SearchFilters(2024, 2026, open_access_only=True), 5
    )
    request = http.calls[0]
    assert len(papers) == 1
    assert request.url.params["search"] == "federated learning imaging 2025"
    assert request.url.params["filter"] == (
        "from_publication_date:2024-01-01,to_publication_date:2026-12-31,is_oa:true"
    )
    assert request.headers["authorization"] == "Bearer oa-secret"
    assert "oa-secret" not in str(request.url)


async def test_openalex_paginates_until_the_limit():
    def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        size = int(request.url.params["per_page"])
        return json_response({"results": [openalex_work(page * 100 + i) for i in range(size)]})

    http = make_http({"api.openalex.org": handler})
    provider = openalex.OpenAlexProvider(http, settings_with())
    papers = await provider.search("federated learning", FILTERS, 120)
    assert len(papers) == 120
    assert [c.url.params["page"] for c in http.calls] == ["1", "2", "3"]
    assert len({p.key for p in papers}) == 120


async def test_openalex_foundational_search_looks_before_the_window():
    http = make_http(
        {"api.openalex.org": lambda request: json_response({"results": [openalex_work(1)]})}
    )
    provider = openalex.OpenAlexProvider(http, settings_with())
    await provider.search_foundational("federated learning", 2024, 5)
    params = http.calls[0].url.params
    assert "to_publication_date:2023-12-31" in params["filter"]
    assert params["sort"] == "cited_by_count:desc"


@pytest.mark.parametrize("payload", [{"unexpected": True}, {"results": "nope"}, [1, 2, 3]])
async def test_openalex_malformed_payloads(payload):
    http = make_http({"api.openalex.org": lambda request: json_response(payload)})
    with pytest.raises(ProviderError) as error:
        await openalex.OpenAlexProvider(http, settings_with()).search("topic", FILTERS, 5)
    assert error.value.kind == "malformed"


async def test_empty_results_are_not_an_error():
    http = make_http({"api.openalex.org": lambda request: json_response({"results": []})})
    assert await openalex.OpenAlexProvider(http, settings_with()).search("topic", FILTERS, 5) == []


# --- Crossref ------------------------------------------------------------------------------


def test_crossref_record_is_normalised():
    paper = crossref.parse_item(crossref_item(1))
    assert paper.doi == "10.1234/example.1"
    assert paper.url == "https://doi.org/10.1234/example.1"
    assert paper.abstract == "Synthetic abstract text."
    assert (paper.year, paper.publication_date) == (2025, "2025-03")
    assert paper.authors[0].name == "Ada Example"
    assert paper.venue == "Journal of Example Studies"
    assert paper.peer_review_status is PeerReviewStatus.PUBLISHED_VENUE
    assert paper.citation_source == "Crossref"


def test_crossref_types_and_skipped_records():
    assert (
        crossref.parse_item(crossref_item(1, type="posted-content")).publication_type
        is PublicationType.PREPRINT
    )
    assert (
        crossref.parse_item(crossref_item(1, type="proceedings-article")).publication_type
        is PublicationType.CONFERENCE_PAPER
    )
    assert crossref.parse_item(crossref_item(1, type="journal-issue")) is None
    assert crossref.parse_item(crossref_item(1, title=[])) is None
    assert crossref.parse_item(crossref_item(1, DOI="garbage")) is None
    no_date = crossref.parse_item(crossref_item(1, issued={"date-parts": [[None]]}))
    assert no_date.year is None


def test_crossref_retractions_and_corrections_are_flagged():
    retracted = crossref.parse_item(
        crossref_item(1, **{"updated-by": [{"type": "retraction", "DOI": "10.1234/notice"}]})
    )
    assert retracted.is_retracted is True
    assert "Retracted" in retracted.flags[0]

    corrected = crossref.parse_item(
        crossref_item(1, **{"updated-by": [{"type": "correction", "DOI": "10.1234/corr"}]})
    )
    assert corrected.is_retracted is None
    assert "correction" in corrected.flags[0]

    notice = crossref.parse_item(
        crossref_item(1, **{"update-to": [{"type": "retraction", "DOI": "10.1234/original"}]})
    )
    assert "notice for DOI 10.1234/original" in notice.flags[0]


async def test_crossref_request_and_polite_pool():
    http = make_http(
        {"api.crossref.org": lambda request: json_response(crossref_payload([crossref_item(1)]))}
    )
    provider = crossref.CrossrefProvider(http, settings_with(contact_email="lab@example.org"))
    await provider.search("federated learning", FILTERS, 5)
    params = http.calls[0].url.params
    assert params["filter"] == "from-pub-date:2024-01-01,until-pub-date:2026-12-31"
    assert params["rows"] == "5"
    # The contact address travels in the User-Agent header, as Crossref accepts, so that
    # it never becomes part of a URL (and so of a log line or a cache key).
    agent = http.calls[0].headers["user-agent"]
    assert agent.startswith("PaperTrail/") and agent.endswith("(mailto:lab@example.org)")
    assert "lab@example.org" not in str(http.calls[0].url) and "mailto" not in params
    await provider.lookup_dois(["10.1234/example.1"])
    assert http.calls[1].headers["user-agent"] == agent

    http = make_http({"api.crossref.org": lambda request: json_response(crossref_payload([]))})
    await crossref.CrossrefProvider(http, settings_with()).search("x y", FILTERS, 5)
    assert "mailto" not in http.calls[0].headers["user-agent"]


async def test_crossref_batch_doi_lookup():
    http = make_http(
        {"api.crossref.org": lambda request: json_response(crossref_payload([crossref_item(1)]))}
    )
    found = await crossref.CrossrefProvider(http, settings_with()).lookup_dois(
        ["10.1234/example.1", "10.1234/missing"]
    )
    assert http.calls[0].url.params["filter"] == "doi:10.1234/example.1,doi:10.1234/missing"
    assert list(found) == ["10.1234/example.1"]


async def test_crossref_validation_failure_payload_is_malformed():
    failure = {"status": "failed", "message": [{"type": "select-not-available"}]}
    http = make_http({"api.crossref.org": lambda request: json_response(failure)})
    with pytest.raises(ProviderError) as error:
        await crossref.CrossrefProvider(http, settings_with()).search("topic", FILTERS, 5)
    assert error.value.kind == "malformed"


# --- arXiv ---------------------------------------------------------------------------------


def test_arxiv_feed_is_normalised():
    papers = arxiv.parse_feed(
        arxiv_feed([arxiv_entry(1), arxiv_entry(2, doi="10.1234/published.2")])
    )
    first, second = papers
    assert first.key == "arxiv:2501.00001"
    assert first.identifiers == {"arxiv": "2501.00001", "arxiv_category": "cs.LG"}
    assert first.doi is None  # PaperTrail never constructs a DOI the source did not give
    assert first.url == "https://arxiv.org/abs/2501.00001"
    assert first.abstract == "Synthetic preprint abstract number 1 about federated learning."
    assert first.publication_type is PublicationType.PREPRINT
    assert first.peer_review_status is PeerReviewStatus.PREPRINT
    assert first.is_open_access is True and first.year == 2025
    # The DOI field of an arXiv record is typed in by the submitter and names another
    # record. It is kept as that statement, never as this preprint's own DOI.
    assert second.doi is None and second.key == "arxiv:2501.00002"
    assert second.identifiers["published_doi"] == "10.1234/published.2"
    assert second.versions[0].doi is None and second.versions[0].venue == "arXiv"
    assert second.flags == [
        "The arXiv record names a published version of this preprint: DOI 10.1234/published.2 "
        "(as entered by the submitter)"
    ]


def test_arxiv_query_building():
    short = arxiv.build_search_query("federated learning imaging", FILTERS)
    assert short == (
        "(all:federated AND all:learning AND all:imaging) "
        "AND submittedDate:[202401010000 TO 202612312359]"
    )
    long = arxiv.build_search_query(
        "privacy preserving federated learning for multi institution medical imaging",
        SearchFilters(),
    )
    assert " OR " in long and "submittedDate" not in long


@pytest.mark.parametrize(
    "body",
    [
        "this is not xml",
        "<html><body>Rate exceeded.</body></html>",
        '<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol">]><feed xmlns="http://www.w3.org/2005/Atom"/>',
    ],
)
async def test_arxiv_malformed_or_hostile_xml(body):
    http = make_http({"export.arxiv.org": lambda request: httpx.Response(200, text=body)})
    with pytest.raises(ProviderError) as error:
        await arxiv.ArxivProvider(http, settings_with()).search("topic words", FILTERS, 5)
    assert error.value.kind == "malformed"


async def test_an_arxiv_answer_that_cannot_be_read_is_not_cached():
    """arXiv answers "Rate exceeded" with status 200. Kept, it would be replayed for a day."""
    answers = iter([httpx.Response(200, text="<html><body>Rate exceeded.</body></html>")])
    feed = arxiv_feed([arxiv_entry(1)])
    http = make_http(
        {"export.arxiv.org": lambda request: next(answers, httpx.Response(200, text=feed))},
        cache=Cache.in_memory(),
    )
    provider = arxiv.ArxivProvider(http, settings_with())
    with pytest.raises(ProviderError) as error:
        await provider.search("topic words", FILTERS, 5)
    assert error.value.kind == "malformed"
    assert [p.key for p in await provider.search("topic words", FILTERS, 5)] == ["arxiv:2501.00001"]
    assert [p.key for p in await provider.search("topic words", FILTERS, 5)] == ["arxiv:2501.00001"]
    assert len(http.calls) == 2  # the bad answer was asked for again, the good one was kept


async def test_arxiv_empty_feed():
    http = make_http({"export.arxiv.org": lambda request: httpx.Response(200, text=arxiv_feed([]))})
    assert await arxiv.ArxivProvider(http, settings_with()).search("topic words", FILTERS, 5) == []


# --- Europe PMC ----------------------------------------------------------------------------


def test_europepmc_record_is_normalised():
    paper = europepmc.parse_result(epmc_result(1))
    assert paper.title == "Example clinical study 1 of federated learning in radiology"
    assert paper.identifiers == {
        "europepmc": "MED/40000001",
        "pmid": "40000001",
        "pmcid": "PMC9000001",
    }
    assert paper.url == "https://europepmc.org/article/MED/40000001"
    assert paper.abstract == "Background Synthetic Europe PMC abstract."
    assert (
        paper.authors[0].name == "Ada Example" and paper.authors[0].orcid == "0000-0001-0000-0001"
    )
    assert paper.is_open_access is True
    assert paper.open_access_url == "https://example.org/epmc1.pdf"
    assert paper.peer_review_status is PeerReviewStatus.PUBLISHED_VENUE


def test_europepmc_preprints_patents_and_retractions():
    preprint = europepmc.parse_result(
        epmc_result(2, source="PPR", pmid=None, pubTypeList={"pubType": ["Preprint"]})
    )
    assert preprint.publication_type is PublicationType.PREPRINT
    assert europepmc.parse_result(epmc_result(3, source="PAT")) is None
    retracted = europepmc.parse_result(
        epmc_result(4, pubTypeList={"pubType": ["Journal Article", "Retracted Publication"]})
    )
    assert retracted.is_retracted is True and retracted.flags


async def test_europepmc_query_and_cursor_pagination():
    def handler(request: httpx.Request) -> httpx.Response:
        cursor = request.url.params["cursorMark"]
        size = int(request.url.params["pageSize"])
        base = 0 if cursor == "*" else 50
        results = [
            epmc_result(1, id=str(base + i), pmid=str(base + i), doi=None) for i in range(size)
        ]
        return json_response(
            epmc_payload(results, next_cursor="CURSOR2" if cursor == "*" else "CURSOR3")
        )

    http = make_http({"www.ebi.ac.uk": handler})
    papers = await europepmc.EuropePMCProvider(http, settings_with()).search(
        "federated [learning]", SearchFilters(2024, 2026, open_access_only=True), 70
    )
    assert len(papers) == 70
    assert [c.url.params["cursorMark"] for c in http.calls] == ["*", "CURSOR2"]
    assert http.calls[0].url.params["query"] == (
        "(federated learning) AND PUB_YEAR:[2024 TO 2026] AND OPEN_ACCESS:y"
    )


# --- Semantic Scholar (record shape follows the official API documentation) ----------------


def test_semanticscholar_record_is_normalised():
    record = {
        "paperId": "abc123",
        "title": "Example graph paper",
        "abstract": "Synthetic abstract.",
        "year": 2025,
        "authors": [{"name": "Ada Example"}],
        "venue": "Example Conference",
        "externalIds": {"DOI": "10.48550/arXiv.2501.00009", "ArXiv": "2501.00009", "PubMed": "123"},
        "citationCount": 4,
        "openAccessPdf": {"url": "https://example.org/x.pdf"},
        "publicationTypes": ["JournalArticle"],
        "isOpenAccess": True,
    }
    paper = semanticscholar.parse_paper(record)
    assert paper.key == "arxiv:2501.00009"
    assert paper.doi is None and paper.identifiers["pmid"] == "123"
    assert paper.publication_type is PublicationType.PREPRINT
    assert semanticscholar.parse_paper({"paperId": None, "title": "x"}) is None


async def test_semanticscholar_requires_a_key_and_sends_it_as_a_header():
    http = make_http(
        {"api.semanticscholar.org": lambda request: json_response({"total": 0, "data": []})}
    )
    assert semanticscholar.SemanticScholarProvider(http, settings_with()).unavailable_reason()

    provider = semanticscholar.SemanticScholarProvider(
        http, settings_with(semantic_scholar_api_key="s2-key")
    )
    assert provider.unavailable_reason() is None
    assert await provider.search("graphs", FILTERS, 5) == []
    assert http.calls[0].headers["x-api-key"] == "s2-key"
    assert http.calls[0].url.params["year"] == "2024-2026"


# --- shared --------------------------------------------------------------------------------


def test_query_syntax_characters_are_removed():
    assert plain_query('title:"x" AND (y OR z)*, a|b') == "title x AND y OR z a b"


def test_registry_only_builds_enabled_providers():
    http = make_http({})
    providers = build_providers(settings_with(enabled_providers=["arxiv", "crossref"]), http)
    assert list(providers) == ["arxiv", "crossref"]
    assert set(PROVIDER_CLASSES) == {
        "openalex",
        "crossref",
        "arxiv",
        "europepmc",
        "semanticscholar",
    }


async def test_no_extra_request_for_a_handful_of_missing_records():
    def handler(request: httpx.Request) -> httpx.Response:
        rows = int(request.url.params["rows"])
        usable = [
            crossref_item(1000 + int(request.url.params["offset"]) + i) for i in range(rows - 3)
        ]
        skipped = [crossref_item(1, type="journal-issue")] * 3
        return json_response(crossref_payload(usable + skipped))

    http = make_http({"api.crossref.org": handler})
    papers = await crossref.CrossrefProvider(http, settings_with()).search("topic", FILTERS, 50)
    assert len(papers) == 47 and len(http.calls) == 1  # 3 short of 50 is not worth another call

    http = make_http({"api.crossref.org": handler})
    papers = await crossref.CrossrefProvider(http, settings_with()).search("topic", FILTERS, 80)
    assert [c.url.params["rows"] for c in http.calls] == [
        "50",
        "33",
    ]  # a real shortfall is topped up
