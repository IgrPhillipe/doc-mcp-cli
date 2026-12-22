# Doc MCP CLI

Terminal chat for documents with MCP tools, resources and prompts.

## Features

- Terminal chat with Claude and tool use
- `@report.pdf` mentions that add a document to the prompt
- `/summarize_document plan.md` and `/format_document plan.md` commands
- Tab completion for mentions and commands
- Extra MCP servers as arguments of `main.py`

## Stack

- **Backend:** Python 3.10, MCP Python SDK, prompt_toolkit
- **AI:** Anthropic SDK
- **Testing:** pytest
- **Tooling:** uv, Ruff, GitHub Actions

## Setup

Requires Python 3.10, uv and an Anthropic API key.

```bash
git clone git@github.com:IgrPhillipe/doc-mcp-cli.git
cd doc-mcp-cli
uv sync
cp .env.example .env # set ANTHROPIC_API_KEY
uv run main.py
```

Variables: [.env.example](.env.example).

The chat calls the paid Anthropic API. Document edits are lost when the server stops.

## Scripts

| Command | Description |
| --- | --- |
| `uv run pytest` | Unit tests |
| `uv run ruff check .` | Lint |

## License

[MIT](LICENSE)
