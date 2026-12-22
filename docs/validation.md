# What has been validated, and how

PaperTrail separates three kinds of evidence. This page records which applies to each part, as of version 0.1.0 (22 December 2026).

- **Live**: exercised against the real service.
- **Mocked**: exercised by automated tests against synthetic responses or a stubbed client. Shows that PaperTrail's logic handles those responses; does not show that the real service behaves that way.
- **Not validated**: written from documentation and not run against the service.

## External services

| Integration | Live | Mocked tests | Notes |
|---|---|---|---|
| OpenAlex search | Yes | Yes | Keyless. Also used live for the older-works search. |
| Crossref search and DOI batch lookup | Yes | Yes | |
| arXiv search | Yes | Yes | |
| Europe PMC search | Yes | Yes | |
| DataCite DOI lookup | Yes | Yes | Verified arXiv DOIs during live sessions. |
| doi.org handle lookup | Yes | Yes | Live test confirms an unregistered DOI is reported as a conflict. |
| Semantic Scholar search | **No** | Yes | Keyless requests returned HTTP 429 on every attempt; no key was available. Response parsing follows the public API documentation. |
| OpenAI (`gpt-5.4-mini`, Responses API structured output) | Yes | Yes (stubbed client) | Full sessions run end to end. |
| Anthropic (`claude-opus-5-5`, structured output, refusal fallback) | Yes | Yes (stubbed client) | One full 5-paper session ran end to end (9 calls: topic analysis, scoring, summaries, synthesis, gap analysis), and the API accepted the refusal-fallback option. No refusal occurred, so the fallback itself has not been seen in action. |
| OpenAlex with an API key | Yes | Yes | |
| OpenAlex impact data: citation percentile and field-weighted impact on works, by-DOI batch lookup, venue citation rate from `/sources` | Yes | Yes | Live sessions looked up about 50 to 100 candidates each. The mocked tests route OpenAlex by path and filter, so a by-DOI lookup cannot be satisfied by search results. |
| OpenAlex allowance used up (HTTP 429 with a long `Retry-After`) | **No** | Yes | Simulated only. The real allowance was never exhausted during testing. |
| Crossref with a contact address (`mailto`) | Yes | Yes | |

## End-to-end workflows

| Workflow | Evidence |
|---|---|
| Command line, full session with Anthropic | Live. One 5-paper session, three 10 to 15-paper sessions of about two and a half minutes each, and one 50-paper session of about five minutes. |
| Impact signals and the minimum-impact filter | Live, on two topics. Clinical question answering with retrieval-augmented generation: 15 papers came back as 1 exceptional, 3 high, 5 moderate, 1 limited and 5 too early to tell, and the levels matched what the citation counts and venues suggest on inspection. Perovskite solar cell stability: 50 papers came back as 5 exceptional, 21 high, 16 moderate, 5 limited and 3 too early; venue citation rates run higher in that field, so "high" is easier to reach there. An earlier build, run with `--min-impact high` on the first topic, returned 10 papers that were all high or exceptional and counted the relevant papers it left out; that filtered run has not been repeated since the candidate selection changed. The thresholds have not been tuned per field. |
| Only an LLM key set (no OpenAlex key, no contact address) | Live. A default-size session (50 papers, 2 years) with Anthropic: 978 records from four sources, 681 unique works, 116 assessed, 50 selected, 48 DOIs verified, impact present on all 50, 25 LLM calls, just under five minutes. It used $0.0072 of OpenAlex's $0.10 daily keyless allowance, which works out at about 13 such sessions a day. |
| Web interface: impact chip, "Where to start" list, impact details | A saved live session was opened in headless Chrome and inspected. The new filter fields were exercised through the API by the automated tests, not by submitting the form in a browser. |
| Command line, full session with OpenAI | Live. Several sessions of 8 to 12 papers: about 250 records retrieved from four sources, de-duplicated, scored, verified, summarised, synthesised and exported to all four formats. |
| Command line, search-only mode (no LLM) | Live. |
| Web interface, default settings (2 years, 50 papers) | Live, driven through the real page in headless Chrome: the form was filled in and submitted, progress arrived over the event stream, and all four result tabs rendered. 746 records retrieved from OpenAlex, Crossref and arXiv (Europe PMC was skipped as off-topic for a software-engineering question), 561 unique works, 116 scored, 50 selected; 45 verified and 5 unverified for lack of a DOI; 49 abstracts summarised; full synthesis; 25 LLM calls with no failures, refusals or truncation; about 3 minutes. The browser console showed no script errors. |
| Web interface: configuration endpoint, validation errors, saved sessions, exports, narrow-screen layout | Live against a locally running server; pages inspected in headless Chrome. |
| MCP server over stdio: handshake, tool listing, `search_papers` | Live with the official MCP Python client. `research_topic` shares the agent code path but was not called through MCP. |
| `papertrail check` | Live. |
| `examples/run_research.py` | Live, in search-only mode. |

## Automated tests

The default `pytest` run contains 213 tests and uses no network and no API keys. It passes on Python 3.11, 3.12 and 3.13, together with `ruff check`, `ruff format --check` and `mypy --strict`. The tests pin "this year" to 2026, so they do not start failing as the calendar moves on.

Library versions used for all of the above: openai 3.74, anthropic 2.24, httpx 0.29, pydantic 2.14, fastapi 0.168, mcp 2.4. Older versions of the two LLM SDKs have not been tried, which is why `pyproject.toml` requires at least these.

`pytest -m live` runs 7 further tests against the real services: one search per academic source, DOI verification against the real registries, and one structured LLM call. On 22 December 2026, 6 passed and 1 (Semantic Scholar) was skipped for lack of a key; the LLM test passed with OpenAI and again with Anthropic.

## Not covered

- Behaviour under sustained heavy use of the public API allowances.
- More than one live session at the full 50 papers. The one that was run completed cleanly, but one run cannot show how often an LLM call fails or is cut off at that size.
- Browsers other than Chrome.
- Windows (developed and run on macOS; CI runs on Linux).

## Reproducing

```bash
papertrail check      # one live call to each configured service
pytest -m live        # live integration tests
pytest                # mocked test suite
```
