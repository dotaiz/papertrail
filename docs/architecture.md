# Architecture

PaperTrail is one agent that runs a fixed sequence of skills. The web interface, the command line and the optional MCP server are thin layers over the same `ResearchAgent.run()` call, so they cannot drift apart.

```mermaid
flowchart TD
    UI[Web interface] --> Agent
    CLI[Command line] --> Agent
    MCP[MCP server, optional] --> Agent

    subgraph Agent[Research agent]
        direction TB
        S1[Topic understanding] --> S2[Query generation] --> S3[Literature search]
        S3 --> S4[Duplicate detection] --> S5[Relevance scoring] --> S5b[Impact signals] --> S6[Citation verification]
        S6 --> S7[Summarization] --> S8[Synthesis and gap analysis] --> S9[Report and export]
    end

    S3 --> Academic[Academic providers: OpenAlex, Crossref, arXiv, Europe PMC, Semantic Scholar]
    S6 --> Registries[DOI registries: Crossref, DataCite, doi.org]
    S1 & S5 & S7 & S8 --> LLM[LLM interface: OpenAI or Anthropic]
    Academic & Registries --> HTTP[Shared HTTP client: allowlist, rate limits, retries, cache]
    S9 --> Store[(Local sessions and cache)]
```

## Design goals

1. **Traceable output.** Every paper and every statement can be followed back to an API response.
2. **Independent skills.** Each step has typed inputs and outputs and its own tests.
3. **Graceful degradation.** A failing source, a failing LLM call or a missing key reduces what the report contains and is written into the report; it does not crash the session.
4. **Small and local.** No database server, no build step for the page, no background services.

## Layers

| Layer | Package | Responsibility |
|---|---|---|
| Interfaces | `ui/`, `cli.py`, `tools/mcp_server.py` | Collect a `ResearchRequest`, show progress, present a `ResearchReport`. |
| Agent | `agent/research_agent.py` | Order the skills, pass data between them, collect limitations, save the session. |
| Skills | `skills/` | One task each (see below). |
| Providers | `providers/academic/`, `providers/llm/` | Talk to one external service and normalise its answers. |
| Core | `core/` | Configuration, HTTP client, cache, session store, private files, text safety, host allowlist, errors. |
| Models | `models/` | Pydantic models shared by everything above. |

Dependencies point downward only: skills do not know about the interfaces, and providers do not know about skills.

## The pipeline

`ResearchAgent.run(request, on_progress)` performs these stages and emits a `ProgressEvent` at each one.

| # | Stage | Skill | Uses LLM | Result |
|---|---|---|---|---|
| 1 | Understand the topic | `skills/topic.py` | yes (heuristic fallback) | `TopicAnalysis`: scope, key concepts, synonyms, candidate queries, relevant sources |
| 2 | Generate queries | `skills/queries.py` | no | Up to `MAX_SEARCH_QUERIES` cleaned, distinct queries; the user's own topic is always first |
| 3 | Search | `skills/search.py` | no | Raw `Paper` records from every usable source, plus a `ProviderRun` log per source |
| 3b | Older background works | agent + OpenAlex | no | A few highly cited works from before the window, marked `outside_window` |
| 4 | De-duplicate and filter | `skills/dedupe.py`, `skills/search.py` | no | One `Paper` per work, with merged identifiers, sources and versions |
| 5 | Score relevance | `skills/relevance.py` | yes (heuristic fallback) | A `RelevanceScore` on each candidate. The candidates assessed are the strongest keyword matches plus a reserved fifth for the most cited of the rest |
| 5b | Impact signals | `skills/impact.py` | no | An `ImpactSignals` on each candidate: citation percentile, venue citation rate, a level and its basis |
| 6 | Select | agent | no | The top papers above the minimum score that pass any impact or citation filter, at most `max_results` |
| 7 | Verify citations | `skills/verify.py` | no | A `Verification` on each selected paper |
| 8 | Summarise | `skills/summarize.py` | yes | A `PaperAnalysis` for each paper that has an abstract |
| 9 | Synthesise and find gaps | `skills/synthesis.py`, `skills/gaps.py` | yes | A `Synthesis` with cited, labelled statements |
| 10 | Report and save | `skills/report.py`, `skills/export.py`, `core/store.py` | no | `ResearchReport`, exports, saved session |

### Search

Each source runs its queries one after another (to respect its rate limit) while the sources run in parallel with each other. A source is skipped, with a recorded reason, when it is disabled, needs a key that is not set, or (for the subject-specific sources, arXiv and Europe PMC) the topic analysis judged the topic clearly outside what it covers. The model makes that call from a one-line description of each source's coverage, not from its name. OpenAlex, Crossref and Semantic Scholar index every field and are never skipped for this reason, and an explicit `--sources` overrides the analysis. If a source answers with a rate-limit response (after the HTTP client's own bounded retries), PaperTrail stops sending it queries for the rest of the session. Any other failure is recorded against that query and the next query is tried.

### De-duplication

There are two steps.

1. **The same record from several sources.** Records that share an identifier (DOI, arXiv ID including arXiv DOIs, PubMed ID, PMC ID or OpenAlex ID) are grouped with a union-find and merged into one record, with gaps filled from the others.
2. **Versions of one work**, typically a preprint and its published article. Two entries are joined when their titles match, or when a preprint record names the other's DOI as its published version, and in both cases only if the first author of one is among the authors of the other. A title never joins two records on its own, and titles too short to be distinctive ("Editorial") are not compared at all.

A joined entry shows the published record's own title, authors, venue and DOI. It lists both records under `versions` with the way each was matched, and it marks what it borrows from the other version: an abstract, when the published record has none, and an open-access link. The price of this caution is that one work can appear twice when its sources write the author names too differently to compare.

### Relevance scoring

To keep cost bounded, candidates are first ranked by a cheap keyword estimate and only the best are sent to the LLM (three times the number of papers requested, at least 30 and at most 100), in batches of ten. The model returns four sub-scores, a reason and matched concepts for each paper ID. Code clamps the sub-scores to 40/30/20/10, computes the total, assigns the band and records the evidence basis and confidence. A batch that fails, or a paper the model skipped, falls back to the keyword estimate and is labelled as such.

### Impact signals

Papers that OpenAlex returned in the search already carry its citation percentile, field-weighted citation impact and venue identifier. The rest of the scored pool is looked up by DOI in batches of 50 (for a preprint with no DOI, the arXiv DOI is derived and used as a lookup key only; it is never written to the paper). One further request per 50 distinct venues fetches their two-year mean citedness. Each impact record remembers the citation count it describes. When records of one work are merged and the citation count comes from a different, more cited version (a widely cited preprint, for instance), the percentile is not applied to that count; the count is judged as a plain number and the explanation says so. `assess_impact` then turns the numbers into a level and a one-sentence basis using the fixed rules documented in the module. Lookups cost a tenth of a search in OpenAlex's allowance, and a failed lookup leaves the affected papers at "no impact data" with a note in the report.

Because this runs on the whole scored pool before selection, a minimum-impact filter can fall back on lower-ranked candidates instead of simply shrinking the result; when such a filter is set the pool is enlarged to 100 candidates.

### Verification

| Situation | Check | Outcome |
|---|---|---|
| DOI found in Crossref (batch lookup) | Compare title, year and first author | `verified`, `partially-verified` (author differs) or `conflict` (title or year differs) |
| DOI not in Crossref | Look it up in DataCite and compare | as above |
| The DOI is a preprint's and is older than the record's year | The record describes the later published version | `partially-verified`, with a note |
| DOI in neither | Ask the doi.org handle service whether it is registered | `partially-verified` if registered, `conflict` if not |
| Record came from Crossref, or is an arXiv record with an arXiv ID | The record is the registry's own | `verified` |
| No DOI, found by two or more sources | Agreement between sources | `partially-verified` |
| No DOI, one source | Nothing to check against | `unverified` |
| Registry unreachable | Not checked | `unverified`, and the outage is listed in the report's limitations |

Retraction and correction notices found in Crossref are copied onto the paper. A paper whose DOI ends in `conflict` loses its impact level, because citation data was looked up under that DOI and may describe another work.

### Synthesis and gap analysis

The model receives a digest of each selected paper (ID, year, type, score, and the summary or an abstract excerpt) and returns structured sections. `CitationChecker` then converts `P`-IDs to reference numbers, drops unknown IDs, drops themes, reading-list entries and year entries that are left pointing at no retrieved paper, and relabels as *inferred* any statement that claimed to be *reported* but lost all its citations. What was removed or relabelled is noted in the report. A citation written inside a sentence stays where the model put it, renumbered; the report then lists after a statement only the papers its text does not already name. Gap analysis runs in parallel with synthesis; every gap and future direction is forced to *inferred*.

With no LLM, or fewer than two papers, the synthesis contains only counts by year and a note explaining why.

## Shared services

- **Configuration** (`core/config.py`): settings come from the process environment first and from `.env` second. Only PaperTrail's own variables are read from the file, nothing is exported to the process, and values are not interpolated.
- **HTTP client** (`core/http.py`): one `httpx.AsyncClient` for all academic traffic. Enforces the allowlist and HTTPS, a minimum interval per host, a timeout, up to three attempts with backoff, a cap on server-requested waits and no redirects. A body is read as a stream and abandoned past 30 MiB (counted after decompression), and each request has an overall time limit of four times the timeout. `get_parsed` takes the parser as an argument, so that only a response that parses is cached.
- **Cache** (`core/cache.py`): a single SQLite file under the data directory, with expiry. Used for API responses and LLM responses (keyed by provider, model, prompt and schema). Expired rows are deleted when the cache is opened and again every 200 writes. The random delimiter name in a prompt is left out of the key, so an identical request finds its earlier answer; a session that reuses answers says how many.
- **Session store** (`core/store.py`): one JSON file per session under `<data dir>/sessions`. A file is returned only if the ID inside it is the one requested.
- **Private files** (`core/files.py`): the data directory is created for the owner only (0700) and the cache and session files are written 0600. A directory that already exists is left as it is.
- **LLM interface** (`providers/llm/base.py`): `complete(system, user, schema)` returns a validated Pydantic object. Handles caching, a concurrency limit, call counting and a single retry for invalid output. Provider subclasses translate SDK errors into `LLMError` kinds; anything else raised while an answer is read counts as invalid output. A request may name another provider or model for one session; the agent then builds that client on demand (`ResearchAgent.llm_for`), only for a provider whose key is configured, and keeps the configured one as the default.

## Web interface

`ui/app.py` is a FastAPI application.

| Endpoint | Purpose |
|---|---|
| `GET /` and `/static/*` | The single page and its script and stylesheet |
| `GET /api/config` | Limits, defaults and which sources are usable. No secrets. |
| `POST /api/research` | Validate the request and start a session (one at a time). Returns a job ID. |
| `GET /api/research/{job_id}/events` | Server-sent events: real progress, then the final result |
| `GET /api/sessions`, `GET`/`DELETE /api/sessions/{id}` | Saved sessions |
| `GET /api/sessions/{id}/export?format=` | Markdown, CSV, JSON or BibTeX download |

Every request passes one guard first. The `Host` header must name this computer (`127.0.0.1`, `localhost` or `::1`), and a request whose `Origin` is not the page's own, or whose `Sec-Fetch-Site` header says it came from anywhere but the page itself, is refused with 403. A `POST` to the API must be declared as `application/json` (415 otherwise). The page has no login, so this is what keeps other websites in the same browser from using it. Binding to a network address with `--host` drops the `Host` check only. FastAPI's generated OpenAPI and documentation pages are switched off.

The page is plain HTML, CSS and JavaScript with no framework and no build step. A link of the form `/#session=<id>&tab=synthesis` reopens a saved session.

## Error handling

| Failure | What happens |
|---|---|
| Missing or inconsistent configuration | `ConfigError` with a message naming the variable; exit code 2 on the command line |
| A source times out, rate-limits or returns nonsense | Recorded on that source's `ProviderRun`; the session continues with the others |
| No source can be reached at all (usually no network) | The report says so first; the command line prints each source's error and exits with code 1; the page shows the same instead of "no papers met the filters" |
| The web port is already taken | `papertrail serve` says so and suggests another port instead of starting |
| OpenAlex's allowance is used up | Each OpenAlex step (search, background search, impact lookup) stops at its first refused request, so a session spends at most three requests finding out; a long `Retry-After` is never waited out. The other sources carry on, impact shows as unavailable, and the report suggests setting `OPENALEX_API_KEY` |
| Every source fails, or nothing is found | An empty report that says so |
| LLM key rejected | The session continues in search-only mode and says so |
| An LLM call fails, is refused, or is cut off | That step falls back or is omitted; the reason is listed under limitations |
| LLM output does not match the schema | One retry, then treated as a failed call |
| Unexpected error in the web server | A generic message to the page; details go to the server log only |

## Project structure

```
src/papertrail/
  agent/      the orchestrating research agent
  skills/     topic, queries, search, dedupe, relevance, impact, verify,
              summarize, synthesis, gaps, report, export
  providers/  academic/ (one module per source) and llm/ (OpenAI, Anthropic)
  core/       configuration, HTTP client, cache, session store, text safety, allowlist
  models/     typed data models (papers, requests, reports)
  ui/         local web server and static page
  tools/      optional MCP server
  cli.py      command-line interface
tests/        mocked-API and fake-LLM tests, plus live tests behind a marker
docs/         architecture, decisions, validation record
examples/     a real report and a Python usage example
```

The reasoning behind the main choices is in [`decisions.md`](decisions.md).
