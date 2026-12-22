"""Request validation, the 50-result cap, the default two-year window, and configuration."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from papertrail.core.config import load_settings
from papertrail.core.errors import ConfigError
from papertrail.models.research import MAX_RESULTS_HARD_CAP, ResearchRequest
from tests.conftest import FROZEN_YEAR

ENV_VARS = [
    "LLM_PROVIDER", "OPENAI_API_KEY", "OPENAI_MODEL", "ANTHROPIC_API_KEY", "ANTHROPIC_MODEL",
    "MAX_SEARCH_RESULTS", "MAX_LLM_CONCURRENCY", "ACADEMIC_PROVIDERS", "DEFAULT_YEARS_BACK",
    "OPENALEX_API_KEY", "SEMANTIC_SCHOLAR_API_KEY", "CONTACT_EMAIL", "PAPERTRAIL_DATA_DIR",
]  # fmt: skip


@pytest.fixture
def clean_env(monkeypatch):
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def test_default_window_is_the_last_two_years():
    request = ResearchRequest(topic="graph neural networks")
    assert request.window == (FROZEN_YEAR - 2, FROZEN_YEAR)
    assert request.max_results == MAX_RESULTS_HARD_CAP == 50


def test_years_back_and_explicit_years():
    assert ResearchRequest(topic="topic x", years_back=5).window[0] == FROZEN_YEAR - 5
    assert ResearchRequest(topic="topic x", years_back=0).window == (FROZEN_YEAR, FROZEN_YEAR)
    assert ResearchRequest(topic="topic x", year_from=2010, year_to=2015).window == (2010, 2015)


def test_result_cap_cannot_be_exceeded():
    with pytest.raises(ValidationError):
        ResearchRequest(topic="topic x", max_results=51)
    with pytest.raises(ValidationError):
        ResearchRequest(topic="topic x", max_results=0)


def test_invalid_requests_are_rejected():
    with pytest.raises(ValidationError):
        ResearchRequest(topic="ab")
    with pytest.raises(ValidationError):
        ResearchRequest(topic="topic x", year_from=2025, year_to=2020)
    with pytest.raises(ValidationError):
        ResearchRequest(topic="topic x", min_relevance=101)


def test_topic_whitespace_is_normalised():
    assert ResearchRequest(topic="  federated \n learning  ").topic == "federated learning"


def test_no_keys_means_search_only_mode(clean_env):
    settings = load_settings(env_file=None)
    assert settings.llm_provider == "none"
    assert not settings.llm_enabled
    assert settings.llm_model is None


def test_provider_is_inferred_from_the_available_key(clean_env):
    clean_env.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    settings = load_settings(env_file=None)
    assert settings.llm_provider == "anthropic"
    assert settings.llm_model == "claude-opus-5-5"


def test_only_the_selected_provider_key_is_required(clean_env):
    clean_env.setenv("LLM_PROVIDER", "openai")
    clean_env.setenv("OPENAI_API_KEY", "sk-test")
    clean_env.setenv("OPENAI_MODEL", "my-model")
    settings = load_settings(env_file=None)
    assert (settings.llm_provider, settings.llm_model) == ("openai", "my-model")


def test_selected_provider_without_key_is_a_clear_error(clean_env):
    clean_env.setenv("LLM_PROVIDER", "anthropic")
    clean_env.setenv("OPENAI_API_KEY", "sk-test")
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY"):
        load_settings(env_file=None)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("LLM_PROVIDER", "gemini"),
        ("MAX_SEARCH_RESULTS", "100"),  # above the hard cap of 50
        ("MAX_SEARCH_RESULTS", "many"),
        ("MAX_LLM_CONCURRENCY", "0"),
        ("ACADEMIC_PROVIDERS", "openalex,googlescholar"),
    ],
)
def test_invalid_configuration_is_rejected(clean_env, name, value):
    clean_env.setenv(name, value)
    with pytest.raises(ConfigError):
        load_settings(env_file=None)


def test_secrets_never_appear_in_public_summary_or_repr(clean_env):
    clean_env.setenv("OPENAI_API_KEY", "sk-super-secret-value")
    clean_env.setenv("OPENALEX_API_KEY", "oa-secret-value")
    clean_env.setenv("CONTACT_EMAIL", "someone@example.org")
    settings = load_settings(env_file=None)
    exposed = f"{settings.public_summary()} {settings!r}"
    for secret in ("sk-super-secret-value", "oa-secret-value", "someone@example.org"):
        assert secret not in exposed


def test_env_file_is_read(clean_env, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_PROVIDER=none\nMAX_SEARCH_RESULTS=25\nACADEMIC_PROVIDERS=arxiv, crossref\n"
    )
    settings = load_settings(env_file)
    assert settings.max_search_results == 25
    assert settings.enabled_providers == ["arxiv", "crossref"]
