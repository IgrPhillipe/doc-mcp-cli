from mcp import MCPError
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.prompts.base import Message, UserMessage
from mcp_types import INVALID_PARAMS
from pydantic import Field

mcp = MCPServer("DocumentMCP", log_level="ERROR")


documents_db = {
    "deposition.md": "This deposition covers the testimony of Angela Smith, P.E.",
    "report.pdf": "The report details the state of a 20m condenser tower.",
    "financials.docx": "These financials outline the project's budget and expenditures.",
    "outlook.pdf": "This document presents the projected future performance of the system.",
    "plan.md": "The plan outlines the steps for the project's implementation.",
    "spec.txt": "These specifications define the technical requirements for the equipment.",
}


def _document_for_tool(document_id: str) -> str:
    if document_id not in documents_db:
        raise ToolError(f"Document {document_id} not found")

    return documents_db[document_id]


def _document_for_request(document_id: str) -> str:
    if document_id not in documents_db:
        raise MCPError(INVALID_PARAMS, f"Document {document_id} not found")

    return documents_db[document_id]


@mcp.tool(
    name="read_document",
    description="Read the contents of a document and return it as a string.",
)
def read_document(
    document_id: str = Field(description="The ID of the document to read"),
) -> str:
    return _document_for_tool(document_id)


@mcp.tool(
    name="edit_document",
    description=(
        "Edit a document by replacing every occurrence of old_content with new_content. "
        "old_content must match the document text exactly, including whitespace."
    ),
)
def edit_document(
    document_id: str = Field(description="The ID of the document to edit"),
    old_content: str = Field(description="The exact text to replace in the document"),
    new_content: str = Field(description="The text to insert in place of old_content"),
) -> str:
    content = _document_for_tool(document_id)

    if not old_content:
        raise ToolError("old_content cannot be empty")

    occurrences = content.count(old_content)
    if occurrences == 0:
        raise ToolError(f"Text not found in document {document_id}")

    documents_db[document_id] = content.replace(old_content, new_content)
    return f"Replaced {occurrences} occurrence(s) in {document_id}"


@mcp.resource(
    "docs://documents",
    description="A list of all document IDs",
    mime_type="application/json",
)
def list_document_ids() -> list[str]:
    return list(documents_db.keys())


@mcp.resource(
    "docs://documents/{document_id}",
    description="The contents of a particular document",
    mime_type="text/plain",
)
def get_document_content(document_id: str) -> str:
    return _document_for_request(document_id)


@mcp.prompt(
    name="format_document",
    description="Rewrites the contents of a document in Markdown format",
)
def format_document(
    document_id: str = Field(description="The ID of the document to format"),
) -> list[Message]:
    _document_for_request(document_id)

    prompt = f"""
Your goal is to reformat a document to be written with Markdown syntax.

The ID of the document you need to reformat is:
<document_id>
{document_id}
</document_id>

Read the document with the 'read_document' tool first. Add headers, bullet points, tables
and other structure where they help. Use the 'edit_document' tool to save the change, passing
the full current text as old_content. After the document has been reformatted, reply with
the new version and a one-sentence note on what changed.
"""

    return [UserMessage(content=prompt.strip())]


@mcp.prompt(
    name="summarize_document",
    description="Summarizes the contents of a document",
)
def summarize_document(
    document_id: str = Field(description="The ID of the document to summarize"),
) -> list[Message]:
    content = _document_for_request(document_id)

    prompt = f"""
Summarize the document below for a reader who has not seen it.

<document id="{document_id}">
{content}
</document>

Start with a one-sentence overview, then list the key points as short bullets.
Keep the summary shorter than the document and do not add facts that are not in it.
Do not edit the document.
"""

    return [UserMessage(content=prompt.strip())]


if __name__ == "__main__":
    mcp.run(transport="stdio")
