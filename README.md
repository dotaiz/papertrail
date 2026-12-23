<div align="center">

<img src="src/papertrail/ui/static/favicon.svg" width="72" height="72" alt="">

# PaperTrail

**Follow the evidence. Discover the research.**

An open-source research assistant that runs on your own machine. Give it a topic and it finds the papers,<br/>
checks that they exist, ranks them against your question and writes a cited overview of the field.

[![CI](https://github.com/dotaiz/papertrail/actions/workflows/ci.yml/badge.svg)](https://github.com/dotaiz/papertrail/actions/workflows/ci.yml)
![Python 3.11 to 3.15](https://img.shields.io/badge/python-3.11%20to%203.15-3776ab)
![License: MIT](https://img.shields.io/badge/license-MIT-2f6fd0)
![Tested on macOS and Linux](https://img.shields.io/badge/tested%20on-macOS%20%7C%20Linux-2f6fd0)
[Quick start](#quick-start) ·
[How it works](docs/how-it-works.md) ·
[Web interface](docs/web-interface.md) ·
[Command line](docs/command-line.md) ·
[What a session costs](docs/models-and-cost.md) ·
[Limitations](docs/limitations.md)

</div>

![A PaperTrail session in the web interface: saved sessions on the left, and for the open session its counts, a "Where to start" list and the ranked papers](docs/images/web-ui.png)

PaperTrail is built to be trusted rather than impressive. Every paper comes from a real API response, every claim in the overview points at a paper in the list, and anything PaperTrail could not check is labelled as such.

## Who it is for, and why

PaperTrail is for people who read research for a living or are learning to: PhD students starting a literature review, researchers moving into a neighbouring field, and engineers or analysts who need to know what has actually been published on a question. You do not need to be a software engineer to use it. If you can paste a few commands into a terminal, you can run it.

General-purpose chatbots are quick at this and often wrong: they invent references and give no account of where they looked. PaperTrail is slower and narrower, but every paper is a real record from an academic database, every summary is tied to an abstract you can read, and every search tells you what it covered and what it missed.

## At a glance

| What you get | How |
|---|---|
| **Real papers only** | Titles, authors, venues, DOIs and citation counts are copied from OpenAlex, Crossref, arXiv and Europe PMC. The language model never writes bibliographic data. |
| **Checked citations** | Each DOI is looked up in Crossref or DataCite and the title, year and first author are compared. Retractions are flagged. |
| **Relevance you can read** | A score from 0 to 100 with a four-part breakdown and a written reason for every paper. |
| **Impact kept separate** | How well cited a paper and its venue are, shown beside the relevance score and never mixed into it. |
| **A cited overview** | Themes, year-by-year evolution, agreements, disagreements and possible gaps. Each statement cites papers from the list and is marked as reported, synthesized or inferred. |
| **An honest search record** | The queries used, what each source returned, how many candidates were assessed, and what the search could not cover. |
| **Yours to keep** | Sessions are saved on your machine and export as Markdown, CSV, JSON and BibTeX. |
| **Private by design** | It runs locally with no account and no telemetry. Search queries go to the academic databases. Your topic and the titles and abstracts found go to the LLM provider you choose, and to nobody else. |
| **Free to try** | Searching, de-duplication, verification and export need no API key. An OpenAI or Anthropic key adds summaries and the overview. |

By default a session looks at the **past two years** and returns **up to 50 papers**. PaperTrail asks you for both before it starts, and 50 is the most it returns.

## How a session works

```mermaid
flowchart LR
    T[Your topic<br/>and question] --> S[Search the<br/>academic databases]
    S --> R[Merge duplicates,<br/>score relevance]
    R --> V[Add impact signals,<br/>verify DOIs]
    V --> O[Summarise abstracts,<br/>write the overview]
    O --> X[Report<br/>and exports]
```

Each paper gets a relevance score from 0 to 100, made of four parts: topic (40), research question (30), method and domain (20) and scope (10). How well cited a paper and its venue are is shown separately as an impact level and never changes that score. Each DOI is checked against Crossref or DataCite, and retractions are flagged.

The ten steps, the scoring bands, the impact rules and the safeguards against invented content are in [How PaperTrail finds, scores and checks papers](docs/how-it-works.md).

## Quick start

### What you need

| You need | Why |
|---|---|
| **Python 3.11 or newer** | `python3 --version` shows what you have; [python.org](https://www.python.org/downloads/) has installers. |
| **Git** | To download the code. |
| **An internet connection** | The academic databases need no account and no key. |
| **An OpenAI or Anthropic API key** (optional) | For summaries and the written overview. It costs money per session; see [what a session costs](docs/models-and-cost.md). |

### Install and run

```bash
# 1. Download the code and install it into its own environment
git clone https://github.com/dotaiz/papertrail.git
cd papertrail
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e .

# 2. Add your key (skip this step to use search-only mode)
cp .env.example .env               # then open .env and add your OpenAI or Anthropic key
papertrail check                   # tests your setup with one small request per service

# 3. Start it
papertrail serve --open            # starts the web page and opens it in your browser
```

The page lives at http://127.0.0.1:8765. Leave the terminal open while you use it, and press Ctrl+C there to stop. To come back another day: `cd papertrail`, `source .venv/bin/activate`, `papertrail serve --open`.

Or stay in the terminal:

```bash
papertrail research "federated learning in medical imaging"
```

**No API key yet?** PaperTrail still works in **search-only mode**: it finds, de-duplicates, verifies and exports papers and estimates relevance from keyword overlap. It writes summaries and the literature overview only when an LLM key is configured.

> PaperTrail is installed from the folder you cloned. Do not run `pip install papertrail`: the package with that name on PyPI is an unrelated project.

## Examples

A free first look, with no key and in well under a minute:

```bash
papertrail research "solid-state electrolytes for sodium-ion batteries" --provider none --yes
```

A full session with a focused question:

```bash
papertrail research "retrieval-augmented generation for clinical question answering" \
    --question "How is hallucination measured and reduced?" --max-results 15 --yes
```

Reports are written to `./papertrail_output`. [`examples/sample-report.md`](examples/sample-report.md) is the complete report that second command produced on 22 December 2026, exactly as PaperTrail wrote it; [`examples/README.md`](examples/README.md) says how it was made and what "verified" covers. More workflows and every option are in [The command line](docs/command-line.md).

## Sources, models and cost

- **Academic sources:** OpenAlex, Crossref, arXiv and Europe PMC (which includes PubMed), all without a key, plus Semantic Scholar if you provide one. Official APIs only; no scraping. Details in [Academic sources](docs/sources.md).
- **LLM providers:** OpenAI (default `gpt-5.4-mini`) and Anthropic (default `claude-opus-5-5`), both tested live end to end. You can pick another model for a single session on the page or with `--model`.
- **Cost:** the academic databases are free; you pay your LLM provider for the tokens a session uses. Sessions measured on 22 December 2026 cost from about $0.02 (5 papers, `claude-haiku-5-5`) to about $1.70 (50 papers, `claude-opus-5-5`), and search-only mode costs nothing. The full table and what drives the cost are in [LLM providers and what a session costs](docs/models-and-cost.md).

## Before you rely on it

- **Abstracts only.** PaperTrail does not read full text. Summaries and the overview are an LLM's reading of abstracts, and nobody has checked them against the papers.
- **Read before you cite.** Open the paper and check that it says what you need it to say.
- **Not a systematic review.** A session covers at most 50 papers from up to five queries.
- **Relevance is not correctness, and impact is not quality.** Verification confirms that a record exists and matches, not that its findings are right.
- **Local and single-user.** The web server listens on your own computer only and has no login. Do not expose it to a network. Keys stay in your `.env` and are never sent to the browser.
- **Tested on macOS and Linux, in Chrome.** Windows and other browsers have not been tried.

The full list is in [Limitations, responsible use and roadmap](docs/limitations.md), and the threat model is in [`SECURITY.md`](SECURITY.md).

## Documentation

| Page | What is in it |
|---|---|
| [The web interface](docs/web-interface.md) | Starting a session, choosing the AI model, the progress view, the four result tabs, saved sessions. |
| [The command line](docs/command-line.md) | The commands, every option of `research`, five example workflows, the export formats. |
| [Configuration](docs/configuration.md) | The settings most people need and how `.env` is read. [`.env.example`](.env.example) documents every setting. |
| [How it works](docs/how-it-works.md) | The ten steps of a session, relevance scores, impact signals, and how PaperTrail avoids making things up. |
| [Academic sources](docs/sources.md) | What each source covers, which were tested live, and running without any source key. |
| [Models and cost](docs/models-and-cost.md) | Measured calls, tokens, time and cost for six sessions, and how to choose a model. |
| [Troubleshooting](docs/troubleshooting.md) | What common messages mean and what to do. |
| [MCP server](docs/mcp-server.md) | Using PaperTrail from an MCP-capable assistant (optional). |
| [Limitations, responsible use and roadmap](docs/limitations.md) | What it cannot do, academic integrity, and what is planned. |
| [Architecture](docs/architecture.md) | How the agent, the skills, the providers and the web server fit together, and the project structure. |
| [Decisions](docs/decisions.md) | The main design choices and the reasons for them. |
| [Validation](docs/validation.md) | What was tested against live services, what only with mocks, and what was not tested. |
| [`SECURITY.md`](SECURITY.md) | The threat model, what is sent where, and how to report a vulnerability. |
| [`examples/`](examples/README.md) | A complete report from a real session, and PaperTrail used from Python. |

## Development

```bash
pip install -e ".[dev,mcp]"
ruff check src tests && ruff format --check src tests && mypy
pytest                        # mocked APIs and a fake LLM; no network, no keys
pytest -m live                # live integration tests; needs network and, for the LLM test, a key
```

Passing the default tests shows that PaperTrail's own logic is correct; it does not show that a live service works. [`CONTRIBUTING.md`](CONTRIBUTING.md) covers setup, coding standards and how to add a source, an LLM provider or a skill. Contributions are welcome.

## License

[MIT](LICENSE)
