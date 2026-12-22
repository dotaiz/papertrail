# PaperTrail

**Follow the evidence. Discover the research.**

PaperTrail is an open-source research assistant that runs on your own machine. Give it a topic and it searches trusted academic databases, removes duplicates, checks every DOI against a registry, scores each paper against your question with a visible rubric, summarises the abstracts, and writes a cited overview of the literature, organised by year.

It is built to be trusted rather than impressive: every paper comes from a real API response, every claim in the overview points at a paper in the list, and anything PaperTrail could not check is labelled as such.

![PaperTrail web interface showing ranked, verified papers for a research topic](docs/images/web-ui.png)

## Contents

- [What it does](#what-it-does)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Using the web interface](#using-the-web-interface)
- [Using the command line](#using-the-command-line)
- [How relevance scores work](#how-relevance-scores-work)
- [Impact signals: finding the well-regarded papers](#impact-signals-finding-the-well-regarded-papers)
- [How PaperTrail avoids making things up](#how-papertrail-avoids-making-things-up)
- [Academic sources](#academic-sources)
- [LLM providers](#llm-providers)
- [Exports](#exports)
- [Architecture](#architecture)
- [Optional: MCP server](#optional-mcp-server)
- [Development and testing](#development-and-testing)
- [Security](#security)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

## What it does

1. **Asks two questions first:** how far back to look (default: the past 2 years) and how many papers you want (up to 50).
2. **Understands the topic.** An LLM turns your topic into key concepts, synonyms, a scope statement and up to five search queries.
3. **Searches official academic APIs** in parallel: OpenAlex, Crossref, arXiv and Europe PMC (which includes PubMed), plus Semantic Scholar if you provide a key.
4. **Merges duplicates**, including a preprint and its published version, and keeps both records.
5. **Scores relevance from 0 to 100** against your topic and question, with a four-part breakdown and a written reason for each paper.
6. **Adds impact signals**: how well cited each paper and its venue are, shown beside the relevance score and never mixed into it, plus a short "Where to start" list of papers that are both a strong match and well regarded.
7. **Verifies citations.** DOIs are looked up in Crossref or DataCite and the title, year and authors are compared with the registry record. Retractions are flagged.
8. **Summarises each abstract**: what was studied, key findings, method and stated limitations.
9. **Writes a literature overview**: executive summary, themes, year-by-year evolution, methods, agreements and disagreements, limitations, possible research gaps and a reading order. Every statement cites papers from the list and is marked as reported, synthesized or inferred.
10. **Exports** the session as Markdown, CSV, JSON and BibTeX, and saves it locally so you can reopen it.

Results are grouped by publication year, newest first, and ranked by relevance within each year. A separate view lists the most relevant papers overall.

A complete report from a real session is in [`examples/sample-report.md`](examples/sample-report.md).

## Quick start

PaperTrail needs Python 3.11 or newer.

```bash
git clone <repository-url> papertrail
cd papertrail

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e .

cp .env.example .env               # then add your OpenAI or Anthropic key to .env
papertrail check                   # confirms your setup with one live call per service
papertrail serve                   # opens the web interface on http://127.0.0.1:8765
```

Or stay in the terminal:

```bash
papertrail research "federated learning in medical imaging"
```

No API key yet? PaperTrail still works in **search-only mode**: it finds, de-duplicates, verifies and exports papers and estimates relevance from keyword overlap. It writes summaries and the literature overview only when an LLM key is configured.

## Configuration

All configuration comes from environment variables, usually through a local `.env` file. [`.env.example`](.env.example) documents every setting. The ones most people need:

| Variable | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | auto | `openai`, `anthropic` or `none`. If empty, PaperTrail uses whichever key is present. |
| `OPENAI_API_KEY` | | Needed only when the provider is OpenAI. |
| `OPENAI_MODEL` | `gpt-5.4-mini` | Any OpenAI model that supports structured output through the Responses API. |
| `ANTHROPIC_API_KEY` | | Needed only when the provider is Anthropic. |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` | Any Claude model that supports structured output. |
| `MAX_SEARCH_RESULTS` | `50` | Largest number of papers per session. The hard limit is 50. |
| `DEFAULT_YEARS_BACK` | `2` | Search window when you do not choose one. In 2026 this means 2024 to 2026. |
| `MAX_LLM_CONCURRENCY` | `3` | LLM requests allowed at once. |
| `ACADEMIC_PROVIDERS` | all | Comma-separated list of sources to use. |
| `SEMANTIC_SCHOLAR_API_KEY` | | Turns on Semantic Scholar. |
| `OPENALEX_API_KEY` | | Optional; raises the OpenAlex daily allowance. |

Only the key for the selected provider is required. If you name a provider and its key is missing, PaperTrail stops with a clear message instead of guessing. Keys are read from the environment, are never written to logs, reports or exports, and are never sent to the browser.

## Using the web interface

```bash
papertrail serve            # http://127.0.0.1:8765
papertrail serve --port 9000
```

The page asks for your topic, an optional specific question, how far back to look and how many papers you want. Under **More filters** you can set exact years, a minimum relevance score, a minimum impact level or citation count, publication types, sources, preprint handling and open access only.

While a session runs you see real progress from each stage (searching, scoring, verifying, and so on). When it finishes, four tabs show:

- **Most relevant**: a short "Where to start" list, then every paper ranked overall, sortable by relevance, impact, year or citation count.
- **By year**: papers grouped by year, newest first.
- **Synthesis**: the literature overview, with bracketed citations that jump to the paper.
- **Search record**: the queries used, what each source returned, and the limitations of this particular search.

Each paper card shows the score, a reason for the match, its impact level, verification status, how much text was available, and links to the DOI, the publisher page and an open-access copy when one exists. Sessions are saved on your machine and listed at the bottom of the page.

The server listens on your own computer only (`127.0.0.1`) and has no login. Do not expose it to a network.

## Using the command line

```bash
# Interactive: asks how far back to look and how many papers you want
papertrail research "retrieval-augmented generation for clinical question answering"

# Everything on the command line, no prompts
papertrail research "graph neural networks for drug discovery" \
    --question "Which benchmarks are used?" \
    --years-back 3 --max-results 25 --exclude-preprints \
    --output-dir ./reports --format md,bib --yes

papertrail sessions                         # list saved sessions
papertrail export <session-id> --format csv # export a saved session again
papertrail check                            # test configuration and each service
papertrail research --help                  # every option
```

Useful options for `research`:

| Option | Meaning |
|---|---|
| `--years-back N` | Search the last N years. Asked interactively if omitted. |
| `--from-year`, `--to-year` | Exact publication years instead. |
| `-n`, `--max-results N` | Papers wanted, 1 to 50. Asked interactively if omitted. |
| `--min-relevance N` | Leave out papers scoring below N (default 40). |
| `--sources a,b` | Limit the search to some sources. |
| `--types a,b` | Limit to publication types such as `journal-article,preprint`. |
| `--exclude-preprints`, `--preprints-only` | Preprint handling. |
| `--open-access` | Only papers with an open-access copy. |
| `--min-impact LEVEL` | Keep only papers of at least `moderate`, `high` or `exceptional` impact. |
| `--min-citations N` | Keep only papers cited at least N times. |
| `--no-foundational` | Do not add older, highly cited works from before the year range. |
| `--no-cache` | Ignore cached API and LLM responses. |
| `-y`, `--yes` | Never prompt; use defaults for anything not given. |

Exports are written to `./papertrail_output` unless you pass `--output-dir`.

## How relevance scores work

Every paper is scored against your topic and question on a fixed rubric:

| Part | Points | What it asks |
|---|---:|---|
| Topic alignment | 40 | Is the paper about this topic? |
| Research-question alignment | 30 | Does it address the specific question? |
| Method and domain | 20 | Do its methods and field match what you are looking for? |
| Scope | 10 | Is it inside the population, setting or time frame you care about? |

| Total | Band |
|---|---|
| 90 to 100 | Highly relevant |
| 75 to 89 | Strong match |
| 60 to 74 | Moderately relevant |
| 40 to 59 | Indirectly relevant |
| below 40 | Low relevance (left out by default) |

The LLM proposes the four sub-scores and a reason. PaperTrail's own code clamps each sub-score to its maximum, adds them up and assigns the band, so the total is always consistent with the breakdown. Each score also records what it was based on (title only, or title and abstract) and a confidence level.

The score measures **relevance to your question**. It is not a judgement of quality, and it does not use citation counts or journal prestige. Those are reported separately as [impact signals](#impact-signals-finding-the-well-regarded-papers).

In search-only mode, or when an LLM call fails, the score is a keyword-overlap estimate. It is labelled `lexical-heuristic`, marked low confidence and capped at 75, because shared words alone cannot show that a paper is highly relevant.

## Impact signals: finding the well-regarded papers

Relevance tells you whether a paper is about your question. It does not tell you whether the field takes the paper seriously. For that, PaperTrail attaches a separate **impact level** to every paper, built from two kinds of data that OpenAlex publishes:

- **How the paper is cited**, compared with other papers of the same field, type and year (citation percentile and field-weighted citation impact).
- **How the venue is cited**: an impact-factor-style rate (average citations per paper over two years), and whether the venue is on the CWTS core list of international scientific sources.

| Level | What it takes |
|---|---|
| Exceptional | In the top 1% most cited for its field and year, with at least 10 citations |
| High | In the top 10% with at least 5 citations; or at least 50 citations where no percentile exists (preprints); or a venue averaging 7 or more citations per paper |
| Moderate | Cited above the median with at least 3 citations; or at least 10 citations where no percentile exists; or a venue averaging 2.5 or more, or on the CWTS core list |
| Limited impact so far | An older paper with few citations, or a venue with a low citation rate |
| Too early to tell | Published this year or last, with no citation or venue signal yet |
| No impact data | OpenAlex has no record to go on |

A paper gets the higher of its citation level and its venue level. Repositories such as arXiv are never counted as a venue, so a preprint is judged on its own citations. The level and the sentence explaining it are produced by fixed rules in code (`skills/impact.py`); no LLM is involved, and the underlying numbers are shown with every paper.

How to use it:

- **"Where to start"** lists up to five papers with relevance of 75 or more and high or exceptional impact.
- **Sort by impact** in the web page, or read the impact column in the Markdown and CSV exports.
- **Filter** with `--min-impact high` or `--min-citations 20` (also under *More filters*). Combine with `--exclude-preprints` for published work only.
- Impact only breaks ties in the ranking. Two papers with the same relevance score are ordered by impact; a more relevant paper always comes first.
- When there are more candidates than can be assessed, a fifth of the assessment places go to the most cited of them, so a well-known paper is not skipped just because its title uses different words. The relevance score it then gets is unaffected by its citations.

What it cannot do:

- **It is not a measure of correctness.** Heavily cited papers can be wrong, and retracted papers are often well cited.
- **It lags.** With the default two-year window most papers are too new to have citations, so the venue does most of the work and many preprints read "too early to tell". An impact filter will remove those, including good ones.
- **Venue rates are rough.** They differ between fields, and OpenAlex's venue records are imperfect, especially for conference proceedings.
- **Versions are merged.** When a preprint and its published version are found together, the citation count shown is that of the more cited version; if that is not the version the percentile describes, the level is based on the plain count and says so.
- **It depends on OpenAlex.** If OpenAlex is not among the sources, or its allowance is used up, impact is shown as unavailable rather than guessed.

## How PaperTrail avoids making things up

- **The LLM never writes bibliographic data.** Titles, authors, years, venues, DOIs, links and citation counts are copied from API responses. If a source did not supply a field, it is shown as unavailable.
- **Papers are referred to by ID.** The LLM sees papers as `P1`, `P2`, and so on. Any ID in its answer that is not in the retrieved list is removed, and a statement that loses all its citations is relabelled as inferred.
- **Evidence levels are explicit.** Each paper is marked *metadata only*, *abstract*, or *full text*. PaperTrail currently reads abstracts, never full text, and says so in every report.
- **Summaries stick to the abstract.** Papers with no abstract get no summary. Numbers in a summary that do not appear in the abstract are flagged for you to check.
- **Claims carry a label:** reported by the authors, synthesized across papers, or inferred by PaperTrail. Research gaps are always labelled as inferred hypotheses, because a search of a few dozen papers cannot prove that something has never been studied.
- **Verification is recorded per paper:** *verified*, *partially verified*, *unverified* or *conflict*, with the checks that were made.
- **Preprints and retractions are marked.** Preprints are never presented as peer reviewed. Retraction notices from Crossref, OpenAlex and Europe PMC are shown prominently.
- **Nothing is padded.** If fewer good papers exist than you asked for, you get fewer.
- **Every search states its limits**: which sources failed or were skipped, how many candidates were assessed, and what the search could not cover.

## Academic sources

PaperTrail uses official public APIs only. It does not scrape websites or work around access restrictions, and it refuses to contact any host that is not on its built-in allowlist.

| Source | Covers | Key needed | Status |
|---|---|---|---|
| [OpenAlex](https://openalex.org) | All fields; journals, conferences, preprints | No (optional key raises limits) | Tested live |
| [Crossref](https://www.crossref.org) | DOI registry for most published work | No | Tested live |
| [arXiv](https://arxiv.org) | Preprints in physics, maths, CS and related fields | No | Tested live |
| [Europe PMC](https://europepmc.org) | Life sciences and medicine, including PubMed | No | Tested live |
| [Semantic Scholar](https://www.semanticscholar.org) | All fields | **Yes** | Implemented from the API documentation; not yet tested live |
| [DataCite](https://datacite.org), [doi.org](https://doi.org) | DOI verification only | No | Tested live |

Semantic Scholar is skipped unless `SEMANTIC_SCHOLAR_API_KEY` is set, because keyless requests were consistently rate limited during development.

**Running with no source keys at all.** Only an LLM key is needed for the full experience; OpenAlex, Crossref, arXiv and Europe PMC all work without one. The one thing to know is that keyless OpenAlex requests draw on a small daily allowance shared by everyone on the same network address: enough for roughly a dozen full sessions a day (a 50-paper session was measured at 7% of it; repeats within 24 hours come from the local cache and cost nothing). When it runs out, PaperTrail keeps going with the other three sources, says so in the report, and shows impact as unavailable. A free OpenAlex key (`OPENALEX_API_KEY`) raises the allowance about tenfold.

PaperTrail spaces its requests to respect each service's published limits (for example one request every three seconds for arXiv), retries a bounded number of times, and caches responses locally for 24 hours.

## LLM providers

Both providers sit behind one small interface and return schema-validated structured output.

| Provider | Default model | Status |
|---|---|---|
| OpenAI | `gpt-5.4-mini` | Tested live end to end |
| Anthropic | `claude-opus-5-5` | Tested live end to end |

With Anthropic, PaperTrail asks the API to retry a declined request on a fallback model (Anthropic's server-side fallback beta). Set `ANTHROPIC_REFUSAL_FALLBACK=false` to turn that off.

A 12-paper session makes roughly 10 to 12 LLM calls and takes about a minute and a half; a 50-paper session makes about 25 calls and takes about three minutes. Most of the waiting is on the academic APIs, which PaperTrail queries slowly on purpose to respect their rate limits.

## Exports

| Format | Contents |
|---|---|
| Markdown | The full report: overview, ranked list, papers by year, synthesis, references, search record and limitations. |
| CSV | One row per paper with relevance scores, impact signals, verification and links; safe to open in a spreadsheet. |
| JSON | The complete session, including every field PaperTrail stored. |
| BibTeX | One entry per paper, built from retrieved metadata only. |

## Architecture

One agent runs a fixed sequence of small, independent skills. Each skill has typed inputs and outputs and can be tested on its own.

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
```

More detail is in [`docs/architecture.md`](docs/architecture.md), and the reasoning behind the main choices is in [`docs/decisions.md`](docs/decisions.md).

## Optional: MCP server

PaperTrail can act as a [Model Context Protocol](https://modelcontextprotocol.io) server so that MCP-capable assistants can search papers through it.

```bash
pip install -e ".[mcp]"
papertrail mcp          # stdio transport
```

It offers two read-only tools: `search_papers` (search and de-duplicate, no LLM) and `research_topic` (a full session, returned as a Markdown report; accepts an optional `min_impact`). PaperTrail itself does not connect to any external MCP server.

## Development and testing

```bash
pip install -e ".[dev,mcp]"

ruff check src tests          # lint
ruff format --check src tests # formatting
mypy                          # strict type-checking
pytest                        # tests with mocked APIs and a fake LLM; no network, no keys
pytest -m live                # live integration tests; needs network and, for the LLM test, a key
```

The default test run never touches the network. Academic APIs are replaced by a mock transport with synthetic records, and the LLM by a scripted fake. Passing these tests shows that PaperTrail's own logic is correct; it does not show that a live service works. Use `papertrail check` or `pytest -m live` for that.

What has been validated against live services is listed in [`docs/validation.md`](docs/validation.md).

## Security

- API keys come from environment variables only and are excluded from logs, reports, exports and browser responses.
- Outbound requests go only to an allowlist of official API hosts, over HTTPS, without following redirects.
- Titles, abstracts and metadata from external sources are treated as untrusted data. They are wrapped in randomly named delimiters before reaching the LLM, the LLM is told not to follow instructions inside them, and papers containing instruction-like text are flagged. Whatever the LLM returns, scores are clamped in code and citations are checked against the retrieved list.
- The web page renders external text as plain text and sets a strict Content Security Policy.
- The web server binds to `127.0.0.1` and has no authentication. It is meant for one person on one machine.

See [`SECURITY.md`](SECURITY.md) for the threat model and how to report a vulnerability.

## Limitations

- **Abstracts only.** PaperTrail does not read full text, so summaries and the overview reflect what abstracts say.
- **Not a systematic review.** At most 50 papers per session, from the sources above, using up to five queries. Coverage of books, non-English work and some fields is thinner.
- **Relevance scores are estimates** produced by an LLM (or by keyword overlap without one). Two runs can differ slightly.
- **Verification confirms that a record exists and matches**, not that the paper's findings are correct.
- **Research gaps are hypotheses** drawn from a small sample.
- **Citation counts** come from one source per paper and differ between sources.
- **Impact levels** rest on citation and venue data, which lag behind publication and say nothing about correctness.
- **Older background works** are found through OpenAlex only, by citation count.
- **Semantic Scholar** has not been tested against the live service yet.
- **One session at a time** in the web interface.

Always check the original publication before citing it.

## Roadmap

- Read open-access full text where licences allow, with section-level evidence.
- Citation-graph exploration (what a paper cites and what cites it).
- More sources: CORE, DBLP, PubMed E-utilities directly, Unpaywall for open-access links.
- Live validation of the Semantic Scholar integration.
- RIS and CSL-JSON exports; Zotero integration.
- Follow-up questions about a saved session.
- Optional general web search, clearly separated from academic sources.

## Contributing

Contributions are welcome. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for setup, coding standards and how to add a new source or skill.

## License

[MIT](LICENSE)
