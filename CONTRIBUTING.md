# Contributing to PaperTrail

Thanks for wanting to help. This page covers setup, the standards a change has to meet, and how to add a source or a skill.

## Setup

PaperTrail needs Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,mcp]"
cp .env.example .env        # optional; only needed for live runs
```

## Before you open a pull request

Run all four. CI runs the same commands on Python 3.11, 3.12 and 3.13.

```bash
ruff check src tests
ruff format --check src tests     # run "ruff format src tests" to fix
mypy
pytest
```

## Standards

- **Types everywhere.** `mypy` runs in strict mode. Data that crosses a module boundary is a Pydantic model.
- **Small modules with one job.** A skill is a function with typed inputs and outputs that can be tested without the rest of the pipeline.
- **No secrets in code, tests, logs or fixtures.** Configuration comes from environment variables. If you add a setting, add it to `OWN_VARIABLES` in `core/config.py` and document it in `.env.example` and the README; a test fails when the first two disagree.
- **Tests use synthetic data.** Do not paste real API responses, real abstracts or personal data into the repository. Build records with the helpers in `tests/conftest.py`.
- **Default tests never touch the network.** Use `make_http` (a mock transport) for academic APIs and `FakeLLM` for the model. Tests that call real services are marked `@pytest.mark.live` and run only with `pytest -m live`.
- **Say what was really tested.** A mocked test shows that our code handles a response shape; it does not show that the service works. If you add an integration you could not run against the live service, say so in the README table and in `docs/validation.md`.

## The rules that keep PaperTrail honest

These are the project's reason for existing. A change that weakens one needs a very good argument.

1. **The LLM never produces bibliographic data.** Titles, authors, years, venues, DOIs, URLs and citation counts come from provider responses only.
2. **The LLM refers to papers by ID** (`P1`, `P2`), and every ID it returns is checked against the retrieved set.
3. **Scores are assembled in code.** The model proposes sub-scores; code clamps them, totals them and assigns the band.
4. **External text is untrusted.** Anything from a provider goes through `wrap_untrusted` before it reaches a prompt, is rendered as plain text in the browser, and passes through the escaper of the format it is written to (`_md` for Markdown, `_csv_safe` for CSV, `bibtex_escape` for BibTeX). Text written by the LLM is treated the same way.
5. **Missing is shown as missing.** Never fill a gap with a guess, and never pad results.
6. **Outbound requests go only to allowlisted hosts** (`core/trust.py`).

## Adding an academic source

1. Confirm the service has an official public API whose terms allow this use. PaperTrail does not scrape.
2. Add the API host to `TRUSTED_HOSTS` in `src/papertrail/core/trust.py` and a polite request interval to `MIN_INTERVAL` in `src/papertrail/core/http.py`.
3. Create `src/papertrail/providers/academic/<name>.py` with a subclass of `AcademicProvider`. Implement `_fetch_page`, and a pure `parse_*` function that turns one API record into a `Paper` or returns `None`. Fetch with `self.http.get_json`, or with `get_parsed` and your own parser for another format, so that the size and time limits apply and only a readable response is cached. Send credentials in headers, never in the URL.
4. Register the class in `providers/academic/__init__.py` and add the name to `ALL_PROVIDERS` in `core/config.py`.
5. Add tests in `tests/test_providers_academic.py`: normalisation, request parameters, pagination, malformed payloads, missing fields.
6. Add a parametrised case to `tests/test_live.py`, run it, and record the result in `docs/validation.md`.

## Adding an LLM provider

Subclass `LLMProvider` in `src/papertrail/providers/llm/`, implement `_complete` so that it returns an instance of the requested Pydantic schema, and map the SDK's errors to `LLMError` kinds (`auth`, `rate_limited`, `timeout`, `network`, `refusal`, `truncated`, `invalid_output`, `api`). Register it in `build_llm` and `core/config.py`. Test it with a stubbed SDK client, as `tests/test_llm_providers.py` does.

## Adding a skill

Put it in `src/papertrail/skills/`, give it typed inputs and outputs, make it work (or degrade clearly) without an LLM, and call it from `ResearchAgent.run`. If it produces text for the report, decide how each statement is grounded and labelled before writing the prompt.

## Commits and pull requests

- Keep a pull request to one topic and explain what changed and why.
- Include tests for new behaviour and for the bug you fixed.
- Update the README and docs when behaviour, configuration or limitations change.

## Reporting problems

Use the issue tracker for bugs and ideas. For anything security-related, follow [`SECURITY.md`](SECURITY.md) instead of opening a public issue.
