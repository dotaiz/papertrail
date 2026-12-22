"""Local persistence for finished research sessions (one JSON file per session)."""

from __future__ import annotations

import re
from pathlib import Path

from pydantic import BaseModel, ValidationError

from papertrail.core.files import make_private_dir, write_private
from papertrail.models.research import ResearchReport

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


class SessionSummary(BaseModel):
    id: str
    created_at: str
    topic: str
    paper_count: int
    year_from: int | None
    year_to: int | None
    llm: str | None


class SessionStore:
    def __init__(self, data_dir: Path) -> None:
        self._dir = data_dir / "sessions"

    def _path(self, session_id: str) -> Path:
        if not _ID_RE.fullmatch(session_id):
            raise ValueError("invalid session id")
        return self._dir / f"{session_id}.json"

    def save(self, report: ResearchReport) -> Path:
        make_private_dir(self._dir)
        path = self._path(report.id)
        write_private(path, report.model_dump_json(indent=2))
        return path

    def load(self, session_id: str) -> ResearchReport | None:
        try:
            path = self._path(session_id)
        except ValueError:
            return None
        if not path.is_file():
            return None
        try:
            report = ResearchReport.model_validate_json(path.read_text(encoding="utf-8"))
        except (ValidationError, OSError, ValueError):
            return None
        # The id inside the file is used in export file names. A file whose content
        # claims another id (copied in from elsewhere, or edited) is not a session.
        return report if report.id == session_id else None

    def delete(self, session_id: str) -> bool:
        try:
            path = self._path(session_id)
        except ValueError:
            return False
        if path.is_file():
            path.unlink()
            return True
        return False

    def list(self) -> list[SessionSummary]:
        if not self._dir.is_dir():
            return []
        summaries = []
        for path in self._dir.glob("*.json"):
            report = self.load(path.stem)
            if report is None:
                continue
            llm = report.search_log.llm_model
            summaries.append(
                SessionSummary(
                    id=report.id,
                    created_at=report.created_at,
                    topic=report.request.topic,
                    paper_count=len(report.papers),
                    year_from=report.request.year_from,
                    year_to=report.request.year_to,
                    llm=llm,
                )
            )
        return sorted(summaries, key=lambda s: s.created_at, reverse=True)
