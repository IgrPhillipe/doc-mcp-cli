import json
from typing import Any

from mcp import Client, StdioServerParameters, types
from mcp.server.mcpserver import MCPServer


class MCPClient:
    """Thin wrapper around `mcp.Client` with the calls the chat needs.

    `server` is either a `StdioServerParameters` (the server runs as a subprocess)
    or an `MCPServer` instance (connected in-process, used by the tests).
    """

    def __init__(self, server: StdioServerParameters | MCPServer):
        self._server = server
        self._client: Client | None = None

    @classmethod
    def stdio(
        cls,
        command: str,
        args: list[str],
        env: dict[str, str] | None = None,
    ) -> "MCPClient":
        return cls(StdioServerParameters(command=command, args=args, env=env))

    def client(self) -> Client:
        if self._client is None:
            raise ConnectionError(
                "MCP client is not connected. Use it as an async context manager."
            )
        return self._client

    async def list_tools(self) -> list[types.Tool]:
        result = await self.client().list_tools()
        return result.tools

    async def call_tool(self, tool_name: str, tool_input: dict[str, Any]) -> types.CallToolResult:
        return await self.client().call_tool(tool_name, tool_input)

    async def list_prompts(self) -> list[types.Prompt]:
        result = await self.client().list_prompts()
        return result.prompts

    async def get_prompt(self, prompt_name: str, args: dict[str, str]) -> list[types.PromptMessage]:
        result = await self.client().get_prompt(prompt_name, args)
        return result.messages

    async def read_resource(self, uri: str) -> Any:
        result = await self.client().read_resource(uri)
        resource = result.contents[0]

        if not isinstance(resource, types.TextResourceContents):
            raise ValueError(f"Resource {uri} is not text")

        if resource.mime_type == "application/json":
            return json.loads(resource.text)

        return resource.text

    async def __aenter__(self) -> "MCPClient":
        self._client = Client(self._server)
        await self._client.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._client is not None:
            await self._client.__aexit__(exc_type, exc_val, exc_tb)
            self._client = None
