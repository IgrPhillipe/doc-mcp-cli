from anthropic.types import MessageParam

from core.claude import Claude
from core.tools import ToolManager
from mcp_client import MCPClient

REFUSAL_MESSAGE = "Claude declined to answer this request."


class Chat:
    def __init__(self, claude_service: Claude, clients: dict[str, MCPClient]):
        self.claude_service: Claude = claude_service
        self.clients: dict[str, MCPClient] = clients
        self.messages: list[MessageParam] = []

    async def _process_query(self, query: str) -> None:
        self.messages.append({"role": "user", "content": query})

    async def run(self, query: str) -> str:
        await self._process_query(query)

        while True:
            response = await self.claude_service.chat(
                messages=self.messages,
                tools=await ToolManager.get_all_tools(self.clients),
            )

            self.claude_service.add_assistant_message(self.messages, response)

            if response.stop_reason != "tool_use":
                break

            text = self.claude_service.text_from_message(response)
            if text:
                print(text)

            tool_result_parts = await ToolManager.execute_tool_requests(self.clients, response)
            self.claude_service.add_user_message(self.messages, tool_result_parts)

        text = self.claude_service.text_from_message(response)
        if response.stop_reason == "refusal" and not text:
            return REFUSAL_MESSAGE

        return text
