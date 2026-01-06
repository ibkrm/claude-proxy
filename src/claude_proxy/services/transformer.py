"""Request/response transformation between OpenAI and Claude formats."""

import time
import uuid
from typing import Any

from claude_proxy.core import get_settings
from claude_proxy.schemas.chat import (
    ChatCompletionChoice,
    ChatCompletionResponse,
    ChatCompletionUsage,
    ChatMessage,
)


class Transformer:
    """Transform requests and responses between OpenAI and Claude formats."""

    def __init__(self) -> None:
        """Initialize transformer with model mappings from settings."""
        self.settings = get_settings()
        # Build reverse mapping (OpenAI name -> Claude name)
        self.model_map: dict[str, str] = {
            "claude-4-5-sonnet": self.settings.models.claude_4_5_sonnet,
            "claude-4-5-opus": self.settings.models.claude_4_5_opus,
            "claude-4-5-haiku": self.settings.models.claude_4_5_haiku,
        }

    def transform_request_openai_to_claude(self, openai_request: dict[str, Any]) -> dict[str, Any]:
        """Transform OpenAI chat completion request to Claude format.

        Args:
            openai_request: OpenAI-format request dictionary

        Returns:
            Claude-format request dictionary
        """
        model = openai_request.get("model", "claude-4-5-sonnet")

        # Map model name
        claude_model = self.model_map.get(model, model)

        # Transform messages
        claude_messages = []
        system_message = None

        for msg in openai_request.get("messages", []):
            role = msg.get("role")
            content = msg.get("content", "")

            if role == "system":
                system_message = content
            else:
                claude_messages.append({"role": role, "content": content})

        claude_request: dict[str, Any] = {
            "model": claude_model,
            "messages": claude_messages,
            "max_tokens": openai_request.get("max_tokens", 4096),
        }

        if system_message:
            claude_request["system"] = system_message

        # Optional parameters
        if "temperature" in openai_request:
            claude_request["temperature"] = openai_request["temperature"]

        if "top_p" in openai_request:
            claude_request["top_p"] = openai_request["top_p"]

        if "stream" in openai_request:
            claude_request["stream"] = openai_request["stream"]

        return claude_request

    def transform_response_claude_to_openai(
        self, claude_response: dict[str, Any], original_model: str
    ) -> ChatCompletionResponse:
        """Transform Claude response to OpenAI format.

        Args:
            claude_response: Claude API response
            original_model: Original model name from request

        Returns:
            OpenAI-format chat completion response
        """
        # Extract content from Claude response
        content = ""
        if "content" in claude_response:
            if isinstance(claude_response["content"], list):
                content = "".join(
                    block.get("text", "")
                    for block in claude_response["content"]
                    if block.get("type") == "text"
                )
            else:
                content = claude_response["content"]

        # Extract usage
        usage_info = claude_response.get("usage", {})
        usage = ChatCompletionUsage(
            prompt_tokens=usage_info.get("input_tokens", 0),
            completion_tokens=usage_info.get("output_tokens", 0),
            total_tokens=usage_info.get("input_tokens", 0) + usage_info.get("output_tokens", 0),
        )

        # Create response
        response = ChatCompletionResponse(
            id=f"chatcmpl-{uuid.uuid4().hex[:24]}",
            created=int(time.time()),
            model=original_model,
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=ChatMessage(role="assistant", content=content),
                    finish_reason=claude_response.get("stop_reason", "stop"),
                )
            ],
            usage=usage,
        )

        return response

    def transform_stream_chunk_claude_to_openai(
        self, claude_chunk: dict[str, Any], original_model: str, chunk_id: str
    ) -> dict[str, Any]:
        """Transform Claude streaming chunk to OpenAI format.

        Args:
            claude_chunk: Claude streaming chunk
            original_model: Original model name from request
            chunk_id: Unique ID for this response stream

        Returns:
            OpenAI-format streaming chunk
        """
        # Extract delta text
        delta_text = ""
        if claude_chunk.get("type") == "content_block_delta":
            delta_text = claude_chunk.get("delta", {}).get("text", "")

        return {
            "id": chunk_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": original_model,
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": delta_text},
                    "finish_reason": None,
                }
            ],
        }

    def transform_stream_end_chunk(self, original_model: str, chunk_id: str) -> dict[str, Any]:
        """Create the final chunk in a stream.

        Args:
            original_model: Original model name from request
            chunk_id: Unique ID for this response stream

        Returns:
            OpenAI-format final streaming chunk
        """
        return {
            "id": chunk_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": original_model,
            "choices": [
                {
                    "index": 0,
                    "delta": {},
                    "finish_reason": "stop",
                }
            ],
        }
