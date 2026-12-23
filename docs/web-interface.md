# The web interface

How to start the page, what each part of it shows, and what it is safe to do with it. [Back to the README](../README.md)

```bash
papertrail serve            # http://127.0.0.1:8765
papertrail serve --open     # the same, and opens the page in your browser
papertrail serve --port 9000
```

<table>
  <tr>
    <td width="50%"><img src="images/web-ui-start.png" alt="The form for a new session: topic, question, scope of the search and the AI model"></td>
    <td width="50%"><img src="images/web-ui-paper.png" alt="One paper opened: score, badges, the reason it matches, summary, key findings and score breakdown"></td>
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

![The Synthesis tab: an executive summary in which every sentence carries numbered citations that jump to the paper](images/web-ui-synthesis.png)

**Saved sessions** are kept on your machine and listed in the sidebar. **New research** brings the form back.

The server listens on your own computer only (`127.0.0.1`) and has no login. It refuses requests that come from other websites open in your browser. Do not expose it to a network.
