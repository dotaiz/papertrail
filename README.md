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
[What it does](#what-it-does) ·
[Web interface](#using-the-web-interface) ·
[Command line](#using-the-command-line) ·
[What a session costs](#llm-providers-and-what-a-session-costs) ·
[Limitations](#limitations)

</div>

![A PaperTrail session in the web interface: saved sessions on the left, and for the open session its counts, a "Where to start" list and the ranked papers](docs/images/web-ui.png)

PaperTrail is built to be trusted rather than impressive. Every paper comes from a real API response, every claim in the overview points at a paper in the list, and anything PaperTrail could not check is labelled as such.

## Contents

**Start here:** [Who it is for, and why](#who-it-is-for-and-why) · [At a glance](#at-a-glance) · [What it does](#what-it-does) · [Quick start](#quick-start) · [Example workflows](#example-workflows) · [Example output](#example-output)

**Using it:** [Web interface](#using-the-web-interface) · [Command line](#using-the-command-line) · [Configuration](#configuration) · [Exports](#exports) · [Troubleshooting](#troubleshooting)

**How it works:** [Relevance scores](#how-relevance-scores-work) · [Impact signals](#impact-signals-finding-the-well-regarded-papers) · [How it avoids making things up](#how-papertrail-avoids-making-things-up) · [Academic sources](#academic-sources) · [LLM providers and cost](#llm-providers-and-what-a-session-costs) · [Architecture](#architecture) · [MCP server](#optional-mcp-server)

**Before you rely on it:** [Security](#security) · [Academic integrity](#academic-integrity-and-responsible-use) · [Limitations](#limitations)

**The project:** [Development and testing](#development-and-testing) · [Documentation](#documentation) · [Roadmap](#roadmap) · [Contributing](#contributing) · [License](#license)

## Who it is for, and why

PaperTrail is for people who read research for a living or are learning to: PhD students starting a literature review, researchers moving into a neighbouring field, and engineers or analysts who need to know what has actually been published on a question.

General-purpose chatbots are quick at this and often wrong. They invent references, blur what a paper found with what they guess it found, and give no account of where they looked. PaperTrail makes the opposite trade. It is slower and narrower, but every paper is a real record from an academic database, every summary is tied to an abstract you can read, and every search tells you what it covered and what it missed.

You do not need to be a software engineer to use it. If you can paste a few commands into a terminal, you can run it.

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

## What it does

```mermaid
flowchart LR
    T[Your topic<br/>and question] --> S[Search the<br/>academic databases]
    S --> R[Merge duplicates,<br/>score relevance]
    R --> V[Add impact signals,<br/>verify DOIs]
    V --> O[Summarise abstracts,<br/>write the overview]
    O --> X[Report<br/>and exports]
```

1. **Asks two questions first:** how far back to look (default: the past 2 years) and how many papers you want (up to 50).
2. **Understands the topic.** An LLM turns your topic into key concepts, synonyms, a scope statement and up to five search queries.
3. **Searches official academic APIs** in parallel: OpenAlex, Crossref, arXiv and Europe PMC (which includes PubMed), plus Semantic Scholar if you provide a key.
4. **Merges duplicates.** Records that share a DOI or another identifier become one entry. A preprint and its published version are joined when the title and an author agree, and both are listed.
5. **Scores relevance from 0 to 100** against your topic and question, with a four-part breakdown and a written reason for each paper.
6. **Adds impact signals**: how well cited each paper and its venue are, shown beside the relevance score and never mixed into it, plus a short "Where to start" list of papers that are both a strong match and well regarded.
7. **Verifies citations.** DOIs are looked up in Crossref or DataCite and the title, year and first author are compared with the registry record. Retractions are flagged.
8. **Summarises each abstract**: what was studied, key findings, method and stated limitations.
9. **Writes a literature overview**: executive summary, themes, year-by-year evolution, methods, agreements and disagreements, limitations, possible research gaps and a reading order. Every statement cites papers from the list and is marked as reported, synthesized or inferred.
10. **Exports** the session as Markdown, CSV, JSON and BibTeX, and saves it locally so you can reopen it.

Results are grouped by publication year, newest first, and ranked by relevance within each year. A separate view lists the most relevant papers overall.

## Quick start

### What you need

| You need | Why |
|---|---|
| **Python 3.11 or newer** | `python3 --version` shows what you have; [python.org](https://www.python.org/downloads/) has installers. |
| **Git** | To download the code. |
| **An internet connection** | The academic databases need no account and no key. |
| **An OpenAI or Anthropic API key** (optional) | For summaries and the written overview. It costs money per session; see [what a session costs](#llm-providers-and-what-a-session-costs). |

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

## Example workflows

**Starting a literature review.** Ask a focused question, keep the default two years, and read the overview first.

```bash
papertrail research "retrieval-augmented generation for clinical question answering" \
    --question "How is hallucination measured and reduced?" --max-results 15 --yes
```

Open the Markdown report in `./papertrail_output`, start with "Where to start" and the recommended reading order, then use the search record to describe how you searched.

**Finding the well-regarded work in a field you do not know.** Look further back and keep only published papers with high impact.

```bash
papertrail research "graph neural networks for drug discovery" \
    --years-back 5 --max-results 20 --min-impact high --exclude-preprints --yes
```

An impact filter always assesses 100 candidates, so with an AI model this costs about as much as a 50-paper session (roughly $1 on `claude-opus-5-5` when measured).

**A free first look.** Search-only mode needs no key and takes well under a minute. Use it to see whether a topic has enough recent work to be worth a full session.

```bash
papertrail research "solid-state electrolytes for sodium-ion batteries" --provider none --yes
```

**A cheaper full session.** The model decides most of the cost. Pick a smaller one for a single session, on the page or on the command line.

```bash
papertrail research "wearable sensors for early detection of atrial fibrillation" \
    --max-results 5 --provider anthropic --model claude-haiku-5-5 --yes
```

**Only the reference list.** Choose the export formats and where they go.

```bash
papertrail research "federated learning in medical imaging" --format md,bib --output-dir ./reports --yes
```

## Example output

**Verified, from a real session.** [`examples/sample-report.md`](examples/sample-report.md) is a complete report exactly as PaperTrail wrote it on 22 December 2026 for the first command above: 315 records retrieved, 237 unique works, 70 assessed, 15 selected. Its first rows:

| # | Relevance | Impact | Year | Title | Verification |
|---|---:|---|---|---|---|
| [1] | 99/100 | Too early to tell | 2026 | Mitigating Hallucinations in Medical Question Answering on ESC Cardiology Guidelines: Evaluation and Retrieval Optimization | verified |
| [2] | 96/100 | High impact | 2026 | Improving Reliability and Explainability of Medical Question Answering Through Atomic Fact-Checking in Retrieval-Augmented Large Language Models: Creation and Validation Study | verified |
| [3] | 95/100 | Moderate impact | 2026 | Authentic Sources, Potentially Unsafe Conclusions: Evidence Traceability Does Not Ensure Clinical Reliability in Retrieval-Augmented Generation for Perioperative IBD | verified |
| [8] | 87/100 | Exceptional impact | 2024 | Benchmarking Retrieval-Augmented Generation for Medicine | verified |

What "verified" covers: the bibliographic data is what the academic APIs returned, and each DOI was checked against a registry during the run. The summaries, the reasons and the overview were written by a language model from abstracts only, and nobody has checked them against the full papers. [`examples/README.md`](examples/README.md) says exactly how the file was produced. The screenshots of results on this page show that same session.

## Using the web interface

```bash
papertrail serve            # http://127.0.0.1:8765
papertrail serve --open     # the same, and opens the page in your browser
papertrail serve --port 9000
```

<table>
  <tr>
    <td width="50%"><img src="docs/images/web-ui-start.png" alt="The form for a new session: topic, question, scope of the search and the AI model"></td>
    <td width="50%"><img src="docs/images/web-ui-paper.png" alt="One paper opened: score, badges, the reason it matches, summary, key findings and score breakdown"></td>
  </tr>
  <tr>
    <td align="center"><sub>Starting a session</sub></td>
    <td align="center"><sub>One paper, opened</sub></td>
  </tr>
</table>

**Starting a session.** The page asks for your topic, an optional specific question, how far back to look and how many papers you want. Under **More filters** you can set exact years, a minimum relevance score, a minimum impact level or citation count, publication types, sources, preprint handling and open access only.

**AI model for this session** sits beside the scope of the search, because together they decide what a session costs:

- **Provider** offers Anthropic and OpenAI. One whose key is not configured is greyed out, and a small label says for each whether its key was found. The page only learns *whether* a key is set, never the key; keys are added in `.env`, not on the page.
- **Model** lists the models PaperTrail was tested with, each with what was checked and roughly what a session cost. **Another model…** lets you type any name your key can use. A name the provider does not know stops the session at once with a message, before anything is searched.
- **None: search only** runs a session without any AI, free, even when a key is configured.

The choice applies to the session you start and is remembered by your browser. What `.env` configures stays the default.

**While it runs.** The form gives way to the session's progress: the stages light up one by one (understand, search, merge, score, verify and so on), with a clock and every step so far. A stage a session does not need, such as the summaries in search-only mode, is shown struck through.

**The results.** The header gives five counts for the session (papers, highly relevant, verified, high impact, open access) and the four export buttons. Below it, four tabs:

- **Most relevant**: a short "Where to start" list, then every paper ranked overall, sortable by relevance, impact, year or citation count.
- **By year**: papers grouped by year, newest first.
- **Synthesis**: the literature overview, with bracketed citations that jump to the paper.
- **Search record**: the queries used, what each source returned, how the records narrowed down to the papers shown, and the limitations of this particular search.

Each paper shows its score in a ring, coloured labels for what matters at a glance (verified, preprint, high impact, open access, retracted), the reason it matches, and links to the DOI, the publisher page and an open-access copy when one exists. Opening it shows the summary, key findings, method, limitations and the score breakdown.

![The Synthesis tab: an executive summary in which every sentence carries numbered citations that jump to the paper](docs/images/web-ui-synthesis.png)

**Saved sessions** are kept on your machine and listed in the sidebar. **New research** brings the form back.

The server listens on your own computer only (`127.0.0.1`) and has no login. It refuses requests that come from other websites open in your browser. Do not expose it to a network.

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

Options for `research`:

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
| `--provider NAME` | Use `openai`, `anthropic` or `none` (search only) for this session instead of the configured provider. Its key must be set. |
| `--model NAME` | Use this model for this session, for example `--model claude-haiku-5-5`. |
| `-y`, `--yes` | Never prompt; use defaults for anything not given. |

Exports are written to `./papertrail_output` unless you pass `--output-dir`.

## Configuration

All configuration comes from environment variables, usually through a local `.env` file. [`.env.example`](.env.example) documents every setting. The ones most people need:

| Variable | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | auto | `openai`, `anthropic` or `none`. If empty, PaperTrail uses whichever key is present. |
| `OPENAI_API_KEY` | | Needed only when the provider is OpenAI. |
| `OPENAI_MODEL` | `gpt-5.4-mini` | Your default OpenAI model: any that supports structured output through the Responses API. Another can be chosen for one session. |
| `ANTHROPIC_API_KEY` | | Needed only when the provider is Anthropic. |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` | Your default Claude model: any that supports structured output. Another can be chosen for one session. |
| `MAX_SEARCH_RESULTS` | `50` | Largest number of papers per session. The hard limit is 50. |
| `DEFAULT_YEARS_BACK` | `2` | Search window when you do not choose one. In 2026 this means 2024 to 2026. |
| `MAX_LLM_CONCURRENCY` | `3` | LLM requests allowed at once. |
| `ACADEMIC_PROVIDERS` | all | Comma-separated list of sources to use. |
| `SEMANTIC_SCHOLAR_API_KEY` | | Turns on Semantic Scholar. |
| `OPENALEX_API_KEY` | | Optional; raises the OpenAlex daily allowance. |

Only the key for the selected provider is required. If you name a provider and its key is missing, PaperTrail stops with a clear message instead of guessing. Keys are read from the environment, are never written to logs, reports or exports, and are never sent to the browser.

A `.env` file can set the variables listed in `.env.example` and nothing else. Other variables in it, such as a proxy address, are ignored with a warning that names them, so a `.env` that came with a folder you downloaded cannot redirect your traffic. Set those in your shell instead. A variable set in your shell wins over the same one in `.env`.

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

- **"Where to start"** lists up to five papers that the LLM scored 75 or more for relevance and that have high or exceptional impact. It is left out in search-only mode, where relevance is only a keyword estimate.
- **Sort by impact** in the web page, or read the impact column in the Markdown and CSV exports.
- **Filter** with `--min-impact high` or `--min-citations 20` (also under *More filters*). Combine with `--exclude-preprints` for published work only.
- Impact only breaks ties in the ranking. Two papers with the same relevance score are ordered by impact; a more relevant paper always comes first.
- When there are more candidates than can be assessed, a fifth of the assessment places go to the most cited of them, so a well-known paper is not skipped just because its title uses different words. The relevance score it then gets is unaffected by its citations.

What it cannot do:

- **It is not a measure of correctness.** Heavily cited papers can be wrong, and retracted papers are often well cited.
- **It lags.** With the default two-year window most papers are too new to have citations, so the venue does most of the work and many preprints read "too early to tell". An impact filter will remove those, including good ones.
- **Venue rates are rough.** They differ between fields, and OpenAlex's venue records are imperfect, especially for conference proceedings.
- **Versions share one entry.** When a preprint and its published version are joined, the citation count shown is that of the more cited version; if that is not the version the percentile describes, the level is based on the plain count and says so.
- **It is withheld when the DOI does not check out.** Citation data is looked up by DOI. If verification finds that the registry describes a different work under a paper's DOI, no impact level is shown for that paper.
- **It depends on OpenAlex.** Without OpenAlex (not among the sources, or its allowance used up) there is no percentile and no venue data. The level then rests only on the plain citation count another source reported, the explanation says so, and a paper with no count shows "no impact data".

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

PaperTrail uses official public APIs only. It does not scrape websites or work around access restrictions, and its requests for papers go only to the official API hosts on a built-in allowlist.

| Source | Covers | Key needed | Status |
|---|---|---|---|
| [OpenAlex](https://openalex.org) | All fields; journals, conferences, preprints | No (optional key raises limits) | Tested live |
| [Crossref](https://www.crossref.org) | DOI registry for most published work | No | Tested live |
| [arXiv](https://arxiv.org) | Preprints in physics, maths, CS and related fields | No | Tested live |
| [Europe PMC](https://europepmc.org) | Life sciences and medicine, including PubMed | No | Tested live |
| [Semantic Scholar](https://www.semanticscholar.org) | All fields | **Yes** | Implemented from the API documentation; not yet tested live |
| [DataCite](https://datacite.org), [doi.org](https://doi.org) | DOI verification only | No | Tested live |

Semantic Scholar is skipped unless `SEMANTIC_SCHOLAR_API_KEY` is set, because keyless requests were consistently rate limited during development. Google Scholar is not a source: it offers no public API, and PaperTrail does not scrape.

OpenAlex and Crossref are searched for every topic. arXiv and Europe PMC cover particular fields, so with an LLM configured PaperTrail leaves one out when the topic is clearly outside what it indexes (a purely clinical question on arXiv, a software question on Europe PMC). The search record says when that happened, and `--sources` lets you choose the sources yourself.

**Running with no source keys at all.** Only an LLM key is needed for the full experience; OpenAlex, Crossref, arXiv and Europe PMC all work without one. The one thing to know is that keyless OpenAlex requests draw on a small daily allowance shared by everyone on the same network address: enough for roughly a dozen full sessions a day (a 50-paper session was measured at 7% of it; repeats within 24 hours come from the local cache and cost nothing). When it runs out, PaperTrail keeps going with the other three sources, says so in the report, and bases impact on plain citation counts where another source supplies one. A free OpenAlex key (`OPENALEX_API_KEY`) raises the allowance about tenfold.

PaperTrail spaces its requests to respect each service's published limits (for example one request every three seconds for arXiv), retries a bounded number of times, and caches responses locally for 24 hours.

## LLM providers and what a session costs

Both providers sit behind one small interface and return schema-validated structured output.

| Provider | Default model | Status |
|---|---|---|
| OpenAI | `gpt-5.4-mini` | Tested live end to end |
| Anthropic | `claude-opus-5-5` | Tested live end to end |

The academic databases are free. The LLM is the only part that costs money: you pay your provider for the tokens a session uses. PaperTrail does not turn tokens into money, because prices change, but it shows the calls and tokens of every session in the search record. These sessions were measured on 22 December 2026, and the last column applies that day's list prices:

| Session | Model | LLM calls | Tokens in / out | Time | Approx. cost |
|---|---|---:|---:|---:|---:|
| 50 papers, 2 years (the defaults) | `claude-opus-5-5` | 25 | 181,000 / 49,000 | 5 min | $1.70 |
| 15 papers (the [sample report](examples/sample-report.md)) | `claude-opus-5-5` | 13 | 89,000 / 25,000 | 3 min | $0.86 |
| 10 papers with `--min-impact high` | `claude-opus-5-5` | 17 | 104,000 / 30,000 | 4 min | $1.02 |
| 50 asked for, 35 found | `gpt-5.4-mini` | 22 | 79,000 / 25,000 | 3 min | $0.17 |
| 8 papers | `gpt-5.4-mini` | 11 | 29,000 / 10,000 | 1 min | $0.07 |
| 5 papers | `claude-haiku-5-5` | 10 | 50,000 / 21,000 | 1 min | $0.02 |

List prices used, per million tokens in and out: `claude-opus-5-5` $4 and $20, `gpt-5.4-mini` $0.75 and $4.50, `claude-haiku-5-5` $0.10 and $0.50. Check your provider's price page for today's figures.

Things worth knowing before you choose:

- **Cost follows the number of candidates assessed, not the number of papers you ask for.** From your year range PaperTrail assesses about three and a half candidates for each paper wanted, never fewer than 36 (when that many were found) and never more than 100, and it adds up to 16 older works. In the sessions above that came to 52 candidates for 5 or 8 papers, 70 for 15 and 112 to 116 for 50, so a 5-paper session is not ten times cheaper than a 50-paper one. An impact or citation filter always assesses the full 100, which is why the filtered 10-paper session above cost more than the 15-paper one.
- **To change the model** for one session, pick it on the web page or pass `--model` (and `--provider`) on the command line. To change your default, set `ANTHROPIC_MODEL` or `OPENAI_MODEL` in `.env`. Any model with structured output should work, and `papertrail check --model NAME` tells you with one small request whether your key can use it. On 22 December 2026 the check passed with `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-sonnet-5-5` and `claude-haiku-5-5`; of these only `claude-haiku-5-5` has also run a full session. A smaller model costs far less; how much the written overview loses with one has not been measured.
- **Repeating a session is free for a day.** Answers are cached locally with the search results. Running the same request again within the cache lifetime (24 hours by default) asks the LLM nothing, and the report says how many answers were reused. `--no-cache` turns this off.
- **Search-only mode costs nothing.** A 50-paper search-only session took 23 seconds.

With Anthropic, PaperTrail asks the API to retry a declined request on a fallback model (Anthropic's server-side fallback beta). Set `ANTHROPIC_REFUSAL_FALLBACK=false` to turn that off.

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

Project structure:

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

More detail is in [`docs/architecture.md`](docs/architecture.md), and the reasoning behind the main choices is in [`docs/decisions.md`](docs/decisions.md).

## Optional: MCP server

PaperTrail can act as a [Model Context Protocol](https://modelcontextprotocol.io) server so that MCP-capable assistants can search papers through it.

```bash
pip install -e ".[mcp]"
papertrail mcp          # stdio transport
```

It offers two tools:

- `search_papers` searches and de-duplicates. It uses no LLM and changes nothing, and is labelled read-only.
- `research_topic` runs a full session and returns the Markdown report (it accepts an optional `min_impact`). It spends LLM credit when a key is configured and saves the session on your computer, so it is labelled as not read-only and your assistant may ask before running it. One session runs at a time.

Everything the tools return is text from external sources. The server tells the assistant to treat it as data, not as instructions. PaperTrail itself does not connect to any external MCP server.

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

## Troubleshooting

`papertrail check` is the quickest way to see what is and is not working. Add `-v` before any command (`papertrail -v research ...`) for more detail.

| What you see | What to do |
|---|---|
| `pip install -e .` fails with "requires a different Python" | Your Python is older than 3.11. Install a newer one, then create the environment with it, for example `python3.12 -m venv .venv`. |
| `papertrail: command not found` | The virtual environment is not active. In the project folder run `source .venv/bin/activate` (Windows: `.venv\Scripts\activate`). |
| `LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is not set` | Add the key to `.env`, or leave `LLM_PROVIDER` empty so PaperTrail uses whichever key it finds. |
| `... rejected the API key` | The key in `.env` is mistyped, expired or revoked. `papertrail check` tests it. If this happens mid-session, PaperTrail finishes in search-only mode and says so. |
| `model '...' was not found` | The provider does not know that model name, or your key cannot use it. Nothing was searched and nothing was charged. Pick another model on the page or with `--model`, or change `OPENAI_MODEL` or `ANTHROPIC_MODEL` in `.env`. `papertrail check --model NAME` tests a name. |
| `... API error (HTTP 400)` | The LLM provider refused the request. Its explanation is in the terminal where PaperTrail is running, on a line that starts with `WARNING`. The usual cause is a model that your account cannot use with its current settings. |
| `Port 8765 is already in use` | PaperTrail is probably still running in another terminal. Use that one, or start a second on another port: `papertrail serve --port 8766`. |
| "No papers were found, because the academic sources could not be reached" | Check your internet connection. Behind a company proxy, set the usual `HTTPS_PROXY` variable in your shell before starting PaperTrail (`.env` only holds PaperTrail's own settings). |
| Few or no papers | Widen the year range, lower the minimum relevance, or reword the topic. Without an LLM key, relevance is a keyword match, so the wording of the topic matters much more. |
| "rate limit" beside a source in the search record | PaperTrail carried on without that source. Try again later; for OpenAlex, a free `OPENALEX_API_KEY` raises the limit. |
| A session takes several minutes | That is normal for 50 papers. The page shows which stage it is on. |
| `?` in place of some characters in the terminal | Your terminal cannot show those characters. The exported files are complete: they are always written as UTF-8. |
| Accented letters look wrong when the CSV is opened in Excel | The file is UTF-8 and Excel has guessed another encoding. In Excel use **Data > From Text/CSV** and choose UTF-8, or open the file in LibreOffice or Google Sheets. |
| The first run after an update behaves oddly | Run `pip install -e .` again in the project folder, restart `papertrail serve`, and reload the page in your browser (Ctrl+Shift+R, or Cmd+Shift+R on a Mac). |

## Security

- API keys come from environment variables only and are excluded from logs, reports, exports and browser responses. The web page is told whether a key is configured, never the key, and has no field for entering one.
- A `.env` file can set PaperTrail's own settings and nothing else. It cannot set a proxy, a certificate file or the address a key is sent to.
- Requests for papers go only to an allowlist of official API hosts, over HTTPS, without following redirects, with a limit on how large a response may be and how long it may take. LLM requests go through the official OpenAI and Anthropic SDKs.
- Titles, abstracts and metadata from external sources are treated as untrusted data. They are wrapped in randomly named delimiters before reaching the LLM, the LLM is told not to follow instructions inside them, and papers containing instruction-like text are flagged. Whatever the LLM returns, scores are clamped in code and citations are checked against the retrieved list. This limits what an instruction hidden in a paper can do. It cannot stop a model from being swayed by one: see [`SECURITY.md`](SECURITY.md).
- Reports and exports keep external text as text. In Markdown it cannot become a disguised link, an image or HTML; in CSV it cannot become a formula; in BibTeX it cannot become a command.
- The web page renders external text as plain text and sets a strict Content Security Policy.
- Saved sessions and the cache are readable only by your user account when PaperTrail creates its data folder (a folder that already exists keeps its permissions). They are not encrypted.
- The web server binds to `127.0.0.1` and has no authentication. It is meant for one person on one machine.
- Because there is no login, the server only answers requests addressed to this computer by name (`127.0.0.1` or `localhost`) and refuses requests sent by pages from any other website. That stops a site you happen to have open from starting sessions on your API key or reading your saved ones.

See [`SECURITY.md`](SECURITY.md) for the threat model and how to report a vulnerability.

## Academic integrity and responsible use

- **Read before you cite.** PaperTrail reads abstracts, not papers. Open the paper and check that it says what you need it to say before you cite it.
- **Use the overview as a map.** It is an LLM's reading of a few dozen abstracts. It can tell you what to read first; it cannot stand in for your own review.
- **Do not present its text as your own.** Summaries and the overview are machine-written. Check the rules of your institution and of the journal you are writing for on the use and disclosure of AI tools.
- **Report how you searched.** The search record lists the queries, sources, dates, filters and limits of each session so that you can describe the search honestly.
- **It is not a systematic review.** A session covers at most 50 papers from a handful of queries and will not satisfy PRISMA or a similar protocol.
- **Relevance is not correctness, and impact is not quality.** A paper can match your question, be widely cited and still be wrong. Retracted papers are flagged when a source reports the retraction, not otherwise.
- **Be considerate of the sources.** The academic databases PaperTrail uses are free public services. It queries them slowly on purpose; please keep it that way.

## Limitations

- **Abstracts only.** PaperTrail does not read full text, so summaries and the overview reflect what abstracts say.
- **Not a systematic review.** At most 50 papers per session, from the sources above, using up to five queries. Coverage of books, non-English work and some fields is thinner.
- **Relevance scores are estimates** produced by an LLM (or by keyword overlap without one). Two runs can differ slightly.
- **Verification confirms that a record exists and matches**, not that the paper's findings are correct.
- **Research gaps are hypotheses** drawn from a small sample.
- **A paper can try to steer the model.** Text in a title or abstract that addresses the LLM is treated as data and flagged when it is recognised, but a model can still be swayed by it into scoring that paper too high or repeating its claims. Bibliographic data, links and verification never pass through the model.
- **The same work can appear twice** when its sources write the author names too differently to compare, for example one in Chinese characters and one romanised. PaperTrail prefers that to merging two different papers.
- **Citation counts** come from one source per paper and differ between sources.
- **Impact levels** rest on citation and venue data, which lag behind publication and say nothing about correctness.
- **Older background works** are found through OpenAlex only, by citation count.
- **Semantic Scholar** has not been tested against the live service yet.
- **One session at a time** in the web interface.
- **English first.** The page and the reports are in English. Topics in other languages work, and titles in any script are matched and verified, but the keyword estimate used without an LLM knows only English stopwords.
- **Tested on macOS and Linux.** Windows should work (nothing in the code is specific to an operating system) but has not been tried.
- **The web page was tested in Chrome only.**

Always check the original publication before citing it.

## Documentation

| Document | What is in it |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | How the agent, the skills, the providers and the web server fit together. |
| [`docs/decisions.md`](docs/decisions.md) | The main design choices and the reasons for them. |
| [`docs/validation.md`](docs/validation.md) | What was tested against live services, what was only tested with mocks, and what was not tested. |
| [`SECURITY.md`](SECURITY.md) | The threat model, what is sent where, known limits and how to report a vulnerability. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Setup, coding standards, and how to add a source, an LLM provider or a skill, with the tests each needs. |
| [`examples/`](examples/README.md) | A complete report from a real session, and PaperTrail used from Python. |
| [`.env.example`](.env.example) | Every setting, with comments. |

## Roadmap

- Read open-access full text where licences allow, with section-level evidence.
- Citation-graph exploration (what a paper cites and what cites it).
- More sources: CORE, DBLP, PubMed E-utilities directly, Unpaywall for open-access links.
- Live validation of the Semantic Scholar integration.
- RIS and CSL-JSON exports; Zotero integration.
- Follow-up questions about a saved session.
- Optional general web search, clearly separated from academic sources.
- An estimate of LLM use before a session starts, and the option to score with a cheaper model than the one that writes.
- Testing on Windows, and in browsers other than Chrome.

## Contributing

Contributions are welcome. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for setup, coding standards and how to add a new source, LLM provider or skill.

## License

[MIT](LICENSE)
