# Examples

## `sample-report.md`

A complete Markdown report exactly as PaperTrail wrote it. It comes from a real session run on 22 December 2026 with this command:

```bash
papertrail research "retrieval-augmented generation for clinical question answering" \
    --question "How is hallucination measured and reduced?" \
    --years-back 2 --max-results 15 --yes
```

- Sources searched live: OpenAlex, Crossref, arXiv and Europe PMC. Semantic Scholar was skipped (no key).
- 315 records retrieved, 237 unique works, 70 assessed for relevance, 15 selected.
- 14 papers are marked verified. One is partially verified: its DOI is registered with doi.org but is in neither Crossref nor DataCite, so its metadata could not be cross-checked, and the report says so.
- LLM: Anthropic `claude-opus-5-5`, 13 calls, 89,038 input and 25,180 output tokens, about three minutes. At that day's list price this session cost about $0.86.
- The bibliographic data (titles, authors, venues, DOIs) is what the academic APIs returned, and each DOI was checked against Crossref, DataCite or doi.org during the run.
- The impact levels were computed from OpenAlex citation and venue data as it stood that day.
- The summaries, relevance explanations and literature synthesis were written by the LLM from abstracts only. Nobody has checked them against the full papers. Treat the file as a demonstration of the output format, not as a vetted literature review.

Running the same command again will give somewhat different results: new papers are published, and LLM scores vary a little from run to run.

## `run_research.py`

Shows how to use PaperTrail from Python instead of the command line:

```bash
python examples/run_research.py "graph neural networks for drug discovery"
```

It reads configuration from `.env` in the current directory, runs one session with live API calls, prints the papers by year and writes a Markdown report to the current directory.
