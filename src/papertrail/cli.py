"""Command-line interface. Uses the same ResearchAgent as the web interface."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import sys
from pathlib import Path

from papertrail import __version__
from papertrail.core.config import ALL_PROVIDERS, Settings, load_settings
from papertrail.core.errors import ConfigError, PaperTrailError
from papertrail.core.store import SessionStore
from papertrail.models.paper import ImpactLevel, PublicationType
from papertrail.models.research import (
    MAX_RESULTS_HARD_CAP,
    PeerReviewFilter,
    ProgressEvent,
    ResearchReport,
    ResearchRequest,
    current_year,
)
from papertrail.skills.export import EXPORT_FORMATS, FILE_EXTENSIONS, export_report
from papertrail.skills.impact import IMPACT_LABELS
from papertrail.skills.report import llm_usage

FORMAT_ALIASES = {"md": "markdown", "bib": "bibtex"}


def _formats(value: str) -> list[str]:
    formats = []
    for raw in value.split(","):
        name = FORMAT_ALIASES.get(raw.strip().lower(), raw.strip().lower())
        if name not in EXPORT_FORMATS:
            raise argparse.ArgumentTypeError(
                f"unknown format {raw!r}; choose from {', '.join(EXPORT_FORMATS)}"
            )
        formats.append(name)
    return formats


def _csv_list(value: str) -> list[str]:
    return [item.strip().lower() for item in value.split(",") if item.strip()]


def _add_llm_choice(parser: argparse.ArgumentParser, what: str) -> None:
    parser.add_argument(
        "--provider",
        choices=["openai", "anthropic", "none"],
        help=f"LLM provider for {what} instead of the configured one; its key must be set "
        "('none' means search-only)",
    )
    parser.add_argument(
        "--model", help=f"LLM model for {what} instead of the configured one, e.g. claude-haiku-5-5"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="papertrail",
        description="PaperTrail: follow the evidence, discover the research.",
    )
    parser.add_argument("--version", action="version", version=f"papertrail {__version__}")
    parser.add_argument("--env-file", default=".env", help="path to a .env file (default: .env)")
    parser.add_argument("-v", "--verbose", action="store_true", help="show detailed logs")
    sub = parser.add_subparsers(dest="command", required=True)

    research = sub.add_parser("research", help="run a research session on a topic")
    research.add_argument("topic", help="research topic, question or problem statement")
    research.add_argument("-q", "--question", help="a specific research question (optional)")
    research.add_argument(
        "--years-back",
        type=int,
        help="how many years back to search (asked interactively if omitted; default 2)",
    )
    research.add_argument(
        "--from-year", type=int, help="first publication year (overrides --years-back)"
    )
    research.add_argument("--to-year", type=int, help="last publication year (default: this year)")
    research.add_argument(
        "-n",
        "--max-results",
        type=int,
        help=f"number of papers wanted, 1-{MAX_RESULTS_HARD_CAP} (asked interactively if omitted)",
    )
    research.add_argument(
        "--min-relevance", type=int, default=40, help="minimum score 0-100 (default 40)"
    )
    research.add_argument(
        "--types",
        type=_csv_list,
        default=[],
        help="comma-separated publication types: " + ", ".join(t.value for t in PublicationType),
    )
    research.add_argument(
        "--sources",
        type=_csv_list,
        default=[],
        help="comma-separated providers: " + ", ".join(ALL_PROVIDERS),
    )
    peer = research.add_mutually_exclusive_group()
    peer.add_argument("--exclude-preprints", action="store_true", help="leave out preprints")
    peer.add_argument("--preprints-only", action="store_true", help="only preprints")
    research.add_argument("--open-access", action="store_true", help="only open-access papers")
    research.add_argument(
        "--min-impact",
        type=ImpactLevel,
        choices=[ImpactLevel.MODERATE, ImpactLevel.HIGH, ImpactLevel.EXCEPTIONAL],
        metavar="LEVEL",
        help="keep only papers whose citation or venue standing is at least "
        "moderate, high or exceptional (drops most very recent papers and preprints)",
    )
    research.add_argument(
        "--min-citations", type=int, metavar="N", help="keep only papers cited at least N times"
    )
    research.add_argument(
        "--no-foundational",
        action="store_true",
        help="do not add older, highly cited works from before the year range",
    )
    research.add_argument(
        "--no-cache", action="store_true", help="ignore cached API and LLM responses"
    )
    research.add_argument(
        "-o", "--output-dir", default="papertrail_output", help="where to write exports"
    )
    research.add_argument(
        "-f",
        "--format",
        type=_formats,
        default=["markdown", "json", "csv", "bibtex"],
        help="comma-separated export formats: md, json, csv, bib (default: all)",
    )
    research.add_argument(
        "-y", "--yes", action="store_true", help="never prompt; use defaults for anything not given"
    )
    _add_llm_choice(research, "this session")

    serve = sub.add_parser("serve", help="start the local web interface")
    serve.add_argument("--host", default="127.0.0.1", help="bind address (default 127.0.0.1)")
    serve.add_argument("--port", type=int, default=8765, help="port (default 8765)")
    serve.add_argument("--open", action="store_true", help="also open the page in your browser")

    sub.add_parser("sessions", help="list saved research sessions")

    export = sub.add_parser("export", help="export a saved session")
    export.add_argument("session_id")
    export.add_argument("-f", "--format", type=_formats, default=["markdown"])
    export.add_argument("-o", "--output-dir", default="papertrail_output")

    check = sub.add_parser(
        "check", help="validate configuration and test each provider with one live call"
    )
    _add_llm_choice(check, "the check")
    sub.add_parser("mcp", help="run PaperTrail as an MCP server over stdio (needs the 'mcp' extra)")
    return parser


def _ask_int(prompt: str, default: int, low: int, high: int) -> int:
    while True:
        raw = input(f"{prompt} [{default}]: ").strip()
        if not raw:
            return default
        if raw.isdigit() and low <= int(raw) <= high:
            return int(raw)
        print(f"  Please enter a whole number between {low} and {high}.")


def build_request(
    args: argparse.Namespace, settings: Settings, interactive: bool
) -> ResearchRequest:
    """Turn CLI arguments into a request, asking for the search depth when not given."""
    cap = settings.max_search_results
    years_back = args.years_back
    max_results = args.max_results
    if interactive and years_back is None and args.from_year is None:
        year = current_year()
        years_back = _ask_int(
            f"How many years back should I look? (0 = only {year})",
            settings.default_years_back,
            0,
            100,
        )
    if interactive and max_results is None:
        max_results = _ask_int(f"How many papers do you want? (max {cap})", cap, 1, cap)

    if max_results is not None and max_results > cap:
        print(f"Note: results are capped at {cap}; using {cap}.", file=sys.stderr)
        max_results = cap
    peer = (
        PeerReviewFilter.EXCLUDE_PREPRINTS
        if args.exclude_preprints
        else PeerReviewFilter.PREPRINTS_ONLY
        if args.preprints_only
        else PeerReviewFilter.ANY
    )
    return ResearchRequest(
        topic=args.topic,
        question=args.question,
        years_back=settings.default_years_back if years_back is None else years_back,
        year_from=args.from_year,
        year_to=args.to_year,
        max_results=cap if max_results is None else max_results,
        min_relevance=args.min_relevance,
        publication_types=args.types,
        sources=args.sources,
        peer_review=peer,
        open_access_only=args.open_access,
        min_impact=args.min_impact,
        min_citations=args.min_citations,
        include_foundational=not args.no_foundational,
        use_cache=not args.no_cache,
        llm_provider=args.provider,
        llm_model=args.model,
    )


def write_exports(report: ResearchReport, formats: list[str], output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for fmt in dict.fromkeys(formats):
        path = output_dir / f"papertrail-{report.id}.{FILE_EXTENSIONS[fmt]}"
        path.write_text(export_report(report, fmt), encoding="utf-8")
        paths.append(path)
    return paths


def print_summary(report: ResearchReport) -> None:
    print()
    if report.search_failed:
        print("No papers were found, because the academic sources could not be reached:")
        for run in report.search_log.providers:
            for error in run.errors[:1]:
                print(f"  {run.provider}: {error}")
        print("Check your internet connection (and any proxy settings), then try again.")
        return
    if not report.papers:
        print("No papers met the filters and relevance threshold.")
    for year, papers in report.papers_by_year():
        print(f"{year if year is not None else 'Year unknown'}")
        for paper in papers:
            marker = " (older work, outside your year range)" if paper.outside_window else ""
            impact = IMPACT_LABELS[paper.impact_level]
            print(
                f"  [{paper.ref:>2}] {paper.score:>3}/100  {impact:<21}  {paper.title[:80]}{marker}"
            )
    best = report.best_bets()
    if best:
        print("\nWhere to start (strong match and well regarded):")
        for paper in best:
            older = " (older work, outside your year range)" if paper.outside_window else ""
            print(f"  [{paper.ref:>2}] {paper.title[:100]}{older}")
    limitations = report.search_log.limitations
    if limitations:
        print("\nLimitations of this search:")
        for item in limitations:
            print(f"  - {item}")


async def run_research(args: argparse.Namespace, settings: Settings) -> int:
    from papertrail.agent.research_agent import ResearchAgent

    interactive = not args.yes and sys.stdin.isatty()
    request = build_request(args, settings, interactive)
    year_from, year_to = request.window
    chosen = settings.with_llm(request.llm_provider, request.llm_model)
    llm = f"{chosen.llm_provider} / {chosen.llm_model}" if chosen.llm_enabled else "none"
    print(f"Topic:   {request.topic}")
    print(
        f"Window:  {year_from}-{year_to}   Papers wanted: up to {request.max_results}   LLM: {llm}"
    )
    if not chosen.llm_enabled:
        why = "No LLM key configured" if not settings.llm_enabled else "No LLM chosen"
        print(
            f"{why}: running in search-only mode (keyword relevance, no summaries).",
            file=sys.stderr,
        )

    def on_progress(event: ProgressEvent) -> None:
        print(f"  [{event.stage}] {event.message}", flush=True)

    agent = ResearchAgent(settings, store=SessionStore(settings.data_dir))
    try:
        report = await agent.run(request, on_progress)
    finally:
        await agent.aclose()
    # The files are written before the results are printed, so that nothing the terminal
    # does with the text below can cost the user the report.
    paths = (
        [] if report.search_failed else write_exports(report, args.format, Path(args.output_dir))
    )
    print_summary(report)
    if report.search_failed:
        return 1
    print("\nSaved:")
    for path in paths:
        print(f"  {path}")
    print(f"Session id: {report.id}")
    if report.search_log.llm_calls:
        log = report.search_log
        print(f"LLM use:    {llm_usage(log)}, {log.llm_provider} / {log.llm_model}")
    return 0


def run_sessions(settings: Settings) -> int:
    sessions = SessionStore(settings.data_dir).list()
    if not sessions:
        print('No saved sessions yet. Run: papertrail research "your topic"')
        return 0
    for s in sessions:
        print(
            f"{s.id}  {s.created_at[:16]}  {s.paper_count:>2} papers  {s.year_from}-{s.year_to}  {s.topic[:70]}"
        )
    return 0


def run_export(args: argparse.Namespace, settings: Settings) -> int:
    report = SessionStore(settings.data_dir).load(args.session_id)
    if report is None:
        print(f"No saved session with id {args.session_id!r}.", file=sys.stderr)
        return 1
    for path in write_exports(report, args.format, Path(args.output_dir)):
        print(path)
    return 0


async def run_check(settings: Settings) -> int:
    """Live smoke test: one small real call per provider. Costs a few LLM tokens."""
    from pydantic import BaseModel

    from papertrail.core.http import HttpClient
    from papertrail.providers.academic import SearchFilters, build_providers
    from papertrail.providers.llm import build_llm

    print("Configuration")
    for key, value in settings.public_summary().items():
        if key != "llm_options":
            print(f"  {key}: {value}")
    for option in settings.llm_options():
        state = f"key found, model {option['model']}" if option["key_configured"] else "no key"
        print(f"  {option['provider']}: {state}")

    failures = 0
    http = HttpClient(timeout=settings.http_timeout_seconds)
    print("\nAcademic providers (live)")
    try:
        for name, provider in build_providers(settings, http).items():
            reason = provider.unavailable_reason()
            if reason:
                print(f"  {name:<16} skipped: {reason}")
                continue
            try:
                found = await provider.search(
                    "machine learning",
                    SearchFilters(year_from=current_year() - 1),
                    3,
                    use_cache=False,
                )
                print(f"  {name:<16} ok ({len(found)} records)")
            except PaperTrailError as exc:
                failures += 1
                print(f"  {name:<16} FAILED: {exc}")
    finally:
        await http.aclose()

    print("\nLLM provider (live)")
    llm = build_llm(settings)
    if llm is None:
        print("  none configured (search-only mode)")
    else:

        class Ping(BaseModel):
            reply: str

        try:
            result = await llm.complete(
                system="Reply with the single word: ok",
                user="ping",
                schema=Ping,
                max_output_tokens=2000,
                use_cache=False,
            )
            print(f"  {llm.name} / {llm.model}: ok (replied {result.reply[:20]!r})")
        except PaperTrailError as exc:
            failures += 1
            print(f"  {llm.name} / {llm.model}: FAILED: {exc}")
        finally:
            await llm.aclose()
    return 1 if failures else 0


def print_what_the_terminal_can_show() -> None:
    """Replace a character the terminal cannot show instead of failing on it.

    A title can hold any character. An output encoding that lacks one (a Windows code
    page, used there whenever the output goes to a file or to another program) would
    otherwise end a finished session with an error.
    """
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        with contextlib.suppress(ValueError, OSError):  # a closed or unusual stream
            reconfigure(errors="replace")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    print_what_the_terminal_can_show()
    try:
        settings = load_settings(args.env_file)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    logging.basicConfig(
        level=logging.INFO
        if args.verbose
        else getattr(logging, settings.log_level.upper(), logging.WARNING),
        format="%(levelname)s %(name)s: %(message)s",
    )
    try:
        if args.command == "research":
            return asyncio.run(run_research(args, settings))
        if args.command == "sessions":
            return run_sessions(settings)
        if args.command == "export":
            return run_export(args, settings)
        if args.command == "check":
            return asyncio.run(run_check(settings.with_llm(args.provider, args.model)))
        if args.command == "serve":
            from papertrail.ui.app import serve

            serve(settings, args.host, args.port, open_browser=args.open)
            return 0
        if args.command == "mcp":
            from papertrail.tools.mcp_server import run_stdio

            run_stdio(settings)
            return 0
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except (PaperTrailError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
