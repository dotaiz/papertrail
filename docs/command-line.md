# The command line

The commands, every option of `research`, five example workflows and the export formats. [Back to the README](../README.md)

## Commands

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

## Exports

| Format | Contents |
|---|---|
| Markdown | The full report: overview, ranked list, papers by year, synthesis, references, search record and limitations. |
| CSV | One row per paper with relevance scores, impact signals, verification and links; safe to open in a spreadsheet. |
| JSON | The complete session, including every field PaperTrail stored. |
| BibTeX | One entry per paper, built from retrieved metadata only. |
