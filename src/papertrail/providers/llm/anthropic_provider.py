"""Anthropic provider, using the official SDK's structured-output parsing.

By default requests opt in to Anthropic's server-side refusal fallback: if a
safety classifier declines a request (plausible for security or biomedical
literature), the API re-runs it on the model Anthropic recommends instead of
returning a refusal. Models or platforms that do not accept the option get a
plain request automatically. Set ANTHROPIC_REFUSAL_FALLBACK=false to turn it off.
"""

from __future__ import annotations

import logging
from typing import Any, TypeVar

import anthropic
from pydantic import BaseModel, ValidationError

from papertrail.core.cache import Cache
from papertrail.core.errors import LLMError
from papertrail.providers.llm.base import LLMProvider, api_detail

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

FALLBACK_BETA = "server-side-fallback-2026-07-01"
INPUT_TOKEN_FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        timeout: float = 180.0,
        max_concurrency: int = 3,
        cache: Cache | None = None,
        refusal_fallback: bool = True,
        client: anthropic.AsyncAnthropic | None = None,
    ) -> None:
        super().__init__(model, max_concurrency=max_concurrency, cache=cache)
        # The SDK retries rate limits, timeouts and 5xx responses with backoff (bounded).
        self._client = client or anthropic.AsyncAnthropic(
            api_key=api_key, timeout=timeout, max_retries=2
        )
        self._refusal_fallback = refusal_fallback

    async def _complete(self, system: str, user: str, schema: type[T], max_output_tokens: int) -> T:
        try:
            message = await self._request(system, user, schema, max_output_tokens)
        except anthropic.AuthenticationError as exc:
            raise LLMError(
                "auth", "Anthropic rejected the API key (check ANTHROPIC_API_KEY)."
            ) from exc
        except anthropic.PermissionDeniedError as exc:
            raise LLMError("auth", "The Anthropic key is not allowed to use this model.") from exc
        except anthropic.NotFoundError as exc:
            raise LLMError(
                "model",
                f"Anthropic model {self.model!r} was not found. Choose another model: on the "
                "page, with --model, or with ANTHROPIC_MODEL in .env.",
            ) from exc
        except anthropic.RateLimitError as exc:
            raise LLMError("rate_limited", "Anthropic rate limit reached.") from exc
        except anthropic.APITimeoutError as exc:
            raise LLMError("timeout", "The Anthropic request timed out.") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError("network", "Could not reach the Anthropic API.") from exc
        except anthropic.APIStatusError as exc:
            log.warning(
                "Anthropic API error (HTTP %s) with model %s: %s",
                exc.status_code,
                self.model,
                api_detail(getattr(exc, "api_message", None)),
            )
            raise LLMError("api", f"Anthropic API error (HTTP {exc.status_code}).") from exc
        except ValidationError as exc:
            raise LLMError("invalid_output", "Anthropic output did not match the schema.") from exc

        usage = getattr(message, "usage", None)
        self._record_usage(
            # Anthropic reports cached prompt tokens separately from other input tokens.
            sum(
                value
                for field in INPUT_TOKEN_FIELDS
                if isinstance(value := getattr(usage, field, None), int)
            ),
            getattr(usage, "output_tokens", None),
        )

        # Check why the model stopped before reading any content.
        if message.stop_reason == "refusal":
            category = getattr(getattr(message, "stop_details", None), "category", None)
            detail = f" (category: {category})" if category else ""
            raise LLMError("refusal", f"The Anthropic model declined this request{detail}.")
        if message.stop_reason == "max_tokens":
            raise LLMError("truncated", "Anthropic output was cut off at the token limit.")
        if message.stop_reason == "schema_enforcement_failed":
            # Newer models can end a response that does not fit the schema. That is
            # malformed output like any other, which the caller retries once.
            raise LLMError("invalid_output", "Anthropic output did not match the schema.")
        parsed = message.parsed_output
        if parsed is None:
            raise LLMError("invalid_output", "Anthropic returned no structured output.")
        return parsed  # type: ignore[no-any-return]

    async def _request(
        self, system: str, user: str, schema: type[T], max_output_tokens: int
    ) -> Any:
        common: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_output_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "output_format": schema,
        }
        if self._refusal_fallback:
            try:
                return await self._client.beta.messages.parse(
                    **common, betas=[FALLBACK_BETA], fallbacks="default"
                )
            except anthropic.BadRequestError as exc:
                if "fallback" not in str(exc).lower():
                    raise
                # This model or platform does not accept the option; stop sending it.
                log.info("refusal fallback is not available for %s; continuing without", self.model)
                self._refusal_fallback = False
        return await self._client.messages.parse(**common)

    async def aclose(self) -> None:
        await self._client.close()
