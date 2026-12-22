"""A small SQLite key-value cache with expiry.

Used for provider HTTP responses and structured LLM outputs so that repeating
a search does not repeat the API calls. Stdlib only.
"""

from __future__ import annotations

import hashlib
import sqlite3
import threading
import time
from pathlib import Path


def cache_key(*parts: str) -> str:
    digest = hashlib.sha256()
    for part in parts:
        digest.update(part.encode("utf-8"))
        digest.update(b"\x1f")
    return digest.hexdigest()


class Cache:
    def __init__(self, path: Path | str, ttl_seconds: float) -> None:
        self.ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        if isinstance(path, Path):
            path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS cache "
            "(key TEXT PRIMARY KEY, namespace TEXT NOT NULL, value TEXT NOT NULL, "
            "created REAL NOT NULL)"
        )
        self._db.commit()

    @classmethod
    def in_memory(cls, ttl_seconds: float = 3600) -> Cache:
        return cls(":memory:", ttl_seconds)

    def get(self, key: str) -> str | None:
        if self.ttl_seconds <= 0:
            return None
        with self._lock:
            row = self._db.execute(
                "SELECT value, created FROM cache WHERE key = ?", (key,)
            ).fetchone()
        if row is None:
            return None
        value, created = row
        if time.time() - created > self.ttl_seconds:
            return None
        return str(value)

    def set(self, key: str, value: str, namespace: str = "http") -> None:
        if self.ttl_seconds <= 0:
            return
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO cache (key, namespace, value, created) VALUES (?, ?, ?, ?)",
                (key, namespace, value, time.time()),
            )
            self._db.commit()

    def clear(self) -> int:
        with self._lock:
            cursor = self._db.execute("DELETE FROM cache")
            self._db.commit()
            return cursor.rowcount

    def close(self) -> None:
        with self._lock:
            self._db.close()
