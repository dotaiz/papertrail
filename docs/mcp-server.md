# The optional MCP server

Using PaperTrail from an MCP-capable assistant. [Back to the README](../README.md)

PaperTrail can act as a [Model Context Protocol](https://modelcontextprotocol.io) server so that MCP-capable assistants can search papers through it.

```bash
pip install -e ".[mcp]"
papertrail mcp          # stdio transport
```

It offers two tools:

- `search_papers` searches and de-duplicates. It uses no LLM and changes nothing, and is labelled read-only.
- `research_topic` runs a full session and returns the Markdown report (it accepts an optional `min_impact`). It spends LLM credit when a key is configured and saves the session on your computer, so it is labelled as not read-only and your assistant may ask before running it. One session runs at a time.

Everything the tools return is text from external sources. The server tells the assistant to treat it as data, not as instructions. PaperTrail itself does not connect to any external MCP server.
