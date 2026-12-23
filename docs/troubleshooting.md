# Troubleshooting

What common messages mean and what to do about them. [Back to the README](../README.md)

`papertrail check` is the quickest way to see what is and is not working. Add `-v` before any command (`papertrail -v research ...`) for more detail.

| What you see | What to do |
|---|---|
| `pip install -e .` fails with "requires a different Python" | Your Python is older than 3.11. Install a newer one, then create the environment with it, for example `python3.12 -m venv .venv`. |
| `papertrail: command not found` | The virtual environment is not active. In the project folder run `source .venv/bin/activate` (Windows: `.venv\Scripts\activate`). |
| `LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is not set` | Add the key to `.env`, or leave `LLM_PROVIDER` empty so PaperTrail uses whichever key it finds. |
| `... rejected the API key` | The key in `.env` is mistyped, expired or revoked. `papertrail check` tests it. If this happens mid-session, PaperTrail finishes in search-only mode and says so. |
| `model '...' was not found` | The provider does not know that model name, or your key cannot use it. Nothing was searched and nothing was charged. Pick another model on the page or with `--model`, or change `OPENAI_MODEL` or `ANTHROPIC_MODEL` in `.env`. `papertrail check --model NAME` tests a name. |
| `... API error (HTTP 400)` | The LLM provider refused the request. Its explanation is in the terminal where PaperTrail is running, on a line that starts with `WARNING`. The usual cause is a model that your account cannot use with its current settings. |
| `Port 8765 is already in use` | PaperTrail is probably still running in another terminal. Use that one, or start a second on another port: `papertrail serve --port 8766`. |
| "No papers were found, because the academic sources could not be reached" | Check your internet connection. Behind a company proxy, set the usual `HTTPS_PROXY` variable in your shell before starting PaperTrail (`.env` only holds PaperTrail's own settings). |
| Few or no papers | Widen the year range, lower the minimum relevance, or reword the topic. Without an LLM key, relevance is a keyword match, so the wording of the topic matters much more. |
| "rate limit" beside a source in the search record | PaperTrail carried on without that source. Try again later; for OpenAlex, a free `OPENALEX_API_KEY` raises the limit. |
| A session takes several minutes | That is normal for 50 papers. The page shows which stage it is on. |
| `?` in place of some characters in the terminal | Your terminal cannot show those characters. The exported files are complete: they are always written as UTF-8. |
| Accented letters look wrong when the CSV is opened in Excel | The file is UTF-8 and Excel has guessed another encoding. In Excel use **Data > From Text/CSV** and choose UTF-8, or open the file in LibreOffice or Google Sheets. |
| The first run after an update behaves oddly | Run `pip install -e .` again in the project folder, restart `papertrail serve`, and reload the page in your browser (Ctrl+Shift+R, or Cmd+Shift+R on a Mac). |
