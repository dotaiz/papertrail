"""Run one PaperTrail research session from Python.

Usage:
    python examples/run_research.py "your research topic"

Reads configuration from .env (see .env.example). Makes live calls to the
academic APIs and, if a key is configured, to the selected LLM provider.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from papertrail.agent.research_agent import ResearchAgent
from papertrail.core.config import load_settings
from papertrail.core.store import SessionStore
from papertrail.models.research import ProgressEvent, ResearchRequest
from papertrail.skills.export import export_report


def show_progress(event: ProgressEvent) -> None:
    print(f"  [{event.stage}] {event.message}")


async def main(topic: str) -> None:
    settings = load_settings()
    agent = ResearchAgent(settings, store=SessionStore(settings.data_dir))
    request = ResearchRequest(
        topic=topic,
        years_back=2,  # search this year and the two before it
        max_results=10,  # never more than 50
        min_relevance=40,
    )
    try:
        report = await agent.run(request, show_progress)
    finally:
        await agent.aclose()

    for year, papers in report.papers_by_year():
        print(f"\n{year}")
        for paper in papers:
            status = paper.verification.status.value if paper.verification else "unverified"
            print(f"  [{paper.ref}] {paper.score:>3}/100  {paper.title[:80]}  ({status})")

    output = Path(f"papertrail-{report.id}.md")
    output.write_text(export_report(report, "markdown"), encoding="utf-8")
    print(f"\nReport written to {output.resolve()}")
    print("Limitations of this search:")
    for note in report.search_log.limitations:
        print(f"  - {note}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1]))
