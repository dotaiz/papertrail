"""LLM provider factory."""

from __future__ import annotations

from papertrail.core.cache import Cache
from papertrail.core.config import Settings
from papertrail.providers.llm.base import LLMProvider


def build_llm(settings: Settings, cache: Cache | None = None) -> LLMProvider | None:
    """Create the configured LLM provider, or None in search-only mode."""
    if settings.llm_provider == "openai" and settings.openai_api_key:
        from papertrail.providers.llm.openai_provider import OpenAIProvider

        return OpenAIProvider(
            settings.openai_api_key,
            settings.openai_model,
            timeout=settings.llm_timeout_seconds,
            max_concurrency=settings.max_llm_concurrency,
            cache=cache,
        )
    if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
        from papertrail.providers.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider(
            settings.anthropic_api_key,
            settings.anthropic_model,
            timeout=settings.llm_timeout_seconds,
            max_concurrency=settings.max_llm_concurrency,
            cache=cache,
            refusal_fallback=settings.anthropic_refusal_fallback,
        )
    return None


__all__ = ["LLMProvider", "build_llm"]
