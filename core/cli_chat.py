from anthropic.types import MessageParam
from mcp.types import Prompt, PromptMessage, TextContent

from core.chat import Chat
from core.claude import Claude
from mcp_client import MCPClient

MENTION_TRAILING_PUNCTUATION = ",;:!?)\"'"


class CommandError(ValueError):
    """Raised when a slash command is unknown or missing arguments."""


class CliChat(Chat):
    def __init__(
        self,
        doc_client: MCPClient,
        clients: dict[str, MCPClient],
        claude_service: Claude,
    ):
        super().__init__(clients=clients, claude_service=claude_service)

        self.doc_client: MCPClient = doc_client

    async def list_prompts(self) -> list[Prompt]:
        return await self.doc_client.list_prompts()

    async def list_docs_ids(self) -> list[str]:
        return await self.doc_client.read_resource("docs://documents")

    async def get_doc_content(self, document_id: str) -> str:
        return await self.doc_client.read_resource(f"docs://documents/{document_id}")

    async def _extract_resources(self, query: str) -> str:
        mentions = {
            word[1:].rstrip(MENTION_TRAILING_PUNCTUATION)
            for word in query.split()
            if word.startswith("@")
        }

        mentioned_docs: list[tuple[str, str]] = []
        for document_id in await self.list_docs_ids():
            if document_id in mentions:
                content = await self.get_doc_content(document_id)
                mentioned_docs.append((document_id, content))

        return "".join(
            f'\n<document id="{document_id}">\n{content}\n</document>\n'
            for document_id, content in mentioned_docs
        )

    async def _process_command(self, query: str) -> bool:
        if not query.startswith("/"):
            return False

        words = query.split()
        command = words[0][1:]

        prompt = next((p for p in await self.list_prompts() if p.name == command), None)
        if prompt is None:
            raise CommandError(f"Unknown command: /{command}")

        arguments = prompt.arguments or []
        values = words[1:]
        required = [argument for argument in arguments if argument.required]
        if len(values) < len(required):
            usage = " ".join(f"<{argument.name}>" for argument in arguments)
            raise CommandError(f"Usage: /{command} {usage}".rstrip())

        args = {argument.name: value for argument, value in zip(arguments, values, strict=False)}
        messages = await self.doc_client.get_prompt(command, args)

        self.messages += convert_prompt_messages_to_message_params(messages)
        return True

    async def _process_query(self, query: str) -> None:
        if await self._process_command(query):
            return

        added_resources = await self._extract_resources(query)

        prompt = f"""
The user has a question:
<query>
{query}
</query>

The following context may be useful in answering their question:
<context>
{added_resources}
</context>

Note the user's query might contain references to documents like "@report.docx". The "@" is
only included as a way of mentioning the doc. The actual name of the document would be
"report.docx". If the document content is included in this prompt, you don't need to use an
additional tool to read the document. Answer the user's question directly and concisely.
Start with the exact information they need. Don't refer to or mention the provided context
in any way - just use it to inform your answer.
"""

        self.messages.append({"role": "user", "content": prompt.strip()})


def convert_prompt_message_to_message_param(prompt_message: PromptMessage) -> MessageParam:
    content = prompt_message.content

    if isinstance(content, TextContent):
        if prompt_message.role == "user":
            return {"role": "user", "content": content.text}
        return {"role": "assistant", "content": content.text}

    raise ValueError(f"Unsupported prompt content type: {content.type}")


def convert_prompt_messages_to_message_params(
    prompt_messages: list[PromptMessage],
) -> list[MessageParam]:
    return [convert_prompt_message_to_message_param(msg) for msg in prompt_messages]
