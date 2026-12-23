# Limitations, responsible use and roadmap

What PaperTrail cannot do, how to use it honestly in academic work, and what is planned. [Back to the README](../README.md)

## Limitations

- **Abstracts only.** PaperTrail does not read full text, so summaries and the overview reflect what abstracts say.
- **Not a systematic review.** At most 50 papers per session, from the [academic sources](sources.md), using up to five queries. Coverage of books, non-English work and some fields is thinner.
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

## Academic integrity and responsible use

- **Read before you cite.** PaperTrail reads abstracts, not papers. Open the paper and check that it says what you need it to say before you cite it.
- **Use the overview as a map.** It is an LLM's reading of a few dozen abstracts. It can tell you what to read first; it cannot stand in for your own review.
- **Do not present its text as your own.** Summaries and the overview are machine-written. Check the rules of your institution and of the journal you are writing for on the use and disclosure of AI tools.
- **Report how you searched.** The search record lists the queries, sources, dates, filters and limits of each session so that you can describe the search honestly.
- **It is not a systematic review.** A session covers at most 50 papers from a handful of queries and will not satisfy PRISMA or a similar protocol.
- **Relevance is not correctness, and impact is not quality.** A paper can match your question, be widely cited and still be wrong. Retracted papers are flagged when a source reports the retraction, not otherwise.
- **Be considerate of the sources.** The academic databases PaperTrail uses are free public services. It queries them slowly on purpose; please keep it that way.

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
