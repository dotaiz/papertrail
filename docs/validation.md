# What has been validated, and how

PaperTrail separates three kinds of evidence. This page records which applies to each part, as of version 0.1.0 (22 December 2026).

- **Live**: exercised against the real service.
- **Mocked**: exercised by automated tests against synthetic responses or a stubbed client. Shows that PaperTrail's logic handles those responses; does not show that the real service behaves that way.
- **Not validated**: written from documentation and not run against the service.

Where a live run was made on an earlier build of the same day and not repeated on the final code, the entry says so.

## External services

| Integration | Live | Mocked tests | Notes |
|---|---|---|---|
| OpenAlex search | Yes | Yes | With and without a key. Also used live for the older-works search. |
| Crossref search and DOI batch lookup | Yes | Yes | |
| arXiv search | Yes | Yes | |
| Europe PMC search | Yes | Yes | |
| DataCite DOI lookup | Yes | Yes | An arXiv DOI was found there when each verification route was called directly with one DOI. |
| doi.org handle lookup | Yes | Yes | A DOI registered outside Crossref and DataCite came back as partially verified, and an unregistered DOI as a conflict. |
| Semantic Scholar search | **No** | Yes | Keyless requests returned HTTP 429 on every attempt; no key was available. Response parsing follows the public API documentation. |
| OpenAI (`gpt-5.4-mini`, Responses API structured output) | Yes | Yes (stubbed client) | `papertrail check` and one 8-paper session on the final code (11 calls). A 50-paper request ran on an earlier build. |
| Anthropic (`claude-opus-5-5`, structured output, refusal fallback) | Yes | Yes (stubbed client) | `papertrail check` and one 15-paper session on the final code (13 calls; it is the sample report). A 50-paper session ran on an earlier build. The API accepted the refusal-fallback option. No refusal occurred, so the fallback itself has not been seen in action. |
| Other Claude models | Partly | No | `papertrail check` passed with `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-sonnet-5-5` and `claude-haiku-5-5`. Only `claude-haiku-5-5` also ran full sessions (5 papers, from the command line and through the web page). |
| OpenAlex impact data: citation percentile and field-weighted impact on works, by-DOI batch lookup, venue citation rate from `/sources` | Yes | Yes | The mocked tests route OpenAlex by path and filter, so a by-DOI lookup cannot be satisfied by search results. |
| OpenAlex allowance used up (HTTP 429 with a long `Retry-After`) | **No** | Yes | Simulated only. The real allowance was never exhausted during testing. |
| Crossref with a contact address | Yes | Yes | The address goes in the `User-Agent` header. A live response carried `x-api-pool: polite-array` with the address and `public-array` without it. |

## End-to-end workflows

On the final code unless the entry says otherwise. One change was made after the sessions with an LLM listed here: the command line now writes its files before it prints the results, and prints a replacement for a character the terminal cannot show. After that change the command line was run again live in search-only mode, on macOS and in a Linux container, the MCP server was checked again over stdio, and every automated check was repeated. The sessions with an LLM were not repeated. The choice of model per session was added after that; what was run with it is in the row on choosing the model. Last of all the page was given its present layout (a sidebar of saved sessions, progress by stage, new paper cards). The other rows describe runs through the earlier layout, which used the same server and the same session data; what was run on the present layout is in its own row.

| Workflow | Evidence |
|---|---|
| Command line, full session with Anthropic | Live. 15 papers in about three minutes: 315 records from four sources, 237 unique works, 70 assessed, 15 selected, 14 verified and 1 partially verified, 15 abstracts summarised, 13 LLM calls. The report is [`examples/sample-report.md`](../examples/sample-report.md). |
| Command line, full session with OpenAI | Live. 8 papers in 70 seconds: 164 records, 119 unique works, 52 assessed, 8 verified, 11 LLM calls. |
| Command line, the two opening questions | Live in a terminal session. PaperTrail asked how many years back to look and how many papers were wanted; the answers 1 and 3 gave a session for 2025 to 2026 with 3 papers. |
| Command line, search-only mode (no LLM) | Live. 50 papers in 23 seconds: 407 records from four sources, 379 unique works, 107 assessed, 49 verified and 1 partially verified. |
| A repeated session reuses its LLM answers | Live. The same 5-paper request was run twice against one data folder: 10 LLM calls and 75 seconds the first time, no calls and 1 second the second, with the same papers, scores and overview and a note in the report saying that 10 answers were reused. |
| Web interface | Live, driven through the real page in headless Chrome. A saved 15-paper session was opened and its four tabs rendered; the 167 citations inside statements were buttons, and clicking one moved to that paper. All four exports were downloaded by clicking their links. A new 5-paper session was started from the form, 15 progress messages arrived over the event stream, and it finished in 67 seconds. That session was then deleted from the page. The browser reported no script errors. |
| Choosing the model for a session | Live, through the page in headless Chrome, on a server with an Anthropic key and no OpenAI key. OpenAI was greyed out and labelled as having no key. A 5-paper session with `claude-haiku-5-5` chosen from the list ran in 79 seconds and its search record names that model; the choice was still selected after reloading the page. A typed model name that does not exist stopped the session in one second with the provider's message and saved nothing. **None: search only** ran a session without any LLM call although a key was configured. Requests sent directly to the server for a provider without a key, an unknown provider and a malformed model name were each refused with 422. On the command line, `check --model` passed with `claude-haiku-5-5`, and a wrong name was reported by `check` and stopped `research`. With no key at all, both providers were greyed out, the page said so, and a search-only session ran. With both keys, OpenAI was chosen on the page and a 5-paper session ran on `gpt-5.4-mini` in 87 seconds. On the restyled page a saved session was opened again, its four exports downloaded by click, a citation followed to its paper and a session deleted, with no script errors. Over MCP, a configured model that does not exist came back to the client as a tool error carrying the provider's message, and the server went on answering. No session was run with a model outside the tested list. |
| The page in its present layout | Live, in headless Chrome, with both keys configured. On first load the form, the model choice and the saved sessions were shown. A saved 15-paper session was opened from the sidebar: its five counts, four tabs, 208 citation buttons and the arrow keys on the tabs worked, a citation and a "Where to start" entry each moved to their paper and opened it, sorting re-ordered the list, and the four export links each returned their file (fetched, not clicked this time). A search-only session of 3 papers ran in 8 seconds, with the form replaced by the progress stages while it ran and the two stages it does not need shown as skipped. A 3-paper session on `claude-haiku-5-5` chosen from the list ran in 71 seconds with every stage done. A model name that does not exist stopped at the first stage, brought the form back with the provider's message and saved nothing. Two sessions were deleted from the sidebar, and deleting the open one returned to the form. At 400 pixels wide no view scrolled sideways. On a server with no key at all, both providers were greyed out and a search-only session ran. The browser reported no script errors and no blocked styles. States the real sessions do not contain were drawn from two hand-edited copies of a saved session (synthetic, not live): a retracted paper whose record conflicts with the registry, a paper with no score, no abstract, no author and a 300-character unbroken title, a grounding warning, and a session with no papers; each rendered at 1440 and 420 pixels without sideways scrolling. The five commands under "Example workflows" in [`command-line.md`](command-line.md) were each run as written with `--provider none` added, and each wrote its report. The two diagrams (one in the README, one in [`architecture.md`](architecture.md)) were drawn with the Mermaid library in a scratch page; how GitHub draws them has not been seen. Not tried: the no-key and one-key servers beyond that one check, a session longer than 3 papers, any browser but Chrome, a screen reader. |
| Web interface against other websites | Live in the same browser. A page served from another site, and one from another port of the same host, could not read the session list, start a session (by `fetch` or by submitting a form), delete a session or load the API as a script: every attempt was answered with 403 or blocked by the browser. A request that reached the server under another host name, as in DNS rebinding, was answered with 403. |
| Web interface at the default size (2 years, 50 papers) | Live on earlier builds, through the page. With `gpt-5.4-mini`: 746 records, 561 unique works, 116 assessed, 50 selected, 25 LLM calls, about 3 minutes. With `claude-opus-5-5`: 1,006 records, 796 unique works, 112 assessed, 50 selected, 25 LLM calls, a little over 5 minutes. Not repeated on the final code. |
| MCP server over stdio | Live with the official MCP Python client: handshake, tool listing (the read-only and not-read-only labels were read as sent on the wire), `search_papers`, and `research_topic` in search-only mode, which returned a report and saved a session. `research_topic` with an LLM was not called through MCP; it runs the same code as the command line. |
| Source selection by topic | Live with `gpt-5.4-mini`: Europe PMC was kept for a drug-discovery topic, arXiv was left out for a purely clinical one, and Europe PMC was left out for a software topic. |
| Impact signals and the minimum-impact filter | Live on earlier builds, on two topics. Clinical question answering with retrieval-augmented generation: 15 papers came back as 1 exceptional, 3 high, 5 moderate, 1 limited and 5 too early to tell, and the levels matched what the citation counts and venues suggest on inspection. Perovskite solar cell stability: 50 papers came back as 5 exceptional, 21 high, 16 moderate, 5 limited and 3 too early. A run with `--min-impact high` returned 10 papers that were all high or exceptional. The thresholds have not been tuned per field. |
| Only an LLM key set (no OpenAlex key, no contact address) | Live on an earlier build. A default-size session used $0.0072 of OpenAlex's $0.10 daily keyless allowance, which works out at about 13 such sessions a day. |
| `papertrail check` | Live, with each LLM provider. |
| `pytest -m live` | 7 tests against the real services: one search per academic source, DOI verification against the real registries, and one structured LLM call. 6 passed and 1 (Semantic Scholar) was skipped for lack of a key. |
| `examples/run_research.py` | Live, in search-only mode, from a fresh clone. |

## Automated tests

The default `pytest` run contains 399 tests and uses no network and no API keys. All 399 pass on the macOS development machine. From a fresh clone, in Linux containers, the run passes on Python 3.11, 3.12, 3.13, 3.14 and 3.15 together with `ruff check`, `ruff format --check` and `mypy --strict`. One of the 399 runs the web page's own code and needs Node.js: it is skipped in a container without Node.js and passes in one that has it. The tests pin "this year" to 2026, so they do not start failing as the calendar moves on.

The GitHub Actions workflow in `.github/workflows/` runs those same commands. The result above comes from running its steps locally in containers. Its first run on GitHub, on the first push (22 December 2026), passed on Python 3.11, 3.12, 3.13, 3.14 and 3.15.

Library versions:

- The live sessions recorded on this page ran with openai 3.74, anthropic 2.24, httpx 0.29, pydantic 2.14, fastapi 0.168 and mcp 2.4.
- A fresh install on 22 December 2026 brings openai 3.75 and anthropic 2.25. With those, `papertrail check` passed for both providers and one 5-paper session ran with each (`claude-haiku-5-5` and `gpt-5.4-mini`, 10 LLM calls each).
- With the oldest versions `pyproject.toml` allows (httpx 0.27, python-dotenv 1.0, fastapi 0.110, pydantic 2.7, uvicorn 0.29, openai 3.74, anthropic 2.24) the tests pass, `papertrail check` reaches the four sources, and a live search-only session runs through the web server with its progress stream and all four exports. No LLM call was made in that set-up. The MCP extra is not part of it: `mcp` itself needs pydantic 2.12 or newer.
- Older versions of the two LLM SDKs have not been tried, which is why `pyproject.toml` requires at least these.

Installation was checked three ways in Linux containers: the Quick start commands from the README exactly as written, with no API key; an editable install with the development extras; and a regular (non-editable) install from a built wheel, which has to ship the web page's files.

## Security review

A second reviewer was given the code, without the author's conclusions, and asked to attack it. It found no way to run code and no leak of an API key, and reported the problems below. Each was reproduced with a script before it was fixed and checked again afterwards; the tests named here keep them fixed.

| Finding | Status | Kept fixed by |
|---|---|---|
| A record with the title of a well-known paper was merged into it | Fixed | `test_a_copied_title_alone_does_not_attach_a_record_to_a_known_paper` |
| A preprint could claim a published paper's DOI and inherit its standing | Fixed | `test_a_doi_stated_by_a_preprint_links_it_only_when_the_authors_agree` |
| The text cleaner could be fooled by nested markup and invisible characters, and it removed real text between `<` and `>` | Fixed | `test_comparison_signs_are_text_not_markup`, `test_markup_is_removed_however_it_is_wrapped`, `test_characters_nobody_can_see_are_removed` |
| A crafted DOI could change a request or a link | Fixed | `test_normalize_doi`, `test_a_doi_link_cannot_be_ended_from_inside_the_doi` |
| Text from a paper could add links, images or HTML to the Markdown report | Fixed | `test_text_from_records_and_models_adds_nothing_to_the_markdown_report` |
| A `.env` file could set a proxy or redirect an SDK | Fixed | `test_a_file_can_only_set_papertrails_own_variables` |
| A malformed citation list could stall the server for seconds | Fixed | `test_a_malformed_citation_list_cannot_stall_the_session` |
| A record could close a BibTeX field; some spreadsheet formulas got through | Fixed | `test_a_record_cannot_close_a_bibtex_field_or_add_one`, `test_csv_export_is_complete_and_safe_for_spreadsheets` |
| Oddly shaped answers from a source or an LLM could raise unexpected errors | Fixed | `test_unexpected_record_shapes_do_not_sink_the_search`, `test_an_answer_the_sdk_cannot_read_is_malformed_output_not_a_crash` |
| The MCP tools were both labelled read-only, and sessions could be started in parallel | Fixed | `test_the_server_says_which_tool_only_reads_and_which_spends_and_saves`, `test_only_one_research_session_runs_at_a_time` |
| Data files were readable by other accounts, and expired cache rows stayed on disk | Fixed for folders PaperTrail creates; an existing folder keeps its permissions | `test_saved_sessions_are_readable_by_their_owner_only`, `test_expired_entries_are_deleted_not_only_ignored` |
| A response could be of any size and take any time | Fixed | `test_reading_stops_at_the_size_limit_and_nothing_is_kept`, `test_a_server_that_never_finishes_is_given_up_on` |
| A planted session file could be served under another ID | Fixed | `test_a_session_file_must_hold_the_session_it_is_named_after` |
| A model that obeys text hidden in a paper can score that paper 100 and repeat its claims | **Open.** Reduced, not removed; described in [`SECURITY.md`](../SECURITY.md) | |
| A record that copies both the title and an author of a real paper is joined to it as a version | **Open.** Described in `SECURITY.md` | |

## Not covered

- Semantic Scholar against the live service.
- Windows. Development was on macOS and the automated checks ran on Linux. One Windows condition was simulated on macOS: with the output encoding Python uses there when output goes to a file or another program (cp1252), the command line used to stop at the end of a session without writing its files. That is fixed and tested, and a live search-only session now finishes under that encoding, printing `?` for the characters it lacks.
- Browsers other than Chrome.
- OpenAlex's allowance actually running out, and Anthropic's refusal fallback actually being used.
- A 50-paper session with an LLM on the final code. The last ones ran on earlier builds of the same day, and one or two runs cannot show how often an LLM call fails or is cut off at that size.
- Behaviour under sustained heavy use of the public API allowances.
- How much the written overview loses with a smaller model than the defaults.

## Reproducing

```bash
papertrail check      # one live call to each configured service
pytest -m live        # live integration tests
pytest                # mocked test suite
```
