"""Live integration tests against the real services.

Excluded from the default run. Run them with:  pytest -m live
They need network access; the LLM test also needs an API key in the environment
and spends a small number of tokens.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from papertrail.core.config import load_settings
from papertrail.core.http import HttpClient
from papertrail.models.paper import VerificationStatus
from papertrail.models.research import current_year
from papertrail.providers.academic import SearchFilters, build_providers
from papertrail.providers.academic.crossref import CrossrefProvider
from papertrail.providers.llm import build_llm
from papertrail.skills.verify import verify_papers
from tests.conftest import make_paper

pytestmark = [pytest.mark.live, pytest.mark.anyio]


@pytest.fixture
async def http():
    client = HttpClient(timeout=30)
    yield client
    await client.aclose()


@pytest.mark.parametrize("name", ["openalex", "crossref", "arxiv", "europepmc", "semanticscholar"])
async def test_provider_returns_real_records(name, http):
    settings = load_settings()
    provider = build_providers(settings, http)[name]
    if provider.unavailable_reason():
        pytest.skip(provider.unavailable_reason())
    year = current_year()
    papers = await provider.search(
        "machine learning", SearchFilters(year - 2, year), 5, use_cache=False
    )
    assert papers, f"{name} returned no records"
    for paper in papers:
        assert paper.title and paper.sources == [name]
        assert paper.url and paper.url.startswith("https://")
        assert paper.year is None or year - 2 <= paper.year <= year
    assert any(p.authors for p in papers)


async def test_doi_verification_against_real_registries(http):
    settings = load_settings()
    real = make_paper(
        "Deep learning", doi="10.1038/nature14539", year=2015, authors=("Yann LeCun",)
    )
    fake = make_paper("Example paper that does not exist", doi="10.99999/papertrail.does.not.exist")
    await verify_papers([real, fake], CrossrefProvider(http, settings), http, use_cache=False)
    assert real.verification.status is VerificationStatus.VERIFIED
    assert fake.verification.status is VerificationStatus.CONFLICT


async def test_configured_llm_returns_schema_valid_output():
    settings = load_settings()
    llm = build_llm(settings)
    if llm is None:
        pytest.skip("no LLM API key configured")

    class Capital(BaseModel):
        country: str
        capital: str

    try:
        result = await llm.complete(
            system="Answer with the requested fields only.",
            user="What is the capital of France?",
            schema=Capital,
            max_output_tokens=2000,
            use_cache=False,
        )
    finally:
        await llm.aclose()
    assert "paris" in result.capital.lower()
