# What has been validated, and how

PaperTrail separates three kinds of evidence. This page records which applies to each part, as of version 0.1.0 (22 December 2026).

- **Live**: exercised against the real service.
- **Mocked**: exercised by automated tests against synthetic responses or a stubbed client. Shows that PaperTrail's logic handles those responses; does not show that the real service behaves that way.
- **Not validated**: written from documentation and not run against the service.

## External services

| Integration | Live | Mocked tests | Notes |
|---|---|---|---|
| OpenAlex search | Yes | Yes | Keyless. Also used live for the older-works search. |
| Crossref search and DOI batch lookup | Yes | Yes | Public pool, no `mailto`. |
| arXiv search | Yes | Yes | |
| Europe PMC search | Yes | Yes | |
| DataCite DOI lookup | Yes | Yes | Verified arXiv DOIs during live sessions. |
| doi.org handle lookup | Yes | Yes | Live test confirms an unregistered DOI is reported as a conflict. |
| Semantic Scholar search | **No** | Yes | Keyless requests returned HTTP 429 on every attempt; no key was available. Response parsing follows the public API documentation. |
| OpenAI (`gpt-5.4-mini`, Responses API structured output) | Yes | Yes (stubbed client) | Full sessions run end to end. |
| Anthropic (`claude-opus-5-5`, structured output, refusal fallback) | **No** | Yes (stubbed client) | No Anthropic key was available. Request shape and error handling are tested against a stub of the SDK client only. |
| OpenAlex with an API key | **No** | Yes | Header handling is tested with a mock only. |

## End-to-end workflows

| Workflow | Evidence |
|---|---|
| Command line, full session with OpenAI | Live. Several sessions of 8 to 12 papers: about 250 records retrieved from four sources, de-duplicated, scored, verified, summarised, synthesised and exported to all four formats. |
| Command line, search-only mode (no LLM) | Live. |
| Web interface: page, configuration, validation errors, session start, progress stream, saved sessions, exports | Live against a locally running server, and the rendered page was inspected in headless Chrome at desktop and narrow widths. |
| MCP server over stdio: handshake, tool listing, `search_papers` | Live with the official MCP Python client. `research_topic` shares the agent code path but was not called through MCP. |
| `papertrail check` | Live. |
| `examples/run_research.py` | Live, in search-only mode. |

## Automated tests

The default `pytest` run contains 170 tests and uses no network and no API keys. It passes on Python 3.11, 3.12 and 3.13, together with `ruff check`, `ruff format --check` and `mypy --strict`.

`pytest -m live` runs 7 further tests against the real services: one search per academic source, DOI verification against the real registries, and one structured LLM call. On 22 December 2026, 6 passed and 1 (Semantic Scholar) was skipped for lack of a key.

## Not covered

- Behaviour under sustained heavy use of the public API allowances.
- Sessions of the full 50 papers with a live LLM (the largest live session was 12 papers).
- Browsers other than Chrome.
- Windows (developed and run on macOS; CI runs on Linux).

## Reproducing

```bash
papertrail check      # one live call to each configured service
pytest -m live        # live integration tests
pytest                # mocked test suite
```
