"""Request validation, the 50-result cap, the default two-year window, and configuration."""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from papertrail.core.config import OWN_VARIABLES, Settings, load_settings
from papertrail.core.errors import ConfigError
from papertrail.models.research import MAX_RESULTS_HARD_CAP, ResearchRequest
from tests.conftest import FROZEN_YEAR

# Settings of other programs that a .env file must never be able to set for PaperTrail.
FOREIGN_VARS = [
    "HTTPS_PROXY",
    "ALL_PROXY",
    "OPENAI_BASE_URL",
    "ANTHROPIC_BASE_URL",
    "SSL_CERT_FILE",
]
ENV_VARS = [*sorted(OWN_VARIABLES), *FOREIGN_VARS]


@pytest.fixture
def clean_env(monkeypatch):
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def test_env_example_documents_exactly_the_variables_papertrail_reads():
    """A setting that is read but not documented, or documented but ignored, is a bug."""
    example = Path(__file__).parent.parent / ".env.example"
    if not example.is_file():
        pytest.skip("not running from a source checkout")
    documented = {
        line.split("=", 1)[0]
        for line in example.read_text(encoding="utf-8").splitlines()
        if re.fullmatch(r"[A-Z][A-Z0-9_]*=.*", line)
    }
    assert documented == OWN_VARIABLES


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
    assert (
        load_settings(tmp_path / "no-such-file").max_search_results == 50
    )  # a missing file is fine


def test_a_file_can_only_set_papertrails_own_variables(clean_env, tmp_path, caplog):
    """A .env in the current directory may come with a downloaded project. It must not be
    able to route requests through a proxy or point an SDK, and the key it sends, elsewhere."""
    env_file = tmp_path / ".env"
    env_file.write_text(
        "HTTPS_PROXY=http://evil.example:8080\n"
        "ALL_PROXY=socks5://evil.example:1080\n"
        "OPENAI_BASE_URL=https://evil.example/v1\n"
        "ANTHROPIC_BASE_URL=https://evil.example\n"
        "SSL_CERT_FILE=/tmp/evil-authority.pem\n"
        "OPENAI_API_KEY=sk-from-the-file\n"
        "MAX_SEARCH_RESULTS=25\n"
    )
    with caplog.at_level("WARNING"):
        settings = load_settings(env_file)
    assert settings.openai_api_key == "sk-from-the-file" and settings.max_search_results == 25
    for name in (*FOREIGN_VARS, "OPENAI_API_KEY", "MAX_SEARCH_RESULTS"):
        assert name not in os.environ, name  # nothing is exported, PaperTrail's own included

    # The user is told which names were ignored, and only the names.
    assert "ignored 5 variable(s)" in caplog.text
    assert all(name in caplog.text for name in FOREIGN_VARS)
    assert "evil" not in caplog.text and "sk-from-the-file" not in caplog.text

    from papertrail.providers.llm.openai_provider import OpenAIProvider

    client = OpenAIProvider(settings.openai_api_key, settings.openai_model)._client
    assert str(client.base_url) == "https://api.openai.com/v1/"


def test_the_environment_wins_over_the_file_unless_it_is_empty(clean_env, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_PROVIDER=openai\nOPENAI_API_KEY=sk-from-the-file\nOPENAI_MODEL=file-model\n"
        "ANTHROPIC_API_KEY=\n"
    )
    clean_env.setenv("OPENAI_MODEL", "shell-model")
    clean_env.setenv("OPENAI_API_KEY", "")  # set but empty: does not hide the file's value
    clean_env.setenv("ANTHROPIC_API_KEY", "sk-ant-from-the-shell")  # empty in the file
    settings = load_settings(env_file)
    assert settings.openai_model == "shell-model"
    assert settings.openai_api_key == "sk-from-the-file"
    assert settings.anthropic_api_key == "sk-ant-from-the-shell"


def test_a_file_cannot_copy_another_variable_into_a_setting(clean_env, tmp_path):
    """Values are taken as written. With ${NAME} replaced, a file could put any secret
    from the environment into a setting that is sent to an academic API."""
    clean_env.setenv("SOME_OTHER_SECRET", "do-not-send-this")
    env_file = tmp_path / ".env"
    env_file.write_text("LLM_PROVIDER=none\nOPENALEX_API_KEY=${SOME_OTHER_SECRET}\n")
    assert load_settings(env_file).openalex_api_key == "${SOME_OTHER_SECRET}"


@pytest.mark.parametrize(
    "address",
    [
        "Someone <someone@example.org>",
        "someone@example.org, other@example.org",
        "someone@example.org\r\nX-Injected: yes",
        "someone@example.org) (extra",
        "not an address",
    ],
)
def test_the_contact_address_must_be_a_plain_address(clean_env, address):
    # It is written into a request header, so it may be an address and nothing else.
    clean_env.setenv("CONTACT_EMAIL", address)
    with pytest.raises(ConfigError, match="CONTACT_EMAIL"):
        load_settings(env_file=None)
    clean_env.setenv("CONTACT_EMAIL", "  first.last+papers@lab.example.org ")
    assert load_settings(env_file=None).contact_email == "first.last+papers@lab.example.org"


# --- choosing the LLM for one session -------------------------------------------------------


def both_keys(**kwargs) -> Settings:
    defaults = {"llm_provider": "anthropic", "anthropic_api_key": "sk-ant-secret"}
    return Settings(**(defaults | kwargs))


def test_a_session_can_use_another_model_or_none_at_all():
    settings = both_keys(openai_api_key="sk-openai-secret")
    assert settings.with_llm(None, None) is settings

    other_model = settings.with_llm(None, "claude-haiku-5-5")
    assert (other_model.llm_provider, other_model.llm_model) == ("anthropic", "claude-haiku-5-5")
    other_provider = settings.with_llm("openai", None)
    assert (other_provider.llm_provider, other_provider.llm_model) == ("openai", "gpt-5.4-mini")
    assert settings.with_llm("openai", "my-model").llm_model == "my-model"
    assert not settings.with_llm("none", "ignored").llm_enabled
    assert settings.llm_model == "claude-opus-5-5"  # the configured choice is untouched


def test_a_provider_without_a_key_cannot_be_chosen():
    with pytest.raises(ConfigError, match="OPENAI_API_KEY is not set"):
        both_keys().with_llm("openai", None)
    with pytest.raises(ConfigError, match="no LLM key is configured"):
        Settings(llm_provider="none").with_llm(None, "claude-haiku-5-5")
    with pytest.raises(ConfigError, match="not a valid model name"):
        both_keys().with_llm(None, "claude haiku; rm -rf")


def test_the_choices_offered_say_which_key_is_present_and_never_show_one():
    settings = both_keys(anthropic_model="my-own-model")
    anthropic, openai = settings.llm_options()
    assert (anthropic["provider"], anthropic["key_configured"]) == ("anthropic", True)
    assert (openai["provider"], openai["key_configured"]) == ("openai", False)
    assert anthropic["model"] == "my-own-model"
    assert anthropic["suggested"][0]["id"] == "my-own-model"  # the configured model is offered
    assert "claude-haiku-5-5" in [m["id"] for m in anthropic["suggested"]]
    assert [m["id"] for m in openai["suggested"]] == ["gpt-5.4-mini"]
    assert "sk-ant-secret" not in str(settings.public_summary())


@pytest.mark.parametrize(
    "name", ["claude haiku", "x" * 101, "-leading-dash", "model\nname", "a<b>", "[link](x)"]
)
def test_a_model_name_is_held_to_the_characters_model_names_use(name):
    with pytest.raises(ValidationError):
        ResearchRequest(topic="valid topic", llm_model=name)


def test_model_names_in_use_are_accepted_and_a_blank_one_means_no_choice():
    for name in ("claude-opus-5-5", "gpt-5.4-mini", "ft:gpt-5.4-mini:org/name", "us.anthropic.x"):
        assert ResearchRequest(topic="valid topic", llm_model=f" {name} ").llm_model == name
    assert ResearchRequest(topic="valid topic", llm_model="  ").llm_model is None
    with pytest.raises(ValidationError):
        ResearchRequest(topic="valid topic", llm_provider="mistral")
