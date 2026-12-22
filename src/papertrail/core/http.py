"""Shared HTTP client for academic providers.

One place for the things every provider needs: the trusted-host allowlist,
per-host politeness delays, bounded retries with backoff, and response caching.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

import httpx

from papertrail import __version__
from papertrail.core.cache import Cache, cache_key
from papertrail.core.errors import ProviderError
from papertrail.core.trust import assert_trusted

log = logging.getLogger(__name__)

USER_AGENT = f"PaperTrail/{__version__} (open-source research assistant)"
RETRY_STATUS = {429, 500, 502, 503, 504}
MAX_RETRY_AFTER_SECONDS = 20.0

# Minimum seconds between requests to a host, from each provider's published guidance.
MIN_INTERVAL: dict[str, float] = {
    "export.arxiv.org": 3.0,  # arXiv API terms: one request every three seconds
    "api.crossref.org": 1.0,  # public pool advertises 1 request/second
    "api.semanticscholar.org": 1.1,  # 1 request/second with an API key
    "api.openalex.org": 0.15,  # well under 10 requests/second
    "www.ebi.ac.uk": 0.25,
    "api.datacite.org": 0.2,
    "doi.org": 0.2,
}


class HttpClient:
    def __init__(
        self,
        *,
        timeout: float = 30.0,
        cache: Cache | None = None,
        max_attempts: int = 3,
        transport: httpx.AsyncBaseTransport | None = None,
        min_interval: Mapping[str, float] | None = None,
        backoff_base: float = 1.0,
    ) -> None:
        self._client = httpx.AsyncClient(
            timeout=timeout,
            transport=transport,
            headers={"User-Agent": USER_AGENT},
            follow_redirects=False,
        )
        self._cache = cache
        self._max_attempts = max_attempts
        self._min_interval = dict(MIN_INTERVAL if min_interval is None else min_interval)
        self._backoff_base = backoff_base
        self._locks: dict[str, asyncio.Lock] = {}
        self._last_request: dict[str, float] = {}

    async def aclose(self) -> None:
        await self._client.aclose()

    async def get_json(
        self,
        provider: str,
        url: str,
        params: Mapping[str, str | int] | None = None,
        headers: Mapping[str, str] | None = None,
        *,
        use_cache: bool = True,
        ok_statuses: tuple[int, ...] = (200,),
        max_attempts: int | None = None,
    ) -> tuple[int, Any]:
        """GET a JSON document. Returns (status, parsed body)."""
        status, text = await self.get_text(
            provider,
            url,
            params,
            headers,
            use_cache=use_cache,
            ok_statuses=ok_statuses,
            max_attempts=max_attempts,
        )
        try:
            return status, json.loads(text)
        except json.JSONDecodeError as exc:
            raise ProviderError(provider, "malformed", "response was not valid JSON") from exc

    async def get_text(
        self,
        provider: str,
        url: str,
        params: Mapping[str, str | int] | None = None,
        headers: Mapping[str, str] | None = None,
        *,
        use_cache: bool = True,
        ok_statuses: tuple[int, ...] = (200,),
        max_attempts: int | None = None,
    ) -> tuple[int, str]:
        """GET text with allowlist check, rate limiting, retries and caching.

        Credentials must be passed in ``headers`` (never in ``params``) so they
        stay out of cache keys and log lines.
        """
        assert_trusted(url)
        query = dict(params or {})
        key = cache_key(url, json.dumps(query, sort_keys=True))
        if use_cache and self._cache is not None:
            cached = self._cache.get(key)
            if cached is not None:
                status_text, _, body = cached.partition("\n")
                return int(status_text), body

        attempts = max_attempts or self._max_attempts
        host = urlsplit(url).hostname or ""
        last_error = "request failed"
        kind = "http_error"
        for attempt in range(1, attempts + 1):
            await self._wait_for_slot(host)
            try:
                response = await self._client.get(url, params=query, headers=dict(headers or {}))
            except httpx.TimeoutException:
                kind, last_error = "timeout", "request timed out"
            except httpx.HTTPError as exc:
                kind, last_error = "network", f"network error ({type(exc).__name__})"
            else:
                if response.status_code in ok_statuses:
                    if self._cache is not None:
                        self._cache.set(key, f"{response.status_code}\n{response.text}", "http")
                    return response.status_code, response.text
                if response.status_code not in RETRY_STATUS:
                    raise ProviderError(provider, "http_error", f"HTTP {response.status_code}")
                kind = "rate_limited" if response.status_code == 429 else "http_error"
                last_error = f"HTTP {response.status_code}"
                retry_after = _retry_after_seconds(response)
                if retry_after is not None and attempt < attempts:
                    if retry_after > MAX_RETRY_AFTER_SECONDS:
                        break  # the provider asked for a long pause; do not hammer it
                    await asyncio.sleep(retry_after)
                    continue
            if attempt < attempts:
                await asyncio.sleep(self._backoff_base * 2 ** (attempt - 1))
        log.warning("%s request failed after retries: %s", provider, last_error)
        raise ProviderError(provider, kind, last_error)

    async def _wait_for_slot(self, host: str) -> None:
        interval = self._min_interval.get(host, 0.0)
        if interval <= 0:
            return
        lock = self._locks.setdefault(host, asyncio.Lock())
        async with lock:
            wait = self._last_request.get(host, 0.0) + interval - time.monotonic()
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_request[host] = time.monotonic()


def _retry_after_seconds(response: httpx.Response) -> float | None:
    value = response.headers.get("retry-after")
    if value is None:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        return None
