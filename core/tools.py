from anthropic.types import Message, ToolParam, ToolResultBlockParam
from mcp.types import TextContent

from mcp_client import MCPClient


class ToolManager:
    @classmethod
    async def get_all_tools(cls, clients: dict[str, MCPClient]) -> list[ToolParam]:
        """Gets all tools from the provided clients in the Anthropic tool format."""
        tools: list[ToolParam] = []
        for client in clients.values():
            for tool in await client.list_tools():
                tools.append(
                    {
                        "name": tool.name,
                        "description": tool.description or "",
                        "input_schema": tool.input_schema,
                    }
                )
        return tools

    @classmethod
    async def _find_client_with_tool(
        cls, clients: list[MCPClient], tool_name: str
    ) -> MCPClient | None:
        """Finds the first client that has the specified tool."""
        for client in clients:
            tools = await client.list_tools()
            if any(tool.name == tool_name for tool in tools):
                return client
        return None

    @classmethod
    def _build_tool_result_part(
        cls, tool_use_id: str, text: str, is_error: bool
    ) -> ToolResultBlockParam:
        return {
            "tool_use_id": tool_use_id,
            "type": "tool_result",
            "content": text,
            "is_error": is_error,
        }

    @classmethod
    async def execute_tool_requests(
        cls, clients: dict[str, MCPClient], message: Message
    ) -> list[ToolResultBlockParam]:
        """Runs every tool_use block in the message and returns one tool_result per block."""
        tool_requests = [block for block in message.content if block.type == "tool_use"]
        tool_result_blocks: list[ToolResultBlockParam] = []

        for tool_request in tool_requests:
            client = await cls._find_client_with_tool(list(clients.values()), tool_request.name)

            if not client:
                tool_result_blocks.append(
                    cls._build_tool_result_part(
                        tool_request.id, f"Tool '{tool_request.name}' not found", is_error=True
                    )
                )
                continue

            try:
                tool_output = await client.call_tool(tool_request.name, dict(tool_request.input))
                text = "\n".join(
                    item.text for item in tool_output.content if isinstance(item, TextContent)
                )
                result = cls._build_tool_result_part(
                    tool_request.id, text, is_error=bool(tool_output.is_error)
                )
            except Exception as e:
                result = cls._build_tool_result_part(
                    tool_request.id,
                    f"Error executing tool '{tool_request.name}': {e}",
                    is_error=True,
                )

            tool_result_blocks.append(result)

        return tool_result_blocks
