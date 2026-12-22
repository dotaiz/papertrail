"""Provider-neutral LLM interface.

The research workflow only ever asks for one thing: "given these instructions and
this input, return an object matching this Pydantic schema". Each provider
implements ``_complete``; caching, concurrency limits, validation retry and call
counting live here so they behave the same for every provider.
"""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from papertrail.core.cache import Cache, cache_key
from papertrail.core.errors import LLMError

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMProvider(ABC):
    name: str = "llm"

    def __init__(self, model: str, *, max_concurrency: int = 3, cache: Cache | None = None) -> None:
        self.model = model
        self.calls_made = 0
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
        key = cache_key("llm", self.name, self.model, schema.__name__, system, user)
        if use_cache and self._cache is not None:
            cached = self._cache.get(key)
            if cached is not None:
                try:
                    return schema.model_validate_json(cached)
                except ValidationError:
                    log.debug("ignoring cached LLM output that no longer matches the schema")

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
            if self._cache is not None:
                self._cache.set(key, result.model_dump_json(), "llm")
            return result
        assert last_error is not None
        raise last_error

    @abstractmethod
    async def _complete(self, system: str, user: str, schema: type[T], max_output_tokens: int) -> T:
        """Make one provider call. Must raise LLMError for every failure mode."""

    async def aclose(self) -> None:  # noqa: B027 - optional hook
        """Release network resources, if any."""
