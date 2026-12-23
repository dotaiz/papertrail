# Academic sources

Which databases PaperTrail searches, which need a key, and what running without any key means. [Back to the README](../README.md)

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
