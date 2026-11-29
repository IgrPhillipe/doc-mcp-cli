import pytest

import mcp_server
from core.chat import REFUSAL_MESSAGE
from core.cli_chat import CliChat, CommandError
from tests.conftest import make_message, text_block, tool_use_block

pytestmark = pytest.mark.anyio


@pytest.fixture
def chat(doc_client, claude):
    return CliChat(doc_client=doc_client, clients={"doc_client": doc_client}, claude_service=claude)


async def test_plain_query_returns_text_and_sends_tools(chat, anthropic_client):
    anthropic_client.messages.create.return_value = make_message(text_block("Hello!"))

    assert await chat.run("hi") == "Hello!"

    kwargs = anthropic_client.messages.create.await_args.kwargs
    assert kwargs["model"] == "claude-opus-5-5"
    assert {tool["name"] for tool in kwargs["tools"]} == {"read_document", "edit_document"}
    assert "temperature" not in kwargs
    assert "thinking" not in kwargs


async def test_mention_adds_document_to_prompt(chat, anthropic_client):
    anthropic_client.messages.create.return_value = make_message(text_block("A tower."))

    await chat.run("What is @report.pdf about?")

    prompt = chat.messages[0]["content"]
    assert '<document id="report.pdf">' in prompt
    assert mcp_server.documents_db["report.pdf"] in prompt


async def test_tool_use_loop_edits_document(chat, anthropic_client):
    anthropic_client.messages.create.side_effect = [
        make_message(
            text_block("Updating the report."),
            tool_use_block(
                "toolu_1",
                "edit_document",
                {"document_id": "report.pdf", "old_content": "20m", "new_content": "30m"},
            ),
            stop_reason="tool_use",
        ),
        make_message(text_block("Done.")),
    ]

    assert await chat.run("Change the tower height to 30m") == "Done."

    assert "30m condenser tower" in mcp_server.documents_db["report.pdf"]
    tool_result = chat.messages[2]["content"][0]
    assert tool_result["type"] == "tool_result"
    assert tool_result["tool_use_id"] == "toolu_1"
    assert tool_result["is_error"] is False
    assert anthropic_client.messages.create.await_count == 2


async def test_tool_errors_are_returned_to_claude(chat, anthropic_client):
    anthropic_client.messages.create.side_effect = [
        make_message(
            tool_use_block("toolu_1", "read_document", {"document_id": "missing.md"}),
            tool_use_block("toolu_2", "delete_everything", {}),
            stop_reason="tool_use",
        ),
        make_message(text_block("That document does not exist.")),
    ]

    await chat.run("Read missing.md")

    results = chat.messages[2]["content"]
    assert [result["is_error"] for result in results] == [True, True]
    assert "missing.md not found" in results[0]["content"]
    assert "delete_everything" in results[1]["content"]


async def test_refusal_returns_message(chat, anthropic_client):
    anthropic_client.messages.create.return_value = make_message(stop_reason="refusal")

    assert await chat.run("hi") == REFUSAL_MESSAGE


@pytest.mark.parametrize("command", ["format_document", "summarize_document"])
async def test_slash_command_sends_server_prompt(chat, anthropic_client, command):
    anthropic_client.messages.create.return_value = make_message(text_block("ok"))

    await chat.run(f"/{command} plan.md")

    first = chat.messages[0]
    assert first["role"] == "user"
    assert "plan.md" in first["content"]


@pytest.mark.parametrize(
    ("query", "message"),
    [
        ("/unknown plan.md", "Unknown command: /unknown"),
        ("/summarize_document", "Usage: /summarize_document <document_id>"),
    ],
)
async def test_bad_slash_command_raises_without_calling_claude(
    chat, anthropic_client, query, message
):
    with pytest.raises(CommandError, match=message):
        await chat.run(query)

    anthropic_client.messages.create.assert_not_awaited()
    assert chat.messages == []
