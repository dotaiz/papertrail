# Configuration

The settings most people need. [Back to the README](../README.md)

All configuration comes from environment variables, usually through a local `.env` file. [`.env.example`](../.env.example) documents every setting. The ones most people need:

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
