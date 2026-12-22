"""Local web interface: a small FastAPI app serving one static page and a JSON API.

Research runs as a background task; the page follows it through a
server-sent-events stream of the agent's real progress events. The server binds
to 127.0.0.1 by default and has no authentication: it is a single-user local tool.
"""

from __future__ import annotations

import asyncio
import json
import secrets
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from papertrail import __version__
from papertrail.agent.research_agent import ResearchAgent
from papertrail.core.config import Settings
from papertrail.core.errors import PaperTrailError
from papertrail.core.store import SessionStore, SessionSummary
from papertrail.models.paper import PublicationType
from papertrail.models.research import (
    MAX_YEARS_BACK,
    PeerReviewFilter,
    ProgressEvent,
    ResearchReport,
    ResearchRequest,
    current_year,
)
from papertrail.skills.export import EXPORT_FORMATS, FILE_EXTENSIONS, MEDIA_TYPES, export_report

STATIC_DIR = Path(__file__).parent / "static"
MAX_FINISHED_JOBS = 20


@dataclass
class Job:
    """One research run started from the web page."""

    events: list[ProgressEvent] = field(default_factory=list)
    done: bool = False
    session_id: str | None = None
    error: str | None = None
    changed: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task[None] | None = None

    def publish(self, event: ProgressEvent) -> None:
        self.events.append(event)
        self.changed.set()


def create_app(settings: Settings, agent: ResearchAgent | None = None) -> FastAPI:
    app = FastAPI(title="PaperTrail", version=__version__, docs_url=None, redoc_url=None)
    store = SessionStore(settings.data_dir)
    research_agent = agent or ResearchAgent(settings, store=store)
    if research_agent.store is None:
        research_agent.store = store
    jobs: dict[str, Job] = {}

    @app.get("/api/config")
    def config() -> dict[str, object]:
        year = current_year()
        return {
            **settings.public_summary(),
            "version": __version__,
            "current_year": year,
            "max_years_back": MAX_YEARS_BACK,
            "publication_types": [t.value for t in PublicationType],
            "peer_review_filters": [f.value for f in PeerReviewFilter],
            "providers": [
                {
                    "name": name,
                    "label": provider.label,
                    "available": provider.unavailable_reason() is None,
                    "note": provider.unavailable_reason(),
                }
                for name, provider in research_agent.providers.items()
            ],
            "export_formats": list(EXPORT_FORMATS),
        }

    @app.post("/api/research", status_code=202)
    async def start_research(request: ResearchRequest) -> dict[str, str]:
        if any(not job.done for job in jobs.values()):
            raise HTTPException(409, "A research session is already running. Please wait for it.")
        if request.max_results > settings.max_search_results:
            request = request.model_copy(update={"max_results": settings.max_search_results})
        for old_id in [i for i, j in jobs.items() if j.done][:-MAX_FINISHED_JOBS]:
            jobs.pop(old_id, None)
        job_id = secrets.token_hex(8)
        job = jobs[job_id] = Job()

        async def run() -> None:
            try:
                report = await research_agent.run(request, job.publish)
                job.session_id = report.id
            except PaperTrailError as exc:
                job.error = str(exc)
            except Exception as exc:  # noqa: BLE001 - report any failure to the page, never hang
                job.error = f"Unexpected error: {type(exc).__name__}"
            finally:
                job.done = True
                job.changed.set()

        job.task = asyncio.create_task(run())
        return {"job_id": job_id}

    @app.get("/api/research/{job_id}/events")
    async def research_events(job_id: str) -> StreamingResponse:
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(404, "Unknown research job.")

        async def stream() -> AsyncIterator[str]:
            sent = 0
            while True:
                job.changed.clear()
                while sent < len(job.events):
                    yield f"event: progress\ndata: {job.events[sent].model_dump_json()}\n\n"
                    sent += 1
                if job.done:
                    payload = {"session_id": job.session_id, "error": job.error}
                    yield f"event: finished\ndata: {json.dumps(payload)}\n\n"
                    return
                try:
                    await asyncio.wait_for(job.changed.wait(), timeout=15)
                except TimeoutError:
                    yield ": keep-alive\n\n"

        return StreamingResponse(
            stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
        )

    @app.get("/api/sessions")
    def list_sessions() -> list[SessionSummary]:
        return store.list()

    def _load(session_id: str) -> ResearchReport:
        report = store.load(session_id)
        if report is None:
            raise HTTPException(404, "No saved session with that id.")
        return report

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: str) -> ResearchReport:
        return _load(session_id)

    @app.delete("/api/sessions/{session_id}", status_code=204)
    def delete_session(session_id: str) -> Response:
        if not store.delete(session_id):
            raise HTTPException(404, "No saved session with that id.")
        return Response(status_code=204)

    @app.get("/api/sessions/{session_id}/export")
    def export_session(session_id: str, format: str = "markdown") -> Response:
        if format not in EXPORT_FORMATS:
            raise HTTPException(400, f"Unknown format. Choose from: {', '.join(EXPORT_FORMATS)}")
        report = _load(session_id)
        filename = f"papertrail-{report.id}.{FILE_EXTENSIONS[format]}"
        return Response(
            export_report(report, format),
            media_type=f"{MEDIA_TYPES[format]}; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.middleware("http")
    async def security_headers(request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'"
        )
        return response

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


def serve(settings: Settings, host: str = "127.0.0.1", port: int = 8765) -> None:
    import uvicorn

    if host not in {"127.0.0.1", "localhost", "::1"}:
        print(
            f"Warning: binding to {host} exposes PaperTrail, which has no authentication, "
            "to other machines on your network."
        )
    print(f"PaperTrail is running at http://{host}:{port}  (Ctrl+C to stop)")
    uvicorn.run(create_app(settings), host=host, port=port, log_level="warning")
