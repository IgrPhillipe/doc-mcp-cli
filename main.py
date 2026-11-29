import asyncio
import os
import sys
from contextlib import AsyncExitStack

from dotenv import load_dotenv

from core.claude import Claude
from core.cli import CliApp
from core.cli_chat import CliChat
from mcp_client import MCPClient


def load_config() -> str:
    load_dotenv()

    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("Error: ANTHROPIC_API_KEY is not set. Copy .env.example to .env and fill it in.")

    claude_model = os.getenv("CLAUDE_MODEL", "")
    if not claude_model:
        sys.exit("Error: CLAUDE_MODEL is not set. Copy .env.example to .env and fill it in.")

    return claude_model


async def main(claude_model: str, server_scripts: list[str]) -> None:
    claude_service = Claude(model=claude_model)

    command, args = (
        ("uv", ["run", "mcp_server.py"])
        if os.getenv("USE_UV", "0") == "1"
        else (sys.executable, ["mcp_server.py"])
    )

    async with AsyncExitStack() as stack:
        doc_client = await stack.enter_async_context(MCPClient.stdio(command, args))
        clients = {"doc_client": doc_client}

        for i, server_script in enumerate(server_scripts):
            client = await stack.enter_async_context(MCPClient.stdio("uv", ["run", server_script]))
            clients[f"client_{i}_{server_script}"] = client

        chat = CliChat(
            doc_client=doc_client,
            clients=clients,
            claude_service=claude_service,
        )

        cli = CliApp(chat)
        await cli.initialize()
        await cli.run()


if __name__ == "__main__":
    asyncio.run(main(load_config(), sys.argv[1:]))
