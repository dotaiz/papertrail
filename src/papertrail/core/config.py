"""Application settings, loaded from environment variables (and an optional .env file)."""

from __future__ import annotations

import logging
import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import BaseModel, Field, ValidationError, field_validator

from papertrail.core.errors import ConfigError
from papertrail.models.research import DEFAULT_YEARS_BACK, MAX_RESULTS_HARD_CAP

DEFAULT_OPENAI_MODEL = "gpt-5.4-mini"
DEFAULT_ANTHROPIC_MODEL = "claude-opus-5-5"
ALL_PROVIDERS = ("openalex", "crossref", "arxiv", "europepmc", "semanticscholar")

LLMProviderName = Literal["openai", "anthropic", "none"]
log = logging.getLogger(__name__)

# Every variable PaperTrail reads. Nothing else is taken from a .env file: a file in
# the current directory must not be able to set a proxy, a certificate bundle or the
# address an LLM SDK sends its key to. Those are read from the real environment only.
OWN_VARIABLES = frozenset(
    {
        "LLM_PROVIDER",
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_MODEL",
        "ANTHROPIC_REFUSAL_FALLBACK",
        "OPENALEX_API_KEY",
        "SEMANTIC_SCHOLAR_API_KEY",
        "CONTACT_EMAIL",
        "ACADEMIC_PROVIDERS",
        "MAX_SEARCH_RESULTS",
        "DEFAULT_YEARS_BACK",
        "MAX_LLM_CONCURRENCY",
        "MAX_SEARCH_QUERIES",
        "PAPERTRAIL_DATA_DIR",
        "CACHE_TTL_HOURS",
        "HTTP_TIMEOUT_SECONDS",
        "LLM_TIMEOUT_SECONDS",
        "LOG_LEVEL",
    }
)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


class Settings(BaseModel):
    llm_provider: LLMProviderName = "none"
    openai_api_key: str | None = Field(default=None, repr=False)
    openai_model: str = DEFAULT_OPENAI_MODEL
    anthropic_api_key: str | None = Field(default=None, repr=False)
    anthropic_model: str = DEFAULT_ANTHROPIC_MODEL
    anthropic_refusal_fallback: bool = True

    max_search_results: int = Field(default=MAX_RESULTS_HARD_CAP, ge=1, le=MAX_RESULTS_HARD_CAP)
    default_years_back: int = Field(default=DEFAULT_YEARS_BACK, ge=0, le=100)
    max_llm_concurrency: int = Field(default=3, ge=1, le=16)
    max_search_queries: int = Field(default=5, ge=1, le=10)

    enabled_providers: list[str] = Field(default_factory=lambda: list(ALL_PROVIDERS))
    openalex_api_key: str | None = Field(default=None, repr=False)
    semantic_scholar_api_key: str | None = Field(default=None, repr=False)
    contact_email: str | None = Field(default=None, repr=False)

    data_dir: Path = Path.home() / ".papertrail"
    cache_ttl_hours: int = Field(default=24, ge=0, le=24 * 365)
    http_timeout_seconds: float = Field(default=30.0, gt=0, le=300)
    llm_timeout_seconds: float = Field(default=180.0, gt=0, le=1800)
    log_level: str = "WARNING"

    @field_validator("contact_email")
    @classmethod
    def _plain_address(cls, value: str | None) -> str | None:
        # The address is put into a request header, so it has to be an address and
        # nothing more.
        if value is not None and not _EMAIL_RE.fullmatch(value):
            raise ValueError("must be a plain e-mail address, such as you@example.org")
        return value

    @property
    def llm_model(self) -> str | None:
        if self.llm_provider == "openai":
            return self.openai_model
        if self.llm_provider == "anthropic":
            return self.anthropic_model
        return None

    @property
    def llm_enabled(self) -> bool:
        return self.llm_provider != "none"

    def public_summary(self) -> dict[str, object]:
        """Settings that are safe to show in a UI or log. Never includes credentials."""
        return {
            "llm_provider": self.llm_provider,
            "llm_model": self.llm_model,
            "llm_enabled": self.llm_enabled,
            "max_search_results": self.max_search_results,
            "default_years_back": self.default_years_back,
            "enabled_providers": self.enabled_providers,
            "openalex_key_configured": bool(self.openalex_api_key),
            "semantic_scholar_key_configured": bool(self.semantic_scholar_api_key),
            "contact_email_configured": bool(self.contact_email),
        }


def read_env_file(env_file: str | Path | None) -> dict[str, str]:
    """PaperTrail's own variables from a .env file.

    Nothing is exported to the process, and values are taken as written: a
    ``${NAME}`` in the file is not replaced by another variable, so a file cannot
    copy a secret from the environment into a setting that is sent somewhere.
    """
    if env_file is None or not Path(env_file).is_file():
        return {}
    try:
        values = dotenv_values(env_file, interpolate=False)
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"Could not read {env_file}: {type(exc).__name__}.") from exc
    ignored = sorted(name for name in values if name not in OWN_VARIABLES)
    if ignored:
        log.warning(
            "%s: ignored %d variable(s) PaperTrail does not read (%s). A proxy or an "
            "SDK setting has to be set in your shell, not in this file.",
            env_file,
            len(ignored),
            ", ".join(name[:60] for name in ignored[:10]),
        )
    return {name: value for name, value in values.items() if name in OWN_VARIABLES and value}


def load_settings(env_file: str | Path | None = ".env") -> Settings:
    """Read and validate configuration. Raises ConfigError with a readable message.

    A variable set in the environment wins over the same one in the file. An empty
    value counts as not set, in either place. Only the key for the selected LLM
    provider is required. With no key at all, PaperTrail still runs in search-only
    mode (``llm_provider == "none"``).
    """
    from_file: Mapping[str, str] = read_env_file(env_file)

    def _env(name: str) -> str | None:
        value = os.environ.get(name, "").strip() or from_file.get(name, "").strip()
        return value or None

    def _env_bool(name: str, default: bool) -> bool:
        value = _env(name)
        if value is None:
            return default
        return value.lower() in {"1", "true", "yes", "on"}

    openai_key = _env("OPENAI_API_KEY")
    anthropic_key = _env("ANTHROPIC_API_KEY")
    requested = (_env("LLM_PROVIDER") or "").lower()

    if requested and requested not in {"openai", "anthropic", "none"}:
        raise ConfigError(
            f"LLM_PROVIDER must be 'openai', 'anthropic' or 'none' (got {requested!r})."
        )
    if requested == "openai" and not openai_key:
        raise ConfigError("LLM_PROVIDER=openai but OPENAI_API_KEY is not set. See .env.example.")
    if requested == "anthropic" and not anthropic_key:
        raise ConfigError(
            "LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is not set. See .env.example."
        )
    if not requested:  # pick whichever key is present; none means search-only mode
        requested = "openai" if openai_key else "anthropic" if anthropic_key else "none"

    raw: dict[str, object] = {
        "llm_provider": requested,
        "openai_api_key": openai_key,
        "anthropic_api_key": anthropic_key,
        "anthropic_refusal_fallback": _env_bool("ANTHROPIC_REFUSAL_FALLBACK", True),
        "openalex_api_key": _env("OPENALEX_API_KEY"),
        "semantic_scholar_api_key": _env("SEMANTIC_SCHOLAR_API_KEY"),
        "contact_email": _env("CONTACT_EMAIL"),
    }
    optional = {
        "openai_model": "OPENAI_MODEL",
        "anthropic_model": "ANTHROPIC_MODEL",
        "max_search_results": "MAX_SEARCH_RESULTS",
        "default_years_back": "DEFAULT_YEARS_BACK",
        "max_llm_concurrency": "MAX_LLM_CONCURRENCY",
        "max_search_queries": "MAX_SEARCH_QUERIES",
        "data_dir": "PAPERTRAIL_DATA_DIR",
        "cache_ttl_hours": "CACHE_TTL_HOURS",
        "http_timeout_seconds": "HTTP_TIMEOUT_SECONDS",
        "llm_timeout_seconds": "LLM_TIMEOUT_SECONDS",
        "log_level": "LOG_LEVEL",
    }
    for field, env_name in optional.items():
        value = _env(env_name)
        if value is not None:
            raw[field] = value

    providers = _env("ACADEMIC_PROVIDERS")
    if providers is not None:
        names = [p.strip().lower() for p in providers.split(",") if p.strip()]
        unknown = sorted(set(names) - set(ALL_PROVIDERS))
        if unknown:
            raise ConfigError(
                f"Unknown ACADEMIC_PROVIDERS entries: {', '.join(unknown)}. "
                f"Supported: {', '.join(ALL_PROVIDERS)}."
            )
        if not names:
            raise ConfigError("ACADEMIC_PROVIDERS must list at least one provider.")
        raw["enabled_providers"] = names

    try:
        settings = Settings.model_validate(raw)
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in err['loc']).upper()}: {err['msg']}" for err in exc.errors()
        )
        raise ConfigError(f"Invalid configuration: {problems}") from exc
    settings.data_dir = settings.data_dir.expanduser()
    return settings
