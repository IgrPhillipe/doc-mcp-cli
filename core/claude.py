from anthropic import AsyncAnthropic
from anthropic.types import Message, MessageParam, ToolParam


class Claude:
    def __init__(self, model: str, client: AsyncAnthropic | None = None):
        self.client = client or AsyncAnthropic()
        self.model = model

    def add_user_message(self, messages: list[MessageParam], message) -> None:
        content = message.content if isinstance(message, Message) else message
        messages.append({"role": "user", "content": content})

    def add_assistant_message(self, messages: list[MessageParam], message) -> None:
        # Pass the content blocks back unchanged so thinking and tool_use
        # blocks stay valid on the next request.
        content = message.content if isinstance(message, Message) else message
        messages.append({"role": "assistant", "content": content})

    def text_from_message(self, message: Message) -> str:
        return "\n".join(block.text for block in message.content if block.type == "text")

    async def chat(
        self,
        messages: list[MessageParam],
        system: str | None = None,
        tools: list[ToolParam] | None = None,
        max_tokens: int = 16000,
    ) -> Message:
        params = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": messages,
        }

        if tools:
            params["tools"] = tools

        if system:
            params["system"] = system

        return await self.client.messages.create(**params)
