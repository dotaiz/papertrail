"""Shared test helpers.

All bibliographic data in these tests is synthetic and obviously fake
("Example ..."), shaped like the real provider responses. Nothing here is a
real publication.
"""

from __future__ import annotations

import inspect
import json
import re
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from pydantic import BaseModel

from papertrail.core.config import Settings
from papertrail.core.errors import LLMError
from papertrail.core.http import HttpClient
from papertrail.models.paper import Author, EvidenceLevel, Paper, PublicationType
from papertrail.providers.llm.base import LLMProvider

LONG_ABSTRACT = (
    "This synthetic abstract describes a study of federated learning for medical imaging. "
    "We train segmentation models across 12 hospitals without sharing patient data and "
    "report a Dice score of 0.87 on held-out sites. The approach handles non-IID data with "
    "personalised layers. " * 3
)


FROZEN_YEAR = 2026
LOCAL = "http://127.0.0.1:8765"  # how a browser on the same machine addresses the web page


@pytest.fixture(autouse=True)
def frozen_year(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pin "this year" so default search windows always contain the 2025 fixtures.

    Live tests are left on the real calendar.
    """
    if request.node.get_closest_marker("live"):
        return
    # One target: every module calls current_year(), which reads the clock through this.
    monkeypatch.setattr("papertrail.models.research._clock_year", lambda: FROZEN_YEAR)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(data_dir=tmp_path / "data", llm_provider="none")


def make_paper(
    title: str = "Example study of federated learning in medical imaging",
    *,
    doi: str | None = "10.1234/example.1",
    year: int | None = 2025,
    abstract: str | None = LONG_ABSTRACT,
    source: str = "openalex",
    ptype: PublicationType = PublicationType.JOURNAL_ARTICLE,
    authors: tuple[str, ...] = ("Ada Example", "Grace Sample"),
    ref: int | None = None,
    **extra: Any,
) -> Paper:
    return Paper(
        key=f"doi:{doi}" if doi else f"title:{title.lower()}",
        ref=ref,
        title=title,
        authors=[Author(name=name) for name in authors],
        year=year,
        doi=doi,
        url=f"https://doi.org/{doi}" if doi else "https://example.org/paper",
        abstract=abstract,
        sources=[source],
        publication_type=ptype,
        evidence_level=EvidenceLevel.ABSTRACT if abstract else EvidenceLevel.METADATA_ONLY,
        **extra,
    )


# --- fake LLM ------------------------------------------------------------------------------

_PAPER_ID_RE = re.compile(r"^Paper (P\d+)", re.MULTILINE)


def _ids(user: str) -> list[str]:
    return _PAPER_ID_RE.findall(user)


def default_responders() -> dict[str, Callable[[str, str], dict[str, Any]]]:
    return {
        "TopicAnalysisOutput": lambda system, user: {
            "refined_topic": "Federated learning methods for medical image analysis",
            "scope": "Covers federated training on medical images; excludes non-imaging data.",
            "key_concepts": ["federated learning", "medical imaging", "privacy"],
            "synonyms": ["FL", "decentralised learning"],
            "related_areas": ["differential privacy"],
            "search_queries": ["federated learning medical imaging", "privacy preserving imaging"],
            "relevant_sources": ["openalex", "crossref", "arxiv", "europepmc"],
        },
        "ScoreBatchOutput": lambda system, user: {
            "scores": [
                {
                    "paper_id": pid,
                    "topic_alignment": 34,
                    "question_alignment": 24,
                    "method_domain": 16,
                    "scope_alignment": 8,
                    "explanation": "Addresses federated training on medical images.",
                    "matched_concepts": ["federated learning"],
                }
                for pid in _ids(user)
            ]
        },
        "SummaryBatchOutput": lambda system, user: {
            "summaries": [
                {
                    "paper_id": pid,
                    "summary": "The abstract reports federated training across 12 hospitals.",
                    "key_findings": ["A Dice score of 0.87 on held-out sites."],
                    "methodology": "Federated segmentation models with personalised layers.",
                    "limitations": "Not stated in the abstract.",
                }
                for pid in _ids(user)
            ]
        },
        "SynthesisOutput": lambda system, user: {
            "executive_summary": f"The papers study federated imaging [{_ids(user)[0]}].",
            "themes": [
                {
                    "name": "Privacy",
                    "description": "Privacy-preserving training.",
                    "paper_ids": _ids(user)[:2],
                }
            ],
            "foundational": [{"paper_id": _ids(user)[0], "reason": "Grounds the field."}],
            "evolution": [],
            "methodologies": [
                {
                    "text": "Federated averaging is common.",
                    "paper_ids": _ids(user)[:2],
                    "basis": "synthesized",
                }
            ],
            "emerging_approaches": [],
            "agreements": [],
            "disagreements": [],
            "reading_order": [{"paper_id": _ids(user)[0], "reason": "Start here."}],
        },
        "GapOutput": lambda system, user: {
            "limitations": [
                {
                    "text": "Small numbers of sites.",
                    "paper_ids": _ids(user)[:1],
                    "basis": "reported",
                }
            ],
            "research_gaps": [
                {
                    "text": "The retrieved papers do not appear to address rare diseases.",
                    "paper_ids": _ids(user)[:1],
                    "basis": "synthesized",
                }
            ],
            "future_directions": [
                {
                    "text": "Evaluate on more sites.",
                    "paper_ids": _ids(user)[:1],
                    "basis": "inferred",
                }
            ],
        },
    }


class FakeLLM(LLMProvider):
    """Deterministic stand-in for an LLM provider. Records every prompt it receives."""

    name = "fake"

    def __init__(
        self,
        responders: dict[str, Callable[[str, str], dict[str, Any]]] | None = None,
        fail: dict[str, LLMError] | None = None,
    ) -> None:
        super().__init__("fake-model", max_concurrency=4)
        self.responders = default_responders() | (responders or {})
        self.fail = fail or {}
        self.prompts: list[tuple[str, str, str]] = []

    async def _complete(
        self, system: str, user: str, schema: type[BaseModel], max_output_tokens: int
    ):
        self.prompts.append((schema.__name__, system, user))
        self._record_usage(1000, 200)  # a fixed amount per call, so totals are predictable
        if schema.__name__ in self.fail:
            raise self.fail[schema.__name__]
        return schema.model_validate(self.responders[schema.__name__](system, user))

    def prompts_for(self, schema_name: str) -> list[tuple[str, str]]:
        return [(system, user) for name, system, user in self.prompts if name == schema_name]


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


# --- fake academic APIs --------------------------------------------------------------------

Handler = Callable[[httpx.Request], httpx.Response]


def make_http(routes: dict[str, Handler], **kwargs: Any) -> HttpClient:
    """An HttpClient whose network is a dict of host -> handler. No delays, no real I/O."""
    calls: list[httpx.Request] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        route = routes.get(request.url.host)
        if route is None:
            return httpx.Response(404, text="no route")
        response = route(request)
        return await response if inspect.isawaitable(response) else response

    client = HttpClient(
        transport=httpx.MockTransport(handler),
        min_interval={},
        backoff_base=0,
        **kwargs,
    )
    client.calls = calls  # type: ignore[attr-defined]
    return client


def json_response(payload: Any, status: int = 200) -> httpx.Response:
    return httpx.Response(status, text=json.dumps(payload))


def openalex_work(n: int = 1, **overrides: Any) -> dict[str, Any]:
    work = {
        "id": f"https://openalex.org/W{1000 + n}",
        "doi": f"https://doi.org/10.1234/example.{n}",
        "title": f"Example study {n} of federated learning in medical imaging",
        "publication_year": 2025,
        "publication_date": "2025-03-01",
        "type": "article",
        "cited_by_count": 10 * n,
        "is_retracted": False,
        "language": "en",
        "primary_location": {
            "landing_page_url": f"https://doi.org/10.1234/example.{n}",
            "version": "publishedVersion",
            "source": {
                "id": "https://openalex.org/S500",
                "display_name": "Journal of Example Studies",
                "type": "journal",
                "is_core": True,
            },
        },
        "fwci": 2.0,
        "citation_normalized_percentile": {
            "value": 0.8,
            "is_in_top_1_percent": False,
            "is_in_top_10_percent": False,
        },
        "open_access": {"is_oa": True, "oa_url": f"https://example.org/oa/{n}.pdf"},
        "ids": {"openalex": f"https://openalex.org/W{1000 + n}"},
        "abstract_inverted_index": {
            "Federated": [0],
            "learning": [1],
            "for": [2],
            "medical": [3],
            "imaging": [4],
            f"study{n}.": [5],
        },
        "authorships": [
            {
                "author": {
                    "display_name": "Ada Example",
                    "orcid": "https://orcid.org/0000-0001-0000-0001",
                }
            },
            {"author": {"display_name": "Grace Sample", "orcid": None}},
        ],
    }
    work.update(overrides)
    return work


def openalex_impact_work(
    doi: str,
    *,
    cites: int = 0,
    percentile: float | None = None,
    top_1: bool = False,
    top_10: bool = False,
    source_id: str | None = "S500",
    source_type: str = "journal",
    core: bool = False,
) -> dict[str, Any]:
    """The reduced record OpenAlex returns for a by-DOI impact lookup."""
    source = (
        {"id": f"https://openalex.org/{source_id}", "type": source_type, "is_core": core}
        if source_id
        else None
    )
    return {
        "id": "https://openalex.org/W77",
        "doi": f"https://doi.org/{doi}",
        "cited_by_count": cites,
        "fwci": None if percentile is None else 1.5,
        "citation_normalized_percentile": None
        if percentile is None
        else {"value": percentile, "is_in_top_1_percent": top_1, "is_in_top_10_percent": top_10},
        "primary_location": {"source": source},
    }


def openalex_router(
    *,
    search: list[dict[str, Any]],
    foundational: list[dict[str, Any]] | None = None,
    by_doi: dict[str, dict[str, Any]] | None = None,
    venue_rates: dict[str, float] | None = None,
) -> Handler:
    """A fake api.openalex.org that answers each kind of request with its own data.

    Routing looks at the path and parameters, so a by-DOI lookup can never be
    satisfied by search results (or the reverse) by accident.
    """

    def route(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        if request.url.path == "/sources":
            assert params["filter"].startswith("openalex:")
            wanted = params["filter"].removeprefix("openalex:").split("|")
            found = [
                {
                    "id": f"https://openalex.org/{source_id}",
                    "summary_stats": {"2yr_mean_citedness": (venue_rates or {})[source_id]},
                }
                for source_id in wanted
                if source_id in (venue_rates or {})
            ]
            return json_response({"results": found})
        assert request.url.path == "/works"
        if params.get("filter", "").startswith("doi:"):
            wanted = params["filter"].removeprefix("doi:").split("|")
            return json_response(
                {"results": [(by_doi or {})[d] for d in wanted if d in (by_doi or {})]}
            )
        if "sort" in params:
            return json_response({"results": foundational or []})
        assert "search" in params
        return json_response({"results": search})

    return route


def crossref_item(n: int = 1, **overrides: Any) -> dict[str, Any]:
    item = {
        "DOI": f"10.1234/EXAMPLE.{n}",
        "title": [f"Example study {n} of federated learning in medical imaging"],
        "author": [{"given": "Ada", "family": "Example"}, {"given": "Grace", "family": "Sample"}],
        "issued": {"date-parts": [[2025, 3]]},
        "container-title": ["Journal of Example Studies"],
        "type": "journal-article",
        "is-referenced-by-count": 7,
        "abstract": "<jats:p>Synthetic <jats:italic>abstract</jats:italic> text.</jats:p>",
        "URL": f"https://doi.org/10.1234/example.{n}",
    }
    item.update(overrides)
    return item


def crossref_payload(items: list[dict[str, Any]]) -> dict[str, Any]:
    return {"status": "ok", "message": {"total-results": len(items), "items": items}}


def arxiv_feed(entries: list[str]) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">'
        + "".join(entries)
        + "</feed>"
    )


def arxiv_entry(n: int = 1, *, doi: str | None = None, title: str | None = None) -> str:
    doi_xml = f"<arxiv:doi>{doi}</arxiv:doi>" if doi else ""
    return f"""
    <entry>
      <id>http://arxiv.org/abs/2501.0000{n}v2</id>
      <title>{title or f"Example preprint {n} on federated learning for medical imaging"}</title>
      <published>2025-01-0{n}T10:00:00Z</published>
      <summary>  Synthetic preprint abstract number {n}
        about federated learning. </summary>
      <author><name>Ada Example</name></author>
      <author><name>Linus Placeholder</name></author>
      <arxiv:primary_category term="cs.LG"/>
      {doi_xml}
    </entry>"""


def epmc_result(n: int = 1, **overrides: Any) -> dict[str, Any]:
    result = {
        "id": f"4000000{n}",
        "source": "MED",
        "pmid": f"4000000{n}",
        "pmcid": f"PMC900000{n}",
        "doi": f"10.5555/epmc.{n}",
        "title": f"Example clinical study {n} of federated learning in radiology.",
        "authorList": {
            "author": [
                {
                    "fullName": "Example A",
                    "firstName": "Ada",
                    "lastName": "Example",
                    "authorId": {"type": "ORCID", "value": "0000-0001-0000-0001"},
                }
            ]
        },
        "journalInfo": {"journal": {"title": "Example Radiology Journal"}},
        "pubYear": "2025",
        "firstPublicationDate": "2025-02-01",
        "pubTypeList": {"pubType": ["research-article", "Journal Article"]},
        "isOpenAccess": "Y",
        "citedByCount": 3,
        "abstractText": "<h4>Background</h4>Synthetic Europe PMC abstract.",
        "fullTextUrlList": {
            "fullTextUrl": [
                {
                    "availabilityCode": "OA",
                    "documentStyle": "pdf",
                    "url": f"https://example.org/epmc{n}.pdf",
                }
            ]
        },
    }
    result.update(overrides)
    return result


def epmc_payload(results: list[dict[str, Any]], next_cursor: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"hitCount": len(results), "resultList": {"result": results}}
    if next_cursor:
        payload["nextCursorMark"] = next_cursor
    return payload
