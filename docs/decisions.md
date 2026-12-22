# Design decisions

Short records of the choices that shaped PaperTrail, with the reasoning, so that future contributors can tell a deliberate decision from an accident.

## 1. At most 50 papers, two-year default, and ask first

The project owner asked that PaperTrail default to the past two years, ask people up front how far back to look and how many papers they want, and never return more than 50 for now. The cap is enforced in the core request model (`MAX_RESULTS_HARD_CAP`), so no interface can exceed it. "Two years back" means from 1 January of (this year minus 2) through today.

## 2. One agent with a fixed pipeline, not a free-running tool-calling agent

The steps of a literature search are known in advance. A fixed sequence is easier to test, cheaper, and gives the LLM no opportunity to skip verification or invent a step. The LLM is used inside individual skills for judgement and writing, never to decide control flow, and it has no tools.

## 3. The LLM never writes metadata

The most damaging failure of an AI research assistant is a convincing citation to a paper that does not exist. PaperTrail removes the possibility structurally: bibliographic fields flow from API responses to the report without passing through the model, and the model can only point at papers by an ID that code then validates.

## 4. Scores are computed in code from model-proposed sub-scores

Asking a model for one overall number gives an unexplainable result. Asking for four bounded sub-scores and a reason, then clamping and totalling in code, gives a consistent, auditable score and limits what a prompt injection can achieve.

## 5. Official APIs only, behind an allowlist

Scraping is fragile, often against terms of use, and would mean fetching arbitrary URLs. Restricting traffic to a short list of official API hosts keeps the project on the right side of provider terms and removes a class of request-forgery problems.

## 6. Which sources, and why Semantic Scholar is opt-in

OpenAlex and Crossref give broad coverage; arXiv adds current preprints; Europe PMC covers biomedicine and includes PubMed records, so a separate PubMed client would mostly duplicate it. All four work without a key. Semantic Scholar's keyless access returned HTTP 429 on every attempt during development, so it is enabled only when a key is supplied and is documented as not yet live-tested.

## 7. Structured output through each provider's own SDK

Both providers offer schema-constrained output (`responses.parse` for OpenAI, `messages.parse` for Anthropic). Using it directly avoids fragile JSON extraction. The shared interface is one method, `complete(system, user, schema)`, which is all the skills need.

## 8. Abstracts only in this version

Full-text retrieval raises licensing questions and needs PDF parsing, chunking and section-level citation to be done honestly. Rather than do it badly, this version reads abstracts and labels every paper's evidence level. Full text for open-access papers is on the roadmap.

## 9. Search-only mode instead of a hard requirement for an LLM key

Finding, de-duplicating and verifying papers is useful without a model, and it lets people try the tool before paying for API access. In this mode relevance is a keyword estimate capped at 75 out of 100 and clearly labelled, and no summaries or synthesis are produced.

## 10. Research gaps are always "inferred"

A sample of a few dozen papers cannot establish that something has not been studied. The gap-analysis skill therefore overrides whatever label the model gives and marks each gap as a hypothesis inferred by PaperTrail, with a standing caveat in the report.

## 11. Older background works get reserved places

With a two-year window, the papers everyone in a field builds on would never appear. PaperTrail runs a separate OpenAlex search for highly cited works before the window and reserves up to five places (about one in five) for those that score at least 60. They are marked as outside the requested range. This can be switched off.

## 12. Local files for storage

A SQLite cache and one JSON file per session need no setup and are easy to inspect, back up or delete. Nothing about a single-user tool justifies a database server.

## 13. A plain web page

The interface is one HTML file, one stylesheet and one script. No framework and no build step means anyone can read it, the Content Security Policy can be strict, and there is no JavaScript supply chain to audit.

## 14. Anthropic refusal fallback on by default

Anthropic's current models can decline a request with a `refusal` stop reason. PaperTrail opts in to the API's server-side fallback so that a declined request is retried on another model rather than silently losing a batch. It can be disabled with `ANTHROPIC_REFUSAL_FALLBACK=false`, and PaperTrail turns it off automatically if the API rejects the option.

## 15. General web search is not included

The original brief allowed optional web search. It was left out of this version: academic APIs already return structured, citable records, and mixing in unvetted web pages would weaken the "trusted sources only" guarantee. It is listed on the roadmap as a clearly separated, optional feature.
