"""Provider-neutral LLM interface.

The research workflow only ever asks for one thing: "given these instructions and
this input, return an object matching this Pydantic schema". Each provider
implements ``_complete``; caching, concurrency limits, validation retry and the
counting of calls and tokens live here so they behave the same for every provider.
"""

from __future__ import annotations

import asyncio
import logging
import re
from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from papertrail.core.cache import Cache, cache_key
from papertrail.core.errors import LLMError

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

API_DETAIL_LIMIT = 300


# Anything in a provider's message that could be a credential: "sk-..." style keys,
# bearer tokens, and any long unbroken run of key characters.
_SECRET_RE = re.compile(
    r"\b(?:sk|pk|rk)-[A-Za-z0-9_\-*.]{4,}|Bearer\s+[A-Za-z0-9._~+/=\-]{8,}|[A-Za-z0-9_\-]{40,}",
    re.IGNORECASE,
)
# Each prompt wraps external text in a delimiter with a random name (see
# core/text.py). For the cache, two prompts that differ only in that name are the same.
_BOUNDARY_RE = re.compile(r"untrusted-[0-9a-f]{12}")


def api_detail(text: object) -> str:
    """A provider's own explanation of an error, shortened to one log line.

    It goes to the log only. Reports and the web page keep the generic message, because
    the wording belongs to the provider and reports are shared. Providers sometimes
    echo part of the request, so anything shaped like a key is masked first.
    """
    if not isinstance(text, str) or not text.strip():
        return "the provider gave no further detail"
    return _SECRET_RE.sub("[hidden]", " ".join(text.split()))[:API_DETAIL_LIMIT]


class LLMProvider(ABC):
    name: str = "llm"

    def __init__(self, model: str, *, max_concurrency: int = 3, cache: Cache | None = None) -> None:
        self.model = model
        self.calls_made = 0
        self.cache_hits = 0  # answers reused from an identical earlier request
        self.input_tokens = 0  # as reported by the provider; answers from the cache add nothing
        self.output_tokens = 0
        self._cache = cache
        self._semaphore = asyncio.Semaphore(max_concurrency)

    async def complete(
        self,
        *,
        system: str,
        user: str,
        schema: type[T],
        max_output_tokens: int = 8000,
        use_cache: bool = True,
    ) -> T:
        """Return a validated ``schema`` instance, or raise LLMError."""
        key = cache_key(
            "llm",
            self.name,
            self.model,
            schema.__name__,
            _BOUNDARY_RE.sub("untrusted", system),
            _BOUNDARY_RE.sub("untrusted", user),
        )
        if use_cache and self._cache is not None:
            cached = self._cache.get(key)
            if cached is not None:
                try:
                    result = schema.model_validate_json(cached)
                except ValidationError:
                    log.debug("ignoring cached LLM output that no longer matches the schema")
                else:
                    self.cache_hits += 1
                    return result

        last_error: LLMError | None = None
        for _attempt in range(2):  # one retry, only for output that fails validation
            async with self._semaphore:
                self.calls_made += 1
                try:
                    result = await self._complete(system, user, schema, max_output_tokens)
                except LLMError as exc:
                    if exc.kind != "invalid_output":
                        raise
                    last_error = exc
                    continue
                except Exception as exc:  # noqa: BLE001 - see the comment below
                    # An SDK can raise anything on an answer it does not understand (a
                    # gateway's error page with status 200, for one). That is malformed
                    # output like any other: retried once, then reported, never a crash.
                    log.warning(
                        "%s: the answer could not be read (%s)", self.name, type(exc).__name__
                    )
                    last_error = LLMError(
                        "invalid_output", "The LLM provider's answer could not be read."
                    )
                    last_error.__cause__ = exc
                    continue
            if self._cache is not None:
                self._cache.set(key, result.model_dump_json(), "llm")
            return result
        assert last_error is not None
        raise last_error

    def _record_usage(self, input_tokens: object, output_tokens: object) -> None:
        """Add the token counts the provider reported for one response."""
        for name, value in (("input_tokens", input_tokens), ("output_tokens", output_tokens)):
            if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                setattr(self, name, getattr(self, name) + value)

    @abstractmethod
    async def _complete(self, system: str, user: str, schema: type[T], max_output_tokens: int) -> T:
        """Make one provider call. Must raise LLMError for every failure mode."""

    async def aclose(self) -> None:  # noqa: B027 - optional hook
        """Release network resources, if any."""
