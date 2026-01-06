"""Claude Agent SDK wrapper for agent-based proxy."""

from collections.abc import AsyncIterator
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, query
from claude_agent_sdk._errors import ClaudeSDKError, ProcessError

from claude_proxy.core import (
    AnthropicAPIError,
    get_logger,
    get_settings,
)

logger = get_logger(__name__)


class ClaudeAgent:
    """Wrapper for Claude Agent SDK with tool use and multi-step reasoning."""

    def __init__(self) -> None:
        """Initialize Claude agent with settings."""
        self.settings = get_settings()

        # The SDK uses Claude Code CLI, no API key needed for basic operations
        # API key can be set via environment variable for Claude Code
        logger.info("Claude Agent initialized")

    async def create_message(
        self,
        messages: list[dict[str, Any]],
        model: str,
        max_tokens: int,  # noqa: ARG002 - Parameter kept for API compatibility
        system: str | None = None,
        temperature: float | None = None,  # noqa: ARG002
        top_p: float | None = None,  # noqa: ARG002
        stream: bool = False,
        allowed_tools: list[str] | None = None,
        working_dir: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """Create a message using Claude Agent SDK.

        The agent can use tools, run commands, and perform multi-step reasoning.

        This is an async generator that yields response chunks.
        - If stream=True: Yields individual chunks as they arrive
        - If stream=False: Yields a single complete response at the end

        Args:
            messages: List of message dictionaries
            model: Model identifier (passed to agent as context)
            max_tokens: Maximum tokens to generate
            system: Optional system prompt
            temperature: Optional sampling temperature
            top_p: Optional nucleus sampling parameter
            stream: Whether to stream the response (yield chunks as they arrive)
            allowed_tools: List of tools the agent can use (e.g., ["Read", "Write", "Bash"])
            working_dir: Working directory for file operations

        Yields:
            Response dictionaries (streaming chunks or complete response)

        Raises:
            AnthropicAPIError: For SDK errors
            ConfigurationError: For configuration issues
        """
        try:
            # Combine all messages into a single prompt
            prompt = self._messages_to_prompt(messages, system)

            # Configure agent options
            options = ClaudeAgentOptions(
                system_prompt=system or "",
                max_turns=10,  # Allow multi-step reasoning
            )

            # Add tools if specified
            if allowed_tools:
                options = ClaudeAgentOptions(
                    system_prompt=system or "",
                    max_turns=10,
                    allowed_tools=allowed_tools,
                )

            # Set working directory if provided
            if working_dir:
                from pathlib import Path

                options = ClaudeAgentOptions(
                    system_prompt=system or "",
                    max_turns=10,
                    allowed_tools=allowed_tools if allowed_tools else None,
                    cwd=Path(working_dir),
                )

            logger.info(
                "Agent query initiated",
                model=model,
                tools_enabled=allowed_tools is not None,
                tools=allowed_tools or [],
            )

            if stream:
                # Stream mode: yield chunks as they arrive
                async for chunk in self._create_streaming_response(prompt, options, model):
                    yield chunk
            else:
                # Non-streaming: collect and yield complete response
                response = await self._create_response(prompt, options, model)
                yield response

        except ClaudeSDKError as e:
            logger.error("Claude SDK error", error=str(e), error_type=type(e).__name__)
            raise AnthropicAPIError(f"Claude Agent SDK error: {e}") from None

        except Exception as e:
            logger.exception("Unexpected error in agent", error=str(e))
            raise AnthropicAPIError(f"Unexpected error: {e}") from None

    async def _create_response(
        self, prompt: str, options: ClaudeAgentOptions, model: str
    ) -> dict[str, Any]:
        """Create a non-streaming agent response.

        Args:
            prompt: User prompt
            options: Agent options
            model: Model identifier

        Returns:
            Response dictionary in Claude-like format
        """
        response_text = ""
        usage_stats = {"input_tokens": 0, "output_tokens": 0}

        try:
            # Query the agent
            async for message in query(prompt=prompt, options=options):
                # Process different message types
                if hasattr(message, "content"):
                    for block in message.content:
                        if hasattr(block, "text"):
                            response_text += block.text
                elif hasattr(message, "text"):
                    response_text += message.text
                elif isinstance(message, str):
                    response_text += message

                # Track usage (SDK may not provide this, so we estimate)
                usage_stats["input_tokens"] += len(prompt.split())
                usage_stats["output_tokens"] += len(response_text.split())

            logger.info(
                "Agent response completed",
                model=model,
                output_length=len(response_text),
            )

            # Return in Claude-like format for compatibility with transformer
            return {
                "id": f"agent-{id(self)}",
                "type": "message",
                "role": "assistant",
                "content": [{"type": "text", "text": response_text}],
                "model": model,
                "stop_reason": "end_turn",
                "usage": {
                    "input_tokens": usage_stats["input_tokens"],
                    "output_tokens": usage_stats["output_tokens"],
                },
            }

        except ProcessError as e:
            logger.error("Agent process error", exit_code=e.exit_code, error=str(e))
            raise AnthropicAPIError(
                f"Agent process failed with exit code {e.exit_code}",
                anthropic_type="process_error",
            ) from e

    def _create_streaming_response(
        self, prompt: str, options: ClaudeAgentOptions, model: str
    ) -> AsyncIterator[dict[str, Any]]:
        """Create a streaming agent response.

        Args:
            prompt: User prompt
            options: Agent options
            model: Model identifier

        Yields:
            Streaming event dictionaries
        """
        # Return the query async iterator directly
        # and transform messages on-the-fly
        return self._transform_stream(query(prompt=prompt, options=options), model)

    async def _transform_stream(
        self,
        stream: AsyncIterator,
        model: str,  # noqa: ARG002
    ) -> AsyncIterator[dict[str, Any]]:
        """Transform SDK stream to our format.

        Args:
            stream: The SDK async iterator
            model: Model identifier

        Yields:
            Transformed streaming event dictionaries
        """
        try:
            async for message in stream:
                # Process different message types from SDK
                if hasattr(message, "content"):
                    for block in message.content:
                        if hasattr(block, "text"):
                            yield {
                                "type": "content_block_delta",
                                "delta": {"type": "text_delta", "text": block.text},
                            }
                elif hasattr(message, "text"):
                    yield {
                        "type": "content_block_delta",
                        "delta": {"type": "text_delta", "text": message.text},
                    }
                elif isinstance(message, str):
                    yield {
                        "type": "content_block_delta",
                        "delta": {"type": "text_delta", "text": message},
                    }

                # Yield message_end event for each SDK message
                yield {"type": "message_stop"}

        except ProcessError as e:
            logger.error("Agent process error in stream", exit_code=e.exit_code, error=str(e))
            yield {"type": "error", "error": {"message": str(e), "type": "process_error"}}

        except Exception as e:
            logger.exception("Stream transformation error", error=str(e))
            yield {"type": "error", "error": {"message": str(e), "type": "stream_error"}}

    def _messages_to_prompt(self, messages: list[dict[str, Any]], system: str | None = None) -> str:
        """Convert OpenAI-style messages to a single prompt.

        Args:
            messages: List of message dictionaries
            system: Optional system message

        Returns:
            Combined prompt string
        """
        parts = []

        if system:
            parts.append(f"System: {system}")

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            parts.append(f"{role.capitalize()}: {content}")

        return "\n\n".join(parts)

    async def close(self) -> None:
        """Clean up resources."""
        logger.debug("Agent resources cleaned up")
