import sys
from pathlib import Path

import pytest
from mcp import MCPError

import mcp_server
from mcp_client import MCPClient

pytestmark = pytest.mark.anyio


async def test_lists_document_tools(doc_client):
    tools = {tool.name: tool for tool in await doc_client.list_tools()}

    assert set(tools) == {"read_document", "edit_document"}
    assert tools["read_document"].input_schema["required"] == ["document_id"]
    assert set(tools["edit_document"].input_schema["required"]) == {
        "document_id",
        "old_content",
        "new_content",
    }


async def test_read_document_returns_content(doc_client):
    result = await doc_client.call_tool("read_document", {"document_id": "report.pdf"})

    assert not result.is_error
    assert result.content[0].text == mcp_server.documents_db["report.pdf"]


async def test_read_document_unknown_id_is_tool_error(doc_client):
    result = await doc_client.call_tool("read_document", {"document_id": "missing.md"})

    assert result.is_error
    assert "missing.md not found" in result.content[0].text


async def test_edit_document_replaces_only_old_text(doc_client):
    result = await doc_client.call_tool(
        "edit_document",
        {"document_id": "report.pdf", "old_content": "20m", "new_content": "25m"},
    )

    assert not result.is_error
    assert mcp_server.documents_db["report.pdf"] == (
        "The report details the state of a 25m condenser tower."
    )


async def test_edit_document_replaces_every_occurrence(doc_client):
    mcp_server.documents_db["notes.txt"] = "draft one, draft two"

    result = await doc_client.call_tool(
        "edit_document",
        {"document_id": "notes.txt", "old_content": "draft", "new_content": "final"},
    )

    assert "2 occurrence(s)" in result.content[0].text
    assert mcp_server.documents_db["notes.txt"] == "final one, final two"


@pytest.mark.parametrize(
    ("document_id", "old_content", "message"),
    [
        ("missing.md", "x", "missing.md not found"),
        ("report.pdf", "not in the text", "Text not found"),
        ("report.pdf", "", "old_content cannot be empty"),
    ],
)
async def test_edit_document_errors_leave_document_unchanged(
    doc_client, document_id, old_content, message
):
    before = dict(mcp_server.documents_db)

    result = await doc_client.call_tool(
        "edit_document",
        {"document_id": document_id, "old_content": old_content, "new_content": "y"},
    )

    assert result.is_error
    assert message in result.content[0].text
    assert mcp_server.documents_db == before


async def test_documents_resource_lists_ids(doc_client):
    ids = await doc_client.read_resource("docs://documents")

    assert ids == list(mcp_server.documents_db)


async def test_document_resource_returns_content(doc_client):
    content = await doc_client.read_resource("docs://documents/plan.md")

    assert content == mcp_server.documents_db["plan.md"]


async def test_document_resource_unknown_id_raises(doc_client):
    with pytest.raises(MCPError, match="missing.md not found"):
        await doc_client.read_resource("docs://documents/missing.md")


async def test_lists_prompts_with_document_argument(doc_client):
    prompts = {prompt.name: prompt for prompt in await doc_client.list_prompts()}

    assert set(prompts) == {"format_document", "summarize_document"}
    for prompt in prompts.values():
        assert [(arg.name, arg.required) for arg in prompt.arguments] == [("document_id", True)]


async def test_format_document_prompt_names_document_and_tools(doc_client):
    messages = await doc_client.get_prompt("format_document", {"document_id": "spec.txt"})

    assert len(messages) == 1
    assert messages[0].role == "user"
    text = messages[0].content.text
    assert "spec.txt" in text
    assert "read_document" in text
    assert "edit_document" in text


async def test_summarize_document_prompt_embeds_content(doc_client):
    messages = await doc_client.get_prompt("summarize_document", {"document_id": "plan.md"})

    text = messages[0].content.text
    assert '<document id="plan.md">' in text
    assert mcp_server.documents_db["plan.md"] in text


@pytest.mark.parametrize("prompt_name", ["format_document", "summarize_document"])
async def test_prompts_reject_unknown_document(doc_client, prompt_name):
    with pytest.raises(MCPError, match="missing.md not found"):
        await doc_client.get_prompt(prompt_name, {"document_id": "missing.md"})


async def test_server_runs_over_stdio():
    server_script = Path(mcp_server.__file__).resolve()

    async with MCPClient.stdio(sys.executable, [str(server_script)]) as client:
        tools = await client.list_tools()
        content = await client.read_resource("docs://documents/spec.txt")

    assert {tool.name for tool in tools} == {"read_document", "edit_document"}
    assert content == mcp_server.documents_db["spec.txt"]
