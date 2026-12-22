"""Shared HTTP client for academic providers.

One place for the things every provider needs: the trusted-host allowlist,
per-host politeness delays, bounded retries with backoff, and response caching.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import Callable, Mapping
from typing import Any, TypeVar
from urllib.parse import urlsplit

import httpx

from papertrail import __version__
from papertrail.core.cache import Cache, cache_key
from papertrail.core.errors import ProviderError
from papertrail.core.trust import assert_trusted

log = logging.getLogger(__name__)
T = TypeVar("T")

USER_AGENT = f"PaperTrail/{__version__} (open-source research assistant)"
RETRY_STATUS = {429, 500, 502, 503, 504}
MAX_RETRY_AFTER_SECONDS = 20.0
# The largest answers PaperTrail asks for are a few megabytes. Anything far beyond that
# is a broken or hostile response: reading stops there, and nothing of it is kept.
MAX_RESPONSE_BYTES = 30 * 1024 * 1024
READ_CHUNK_BYTES = 64 * 1024
# The per-read timeout does not stop a server that sends one byte at a time. A limit on
# the whole request does: this many times the per-read timeout.
TOTAL_TIMEOUT_FACTOR = 4
# What a parser raises on a body it cannot read. Brackets nested thousands deep make
# the JSON parser run out of stack, which is one more way of not being valid JSON.
UNREADABLE = (ValueError, RecursionError)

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
        self._total_timeout = timeout * TOTAL_TIMEOUT_FACTOR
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
        return await self.get_parsed(
            provider,
            url,
            params,
            headers,
            parse=json.loads,
            what="JSON",
            use_cache=use_cache,
            ok_statuses=ok_statuses,
            max_attempts=max_attempts,
        )

    async def get_parsed(
        self,
        provider: str,
        url: str,
        params: Mapping[str, str | int] | None = None,
        headers: Mapping[str, str] | None = None,
        *,
        parse: Callable[[str], T],
        what: str,
        use_cache: bool = True,
        ok_statuses: tuple[int, ...] = (200,),
        max_attempts: int | None = None,
    ) -> tuple[int, T]:
        """GET a document and parse it. Returns (status, parsed body).

        Covers the allowlist check, rate limiting, retries and caching. ``parse``
        must raise ValueError for a body that is not what was asked for (``what``
        names it in the error message); such a body is reported as malformed and is
        not cached, so one bad answer is not replayed until the cache expires.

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
                try:
                    return int(status_text), parse(body)
                except UNREADABLE:
                    self._cache.delete(key)  # unreadable entry; ask again

        attempts = max_attempts or self._max_attempts
        host = urlsplit(url).hostname or ""
        last_error = "request failed"
        kind = "http_error"
        for attempt in range(1, attempts + 1):
            await self._wait_for_slot(host)
            try:
                async with asyncio.timeout(self._total_timeout):
                    response, text = await self._get(url, query, headers, ok_statuses)
            except (httpx.TimeoutException, TimeoutError):
                kind, last_error = "timeout", "request timed out"
            except httpx.HTTPError as exc:
                kind, last_error = "network", f"network error ({type(exc).__name__})"
            else:
                if response.status_code in ok_statuses:
                    if text is None:
                        raise ProviderError(provider, "malformed", "response was far too large")
                    try:
                        parsed = parse(text)
                    except UNREADABLE as exc:
                        raise ProviderError(
                            provider, "malformed", f"response was not valid {what}"
                        ) from exc
                    if self._cache is not None:
                        self._cache.set(key, f"{response.status_code}\n{text}", "http")
                    return response.status_code, parsed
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

    async def _get(
        self,
        url: str,
        query: Mapping[str, str | int],
        headers: Mapping[str, str] | None,
        ok_statuses: tuple[int, ...],
    ) -> tuple[httpx.Response, str | None]:
        """One GET. Returns the response and its text, or None for a body over the limit.

        The body is read piece by piece and dropped as soon as it passes the limit,
        counted after decompression, so a small compressed answer cannot fill the
        memory. The body of an error response is not read at all.
        """
        async with self._client.stream(
            "GET", url, params=query, headers=dict(headers or {})
        ) as response:
            if response.status_code not in ok_statuses:
                return response, ""
            pieces: list[bytes] = []
            size = 0
            async for piece in response.aiter_bytes(READ_CHUNK_BYTES):
                size += len(piece)
                if size > MAX_RESPONSE_BYTES:
                    return response, None
                pieces.append(piece)
            return response, b"".join(pieces).decode(response.encoding or "utf-8", "replace")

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
