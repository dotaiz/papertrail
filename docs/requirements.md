# Requirements

What PaperTrail is required to do, and where each requirement is implemented. This is the checklist the first version was built against.

## Product

| Requirement | Status | Where |
|---|---|---|
| Accept a research topic, question or problem statement | Done | `models/research.py`, CLI, web form |
| Ask first how far back to look and how many papers are wanted | Done | CLI prompts (`cli.build_request`), first fields of the web form |
| Default to the past 2 years | Done | `DEFAULT_YEARS_BACK`, `DEFAULT_YEARS_BACK` env var |
| Never return more than 50 papers | Done | `MAX_RESULTS_HARD_CAP` in the request model |
| Search trusted academic sources through official APIs | Done | `providers/academic/`, `core/trust.py` |
| Filters: year range, publication type, source, peer-review status, open access, minimum relevance | Done | `ResearchRequest`, `skills/search.apply_request_filters` |
| Retrieve and normalise metadata (title, authors, year, venue, type, DOI, URL, abstract, citations, open access) | Done | provider `parse_*` functions, `models/paper.py` |
| Detect duplicates and link preprints to published versions | Done | `skills/dedupe.py` |
| Verify citations and DOIs | Done | `skills/verify.py` |
| Relevance score 0 to 100 with a 40/30/20/10 rubric and an explanation | Done | `skills/relevance.py` |
| Quality indicator separate from relevance (citation and venue impact), with filter, sort and a "Where to start" list | Done | `skills/impact.py`, `ResearchReport.best_bets` |
| Group results by year, newest first, ranked by relevance within the year; plus an overall top list | Done | `ResearchReport.papers_by_year`, `top_papers` |
| Summarise each paper from available text | Done (abstracts) | `skills/summarize.py` |
| Literature synthesis: summary, themes, foundational work, evolution by year, methods, emerging approaches, agreements, disagreements, limitations, gaps, future directions, reading order | Done | `skills/synthesis.py`, `skills/gaps.py` |
| Distinguish reported, synthesized and inferred statements | Done | `CitedPoint.basis`, `CitationChecker` |
| Exports: Markdown, CSV, JSON, BibTeX | Done | `skills/export.py`, `skills/report.py` |
| Save sessions locally and cache API responses | Done | `core/store.py`, `core/cache.py` |
| Lightweight local web interface and a command line on the same workflow | Done | `ui/`, `cli.py` |

## LLM

| Requirement | Status | Where |
|---|---|---|
| Support OpenAI and Anthropic behind one interface | Done | `providers/llm/` |
| Select the provider and model through environment variables | Done | `core/config.py`, `.env.example` |
| Require only the selected provider's key; fail clearly when it is missing | Done | `load_settings` |
| Structured, schema-validated output | Done | `LLMProvider.complete` |
| Handle rate limits, timeouts, refusals, truncation and invalid output | Done | provider error mapping; skill fallbacks |
| Limit concurrency | Done | `MAX_LLM_CONCURRENCY` |

## Trust and safety

| Requirement | Status | Where |
|---|---|---|
| Never fabricate papers, authors, DOIs, venues, dates or citation counts | Done | Metadata bypasses the LLM; IDs are validated |
| Mark evidence level: metadata only, abstract, full text | Done | `Paper.evidence_level` |
| Mark preprints, retractions and unverified records | Done | `peer_review_status`, `is_retracted`, `Verification` |
| State the limitations of each search | Done | `SearchLog.limitations` |
| Treat external content as untrusted data | Done | `core/text.py`, prompts, browser rendering |
| No hardcoded keys; no keys in logs, reports or browser responses | Done | `core/config.py`, tests |
| No scraping, no bypassing access restrictions | Done | Official APIs and allowlist only |
| No automatic installation or execution of MCP servers | Done | PaperTrail connects to none |

## Engineering

| Requirement | Status | Where |
|---|---|---|
| Typed models and typed interfaces | Done | Pydantic models, `mypy --strict` |
| Tests with mocked APIs; live tests kept separate and labelled | Done | `tests/`, `pytest -m live` |
| Linting, formatting and type-checking | Done | ruff, mypy |
| Continuous integration | Done | `.github/workflows/ci.yml` |
| README, contributing guide, security policy, licence, `.env.example` | Done | repository root |

## Not included in this version

- Reading full text of papers.
- General web search.
- Citation-graph exploration.
- A hosted or multi-user deployment.
- Live validation of the Semantic Scholar integration (see `validation.md`).
