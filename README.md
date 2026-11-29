# Doc MCP CLI

Command-line chat with Claude that reads and edits documents through a local Model Context Protocol (MCP) server. It shows MCP tools, resources and prompts working together in one small client and server.

## Features
- Interactive terminal chat with Claude through the Anthropic API, with tool use handled in a loop
- Local MCP server (`mcp_server.py`) that exposes `read_document` and `edit_document` tools over stdio
- Document resources: `docs://documents` lists the IDs and `docs://documents/{document_id}` returns a document's contents
- `@document_id` mentions pull a document's contents into the prompt, with Tab completion
- `/format_document <document_id>` runs the server's prompt that rewrites a document in Markdown, with Tab completion
- Extra MCP servers can be attached by passing their scripts as arguments to `main.py`

## Tech Stack
- **Backend:** Python, Anthropic SDK, MCP Python SDK (FastMCP), prompt_toolkit, python-dotenv
- **Tooling:** uv, Pyright

## Getting Started

### Prerequisites
- Python 3.10 or later, uv
- An Anthropic API key

### Installation
```bash
git clone git@github.com:IgrPhillipe/doc-mcp-cli.git
cd doc-mcp-cli
uv sync
```

Create a `.env` file in the project root:

```bash
ANTHROPIC_API_KEY=""  # your Anthropic API key
CLAUDE_MODEL=""       # the Claude model ID to chat with
USE_UV="1"            # optional: start the MCP server with uv instead of python
```

### Running
```bash
uv run main.py
```

To attach more MCP servers, pass their scripts as arguments: `uv run main.py other_server.py`.

## Project Structure
```text
main.py          entry point: loads .env, starts the MCP clients and the CLI
mcp_server.py    MCP server with the in-memory documents, tools, resources and prompts
mcp_client.py    stdio MCP client used by the chat
core/            chat loop, Claude wrapper, tool manager and prompt_toolkit CLI
```

## Context
Study project for learning MCP. The documents live in an in-memory dictionary in `mcp_server.py`, so edits are lost when the server stops. A summarize prompt is still a TODO in the server.
