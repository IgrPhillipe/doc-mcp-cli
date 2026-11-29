import copy
import sys
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from anthropic.types import Message

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import mcp_server  # noqa: E402
from core.claude import Claude  # noqa: E402
from mcp_client import MCPClient  # noqa: E402


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_documents():
    original = copy.deepcopy(mcp_server.documents_db)
    yield
    mcp_server.documents_db.clear()
    mcp_server.documents_db.update(original)


@pytest.fixture
async def doc_client():
    async with MCPClient(mcp_server.mcp) as client:
        yield client


def make_message(*blocks: dict, stop_reason: str = "end_turn") -> Message:
    return Message.model_validate(
        {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-5-5",
            "content": list(blocks),
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }
    )


def text_block(text: str) -> dict:
    return {"type": "text", "text": text}


def tool_use_block(tool_use_id: str, name: str, tool_input: dict) -> dict:
    return {"type": "tool_use", "id": tool_use_id, "name": name, "input": tool_input}


@pytest.fixture
def anthropic_client():
    client = AsyncMock()
    client.messages.create = AsyncMock()
    return client


@pytest.fixture
def claude(anthropic_client):
    return Claude(model="claude-opus-5-5", client=anthropic_client)
