# LLM providers and what a session costs

The supported providers, measured token use and cost for six real sessions, and how to choose a model. [Back to the README](../README.md)

Both providers sit behind one small interface and return schema-validated structured output.

| Provider | Default model | Status |
|---|---|---|
| OpenAI | `gpt-5.4-mini` | Tested live end to end |
| Anthropic | `claude-opus-5-5` | Tested live end to end |

The academic databases are free. The LLM is the only part that costs money: you pay your provider for the tokens a session uses. PaperTrail does not turn tokens into money, because prices change, but it shows the calls and tokens of every session in the search record. These sessions were measured on 22 December 2026, and the last column applies that day's list prices:

| Session | Model | LLM calls | Tokens in / out | Time | Approx. cost |
|---|---|---:|---:|---:|---:|
| 50 papers, 2 years (the defaults) | `claude-opus-5-5` | 25 | 181,000 / 49,000 | 5 min | $1.70 |
| 15 papers (the [sample report](../examples/sample-report.md)) | `claude-opus-5-5` | 13 | 89,000 / 25,000 | 3 min | $0.86 |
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
