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

## 16. Impact is a second indicator, never part of the relevance score

Researchers asked for "good" papers, not only on-topic ones. Folding citations into the 0 to 100 score would have broken its meaning (a famous off-topic paper would outrank an obscure on-topic one) and made the breakdown unexplainable. Impact is therefore a separate level with its own stated basis, used for a filter, a sort order, a "Where to start" list and to break ties between equally relevant papers.

The rules are fixed in code and no LLM is involved, so the same data always gives the same level. They combine two things because each fails where the other works: a paper's own citations are the better evidence but take years to arrive, while the venue's citation rate is available on the day of publication but says little about the individual paper. Thresholds were set by looking at real result sets (for example ACL, ICSE and JMIR venues land in "high", Scientific Reports in "moderate", unindexed journals in "low") and are documented in [`how-it-works.md`](how-it-works.md). Membership of the CWTS core list acts as a floor of "moderate", because venue citation rates in OpenAlex are occasionally wrong for well-established journals.

Impact has one further, indirect effect. Only some candidates can be given an LLM relevance assessment, and choosing them by keyword match alone was found to leave out a directly relevant benchmark paper with over a thousand citations. A fifth of the assessment places are therefore kept for the most cited of the remaining candidates (at least 10 citations, with an abstract). This changes which papers are assessed, never the score they receive.

"Too early to tell" and "no data" are kept distinct from "low": absence of evidence is not evidence of low standing. A minimum-impact filter does remove them, and the report says how many papers went for that reason.

## 17. Correction and retraction notices are dropped by title

Notices such as "Correction: ..." or "Erratum to ..." share most of their title with the paper they refer to, so they score as highly relevant. Providers do not label them consistently, so PaperTrail removes records whose title has the shape of a notice: a notice word followed directly by a colon ("Correction:", "Correction to:", "Retraction Note:", "Expression of Concern:"), "Erratum" or "Corrigendum" followed by "to" or "for", or "Correction to" or "Correction for" followed by a quoted title, "et al." or a journal citation.

The rules are narrow because a great deal of research is about corrections. "Correction for multiple comparisons in ...", "Correction to the Bethe-Bloch formula ..." and "Correction of motion artefacts in MRI" are all kept. Dropping a real paper is worse than keeping a notice, and when the rules do remove something the search record names up to three of the titles, so that a wrong call can be seen.

## 18. The local server checks who is asking

The web page has no login, which is right for a single-user tool on one machine but leaves one gap: any website open in the same browser can send requests to `127.0.0.1`. Two checks close it without adding accounts or tokens. The `Host` header must name this computer, which defeats DNS rebinding, and a request carrying an `Origin` other than the page's own (or marked cross-site by the browser) is refused. Command-line tools send neither header and keep working. A token in the page was considered and rejected as more machinery than the threat needs. A security review later added two smaller rules: a `POST` must be declared as JSON, which a plain cross-site form cannot do, and the generated API description pages are switched off, since nothing uses them.

## 19. Token use is recorded, prices are not

Each session records the input and output tokens its LLM provider reported, and shows them in the search record. PaperTrail does not turn them into money: prices differ by model, change over time and are not available from either API. [`models-and-cost.md`](models-and-cost.md) gives measured token counts for typical sessions and dated prices for the default models so that a reader can do the multiplication.

## 20. Text is compared in every script

Title matching, duplicate detection and the keyword estimate first assumed Latin letters. A live search for a Chinese topic showed the cost: every paper with a Chinese title was marked as conflicting with its own registry record, because both titles reduced to nothing. Normalisation now keeps letters and digits of any script, and scripts written without spaces are matched on overlapping character pairs. Author names are the one place that stays lenient: a name given in its own script by one source and romanised by another cannot be compared by spelling, so that is not reported as a difference.

## 21. A title alone never joins two records

An earlier version merged records whose long titles matched. A security review showed the cost: anyone can post a preprint with the title of a well-known paper, and the two would merge, lending the preprint the paper's venue, citations and verified DOI. Records are now the same record only when they share an identifier. Two records with the same title, or a preprint that names an article's DOI as its published version, are joined as versions of one work only if the first author of one is among the authors of the other, and the entry then keeps the published record's own data and lists both. On 1,018 records captured from three live searches the stricter rule turned 677 unique works into 679: the one group it split was three registry entries with the same title, three different DOIs and no authors to compare. What it gives up is recorded in the module: the same work can appear twice when the author names cannot be compared.

A DOI that a preprint record claims as its published version is kept apart from the paper's own DOI for the same reason, and a paper whose DOI fails verification gets no impact level.

## 22. External text is cleaned by removing what is known

The first text cleaner removed anything between angle brackets. That deleted real content ("p < 0.05 and n > 30"), and by deleting it differently for two sources it made a chemical formula look like a title conflict. The cleaner now removes a fixed list of markup tags and invisible characters and leaves everything else as written. Protection against markup is the job of each output format (the page inserts text as text; the Markdown, CSV and BibTeX writers escape), not of a cleaner that guesses.

## 23. Report text is escaped at the point of writing, and links are built only by code

A Markdown report is read by programs that fetch images and follow links. Every external or model-written string therefore passes through one escaper (`_md` in `skills/report.py`) on its way into a report, and the only links are those PaperTrail assembles from a checked DOI or address. The test for this compares the structure a CommonMark parser sees for a report full of hostile strings with the structure of the same report full of plain words: they must be identical. BibTeX and CSV follow the same rule with their own escapers.

## 24. A `.env` file sets PaperTrail's own variables only

`python-dotenv` normally exports every line of a `.env` file into the process. Because PaperTrail reads `.env` from the current folder, that would let a file in a downloaded project set a proxy, a certificate bundle or the address an SDK sends a key to. PaperTrail reads the file itself, keeps the variables it knows, ignores and names the rest, exports nothing and expands nothing. A proxy still works when set in the shell.

## 25. Responses are read under a size and time limit

The HTTP client used to read a whole response and then look at it. A service that answered with an endless or enormous body could fill memory and the cache. Bodies are now streamed and dropped past 30 MiB after decompression, a request has an overall deadline, and only a body that parses is cached. The parser is passed into `get_parsed` so that this holds for JSON and for arXiv's XML alike.

## 26. Citations stay where the model wrote them

Statements in the synthesis are stored as text plus a list of cited papers. The first version deleted every citation marker from the text and showed the list after it. A live report exposed the flaw: "10 questions in [P11], 40 in [P6]" became "10 questions in, 40 in", and each sentence lost the link between a figure and its source. Markers are now renumbered and left in place, unknown ones are still removed, and the list after a statement shows only the papers its text does not already name.

## 27. The model is chosen per session; keys stay in the environment

The model decides most of what a session costs, and the first versions fixed it in `.env`, so trying a cheaper model meant editing a file and restarting. The request now carries an optional provider and model, and the web page and the command line both offer the choice.

Three limits were kept on purpose. Keys are never entered on the page: it is told only whether each key is configured, so the page stays unable to read or change a secret. A provider can be chosen only if its key is already configured, and the server checks that, not the page. And the list of suggestions holds only models that were run against the live service, each labelled with what was checked; other names can be typed, but the list does not vouch for them. A name the provider does not know used to fail call after call and end in a search-only report; it now stops the session at the first call with the provider's answer. The MCP tools do not accept a model, so an assistant cannot move a session to a costlier one.

## 28. The page shows one thing at a time

The first page stacked everything in one column: the form, the progress list, the results and the saved sessions. With a session open, the form still filled the first screen and the saved sessions sat below fifty papers.

The page now has a sidebar with the saved sessions and a main column that shows one of three things: the form, the progress of the session being run, or one session's results. Progress is drawn from the `stage` each event already carried, as a row of stages; a stage a session leaves out is shown as skipped, and a stage the page does not know is added where it arrives, so a new skill does not need a change to the page. On a paper, the few states a reader should not miss (verified, preprint, high impact, open access, retracted) are coloured labels, and the rest is one quiet line.

Two constraints shaped the details. The content security policy allows no inline styles, so the score ring and the bars get their value through the element's style object, which the policy permits, and everything else is in the stylesheet. And the page loads nothing from other sites, so it uses the fonts the computer already has: a serif for titles and the system face for controls.
