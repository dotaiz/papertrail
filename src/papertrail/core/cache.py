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

from papertrail.core.files import make_private, make_private_dir

PURGE_EVERY_WRITES = 200  # a server that stays up clears expired entries as it goes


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
            make_private_dir(path.parent)
            if not path.exists():
                path.touch(mode=0o600)  # holds search queries and responses
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS cache "
            "(key TEXT PRIMARY KEY, namespace TEXT NOT NULL, value TEXT NOT NULL, "
            "created REAL NOT NULL)"
        )
        self._writes = 0
        self._purge()
        if isinstance(path, Path):
            make_private(path)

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
            self._writes += 1
            due = self._writes % PURGE_EVERY_WRITES == 0
        if due:
            self._purge()

    def _purge(self) -> None:
        """Delete entries past their lifetime. They are never read again, and they hold
        what the user searched for, so they are not kept on disk either."""
        with self._lock:
            self._db.execute(
                "DELETE FROM cache WHERE created < ?", (time.time() - self.ttl_seconds,)
            )
            self._db.commit()

    def delete(self, key: str) -> None:
        with self._lock:
            self._db.execute("DELETE FROM cache WHERE key = ?", (key,))
            self._db.commit()

    def close(self) -> None:
        with self._lock:
            self._db.close()
