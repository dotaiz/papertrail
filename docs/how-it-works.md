# How PaperTrail finds, scores and checks papers

What a session does step by step, how the relevance score and the impact level are worked out, and the rules that keep the output tied to real records. [Back to the README](../README.md)

## What a session does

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
