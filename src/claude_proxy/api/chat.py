"""Chat completions API endpoint."""

import json
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from claude_proxy.core import (
    AnthropicAPIError,
    AuthenticationError,
    ClaudeProxyError,
    RateLimitError,
    get_logger,
)
from claude_proxy.schemas.chat import ChatCompletionRequest, ChatCompletionResponse
from claude_proxy.services import ClaudeAgent, Transformer

router = APIRouter()
logger = get_logger(__name__)


@router.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def create_chat_completion(request: Request, openai_request: ChatCompletionRequest):
    """Create a chat completion using OpenAI-compatible format.

    Supports both streaming and non-streaming responses.
    """
    try:
        # Initialize transformer
        transformer = Transformer()

        # Transform request to Claude format
        claude_request = transformer.transform_request_openai_to_claude(openai_request.model_dump())

        logger.info(
            "Chat completion request",
            model=openai_request.model,
            stream=openai_request.stream,
            num_messages=len(openai_request.messages),
        )

        if openai_request.stream:
            return await _stream_completion(
                claude_request, openai_request.model, transformer, request
            )
        else:
            return await _non_stream_completion(claude_request, openai_request.model, transformer)

    except AuthenticationError as e:
        logger.error("Authentication failed", error=str(e))
        error_detail = {"error": {"message": str(e), "type": "authentication_error"}}
        raise HTTPException(status_code=401, detail=error_detail) from None

    except RateLimitError as e:
        logger.error("Rate limit exceeded", error=str(e))
        error_detail = {"error": {"message": str(e), "type": "rate_limit_error"}}
        raise HTTPException(status_code=429, detail=error_detail) from None

    except ClaudeProxyError as e:
        logger.error("Proxy error", error=str(e), error_type=e.type)
        error_detail = {"error": {"message": e.message, "type": e.type, "code": e.code}}
        raise HTTPException(status_code=400, detail=error_detail) from None

    except Exception as e:
        logger.exception("Unexpected error", error=str(e))
        error_detail = {"error": {"message": "Internal server error", "type": "internal_error"}}
        raise HTTPException(status_code=500, detail=error_detail) from None


async def _non_stream_completion(
    claude_request: dict[str, Any], original_model: str, transformer: Transformer
) -> ChatCompletionResponse:
    """Handle non-streaming completion.

    Args:
        claude_request: Transformed Claude request
        original_model: Original model name from request
        transformer: Transformer instance

    Returns:
        ChatCompletionResponse
    """
    agent = ClaudeAgent()

    try:
        # create_message is now an async generator, collect the single response
        async for response in agent.create_message(
            messages=claude_request["messages"],
            model=claude_request["model"],
            max_tokens=claude_request["max_tokens"],
            system=claude_request.get("system"),
            temperature=claude_request.get("temperature"),
            top_p=claude_request.get("top_p"),
            stream=False,
        ):
            # Transform response back to OpenAI format
            openai_response = transformer.transform_response_claude_to_openai(
                response, original_model
            )

            logger.info(
                "Chat completion success",
                model=original_model,
                prompt_tokens=openai_response.usage.prompt_tokens,
                completion_tokens=openai_response.usage.completion_tokens,
            )

            return openai_response

        # Should never reach here, but satisfy type checker
        raise AnthropicAPIError("No response received from agent")
    finally:
        await agent.close()


async def _stream_completion(
    claude_request: dict[str, Any], original_model: str, transformer: Transformer, request: Request
) -> StreamingResponse:
    """Handle streaming completion.

    Args:
        claude_request: Transformed Claude request
        original_model: Original model name from request
        transformer: Transformer instance
        request: FastAPI request object

    Returns:
        StreamingResponse with SSE format
    """

    async def stream_generator():
        """Generate SSE stream."""
        agent = ClaudeAgent()
        chunk_id = f"chatcmpl-{uuid.uuid4().hex[:24]}"

        try:
            try:
                # create_message is now an async generator
                async for chunk in agent.create_message(
                    messages=claude_request["messages"],
                    model=claude_request["model"],
                    max_tokens=claude_request["max_tokens"],
                    system=claude_request.get("system"),
                    temperature=claude_request.get("temperature"),
                    top_p=claude_request.get("top_p"),
                    stream=True,
                ):
                    openai_chunk = transformer.transform_stream_chunk_claude_to_openai(
                        chunk, original_model, chunk_id
                    )
                    yield f"data: {json.dumps(openai_chunk)}\n\n"

                # Send final chunk
                final_chunk = transformer.transform_stream_end_chunk(original_model, chunk_id)
                yield f"data: {json.dumps(final_chunk)}\n\n"
                yield "data: [DONE]\n\n"

                logger.info("Streaming completion success", model=original_model)

            except AuthenticationError as e:
                error_chunk = {
                    "error": {
                        "message": str(e),
                        "type": "authentication_error",
                        "code": "auth_failed",
                    }
                }
                yield f"data: {json.dumps(error_chunk)}\n\n"

            except RateLimitError as e:
                error_chunk = {
                    "error": {
                        "message": str(e),
                        "type": "rate_limit_error",
                        "code": "rate_limit_exceeded",
                    }
                }
                yield f"data: {json.dumps(error_chunk)}\n\n"

            except Exception as e:
                logger.exception("Streaming error", error=str(e))
                error_chunk = {
                    "error": {
                        "message": "Internal server error",
                        "type": "internal_error",
                    }
                }
                yield f"data: {json.dumps(error_chunk)}\n\n"
        finally:
            await agent.close()

    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
