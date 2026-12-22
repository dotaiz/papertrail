"""OpenAI provider, using the official SDK's Responses API with structured outputs."""

from __future__ import annotations

import logging
from typing import TypeVar

import openai
from pydantic import BaseModel, ValidationError

from papertrail.core.cache import Cache
from papertrail.core.errors import LLMError
from papertrail.providers.llm.base import LLMProvider, api_detail

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        timeout: float = 180.0,
        max_concurrency: int = 3,
        cache: Cache | None = None,
        client: openai.AsyncOpenAI | None = None,
    ) -> None:
        super().__init__(model, max_concurrency=max_concurrency, cache=cache)
        # The SDK retries rate limits, timeouts and 5xx responses with backoff (bounded).
        self._client = client or openai.AsyncOpenAI(api_key=api_key, timeout=timeout, max_retries=2)

    async def _complete(self, system: str, user: str, schema: type[T], max_output_tokens: int) -> T:
        try:
            response = await self._client.responses.parse(
                model=self.model,
                instructions=system,
                input=user,
                text_format=schema,
                max_output_tokens=max_output_tokens,
                store=False,
            )
        except openai.AuthenticationError as exc:
            raise LLMError("auth", "OpenAI rejected the API key (check OPENAI_API_KEY).") from exc
        except openai.PermissionDeniedError as exc:
            raise LLMError("auth", "The OpenAI key is not allowed to use this model.") from exc
        except openai.NotFoundError as exc:
            raise LLMError(
                "model",
                f"OpenAI model {self.model!r} was not found. Choose another model: on the "
                "page, with --model, or with OPENAI_MODEL in .env.",
            ) from exc
        except openai.RateLimitError as exc:
            raise LLMError("rate_limited", "OpenAI rate limit or quota reached.") from exc
        except openai.APITimeoutError as exc:
            raise LLMError("timeout", "The OpenAI request timed out.") from exc
        except openai.APIConnectionError as exc:
            raise LLMError("network", "Could not reach the OpenAI API.") from exc
        except openai.LengthFinishReasonError as exc:
            raise LLMError("truncated", "OpenAI output was cut off at the token limit.") from exc
        except openai.ContentFilterFinishReasonError as exc:
            raise LLMError("refusal", "OpenAI's content filter blocked this response.") from exc
        except openai.APIStatusError as exc:
            body = getattr(exc, "body", None)
            log.warning(
                "OpenAI API error (HTTP %s) with model %s: %s",
                exc.status_code,
                self.model,
                api_detail(body.get("message") if isinstance(body, dict) else None),
            )
            raise LLMError("api", f"OpenAI API error (HTTP {exc.status_code}).") from exc
        except ValidationError as exc:
            raise LLMError("invalid_output", "OpenAI output did not match the schema.") from exc

        usage = getattr(response, "usage", None)
        self._record_usage(
            getattr(usage, "input_tokens", None), getattr(usage, "output_tokens", None)
        )

        if response.status == "incomplete":
            reason = getattr(response.incomplete_details, "reason", None) or "unknown reason"
            kind = "truncated" if reason == "max_output_tokens" else "refusal"
            raise LLMError(kind, f"OpenAI returned an incomplete response ({reason}).")
        parsed = response.output_parsed
        if parsed is None:
            if _has_refusal(response):
                raise LLMError("refusal", "The OpenAI model declined this request.")
            raise LLMError("invalid_output", "OpenAI returned no structured output.")
        return parsed

    async def aclose(self) -> None:
        await self._client.close()


def _has_refusal(response: object) -> bool:
    for item in getattr(response, "output", None) or []:
        for part in getattr(item, "content", None) or []:
            if getattr(part, "type", None) == "refusal":
                return True
    return False
