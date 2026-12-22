"""Files PaperTrail keeps on the user's computer.

Saved sessions and the cache hold what the user searched for, so they are created
readable by their owner only (on systems that have such permissions).
"""

from __future__ import annotations

import contextlib
import os
from pathlib import Path


def make_private_dir(path: Path) -> None:
    """Create ``path`` and any missing parents, readable by the owner only.

    A directory that already exists is left as it is: it may be one the user chose
    and shares on purpose.
    """
    missing = [p for p in (path, *path.parents) if not p.exists()]
    for directory in reversed(missing):
        directory.mkdir(mode=0o700, exist_ok=True)


def write_private(path: Path, text: str) -> None:
    """Write a text file that only its owner can read."""
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(text)
    make_private(path)  # a file that was already there keeps its old mode otherwise


def make_private(path: Path) -> None:
    with contextlib.suppress(OSError):
        path.chmod(0o600)
