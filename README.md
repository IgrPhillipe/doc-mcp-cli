# Doc MCP CLI

[![CI](https://github.com/IgrPhillipe/doc-mcp-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/IgrPhillipe/doc-mcp-cli/actions/workflows/ci.yml)

Command-line chat with Claude that reads and edits documents through a local Model Context Protocol (MCP) server. It shows MCP tools, resources and prompts working together in one small client and server.

## Features
- Interactive terminal chat with Claude through the Anthropic API, with tool use handled in a loop
- Local MCP server (`mcp_server.py`) that exposes `read_document` and `edit_document` tools over stdio
- `edit_document` replaces only the given text and reports an error when that text is not in the document
- Document resources: `docs://documents` lists the IDs and `docs://documents/{document_id}` returns a document's contents
- `@document_id` mentions pull a document's contents into the prompt, with Tab completion
- Slash commands run the server's prompts, with Tab completion:
  - `/format_document <document_id>` rewrites a document in Markdown
  - `/summarize_document <document_id>` summarizes a document
- Extra MCP servers can be attached by passing their scripts as arguments to `main.py`
- pytest suite for the server's tools, resources and prompts and for the chat loop, with the Anthropic client mocked

## Tech Stack
- **Backend:** Python, Anthropic SDK, MCP Python SDK (MCPServer), prompt_toolkit, python-dotenv
- **Tooling:** uv, Ruff, pytest, Pyright, GitHub Actions

## Getting Started

### Prerequisites
- Python 3.10 or later, uv
- An Anthropic API key

### Installation
```bash
git clone git@github.com:IgrPhillipe/doc-mcp-cli.git
cd doc-mcp-cli
uv sync
cp .env.example .env
```

Then fill in `.env`:

```bash
ANTHROPIC_API_KEY=""             # your Anthropic API key
CLAUDE_MODEL="claude-opus-5-5"   # the Claude model ID to chat with
USE_UV="0"                       # optional: set to 1 to start the MCP server with uv instead of the current Python
```

### Running
```bash
uv run main.py
```

Ask about a document with `@report.pdf`, or run a prompt with `/summarize_document plan.md`. Press Ctrl+D or Ctrl+C to quit.

To attach more MCP servers, pass their scripts as arguments: `uv run main.py other_server.py`.

### Tests and lint
```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

The tests connect to the MCP server in-process (plus one test over stdio) and mock the Anthropic client, so they need no API key or network.

## Project Structure
```text
main.py          entry point: loads .env, starts the MCP clients and the CLI
mcp_server.py    MCP server with the in-memory documents, tools, resources and prompts
mcp_client.py    MCP client wrapper used by the chat (stdio or in-process)
core/            chat loop, Claude wrapper, tool manager and prompt_toolkit CLI
tests/           pytest suite for the server and the chat loop
.github/         CI workflow: Ruff and pytest on Python 3.10 and 3.14
```

## Context
Study project for learning MCP. The documents live in an in-memory dictionary in `mcp_server.py`, so edits are lost when the server stops.

## License
[MIT](LICENSE)
