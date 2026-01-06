"""Test fixtures and configuration."""

from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient

from claude_proxy.main import app


@pytest.fixture
def mock_api_key(monkeypatch) -> None:
    """Set a mock API key for testing."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-api-key-12345")


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Create an async test client for the FastAPI app."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_openai_request():
    """Sample OpenAI chat completion request."""
    return {
        "model": "claude-4-5-sonnet",
        "messages": [
            {"role": "user", "content": "Hello, Claude!"},
            {"role": "assistant", "content": "Hello! How can I help you?"},
            {"role": "user", "content": "What's 2+2?"},
        ],
        "temperature": 0.7,
        "max_tokens": 100,
        "stream": False,
    }


@pytest.fixture
def sample_claude_response():
    """Sample Claude API response."""
    return {
        "id": "msg-123",
        "type": "message",
        "role": "assistant",
        "content": [
            {
                "type": "text",
                "text": "2+2 equals 4.",
            }
        ],
        "model": "claude-sonnet-4-5-20250514",
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {
            "input_tokens": 25,
            "output_tokens": 10,
        },
    }


@pytest.fixture
def sample_claude_stream_events():
    """Sample Claude streaming events."""
    return [
        {
            "type": "content_block_start",
            "index": 0,
            "content_block": {"type": "text", "text": ""},
        },
        {
            "type": "content_block_delta",
            "index": 0,
            "delta": {"type": "text_delta", "text": "2+2"},
        },
        {
            "type": "content_block_delta",
            "index": 0,
            "delta": {"type": "text_delta", "text": " equals"},
        },
        {
            "type": "content_block_delta",
            "index": 0,
            "delta": {"type": "text_delta", "text": " 4."},
        },
        {
            "type": "content_block_stop",
            "index": 0,
        },
        {
            "type": "message_stop",
        },
    ]
