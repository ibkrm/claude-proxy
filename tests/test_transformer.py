"""Unit tests for the transformer service."""

from claude_proxy.services.transformer import Transformer


class TestTransformer:
    """Test suite for Transformer class."""

    def test_transform_request_openai_to_claude_basic(self):
        """Test basic OpenAI to Claude request transformation."""
        transformer = Transformer()

        openai_request = {
            "model": "claude-4-5-sonnet",
            "messages": [
                {"role": "user", "content": "Hello!"},
            ],
            "max_tokens": 100,
        }

        claude_request = transformer.transform_request_openai_to_claude(openai_request)

        assert claude_request["model"] == "claude-sonnet-4-5-20250514"
        assert claude_request["messages"] == [{"role": "user", "content": "Hello!"}]
        assert claude_request["max_tokens"] == 100

    def test_transform_request_with_system_message(self):
        """Test transformation with system message."""
        transformer = Transformer()

        openai_request = {
            "model": "claude-4-5-sonnet",
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Hello!"},
            ],
            "max_tokens": 100,
        }

        claude_request = transformer.transform_request_openai_to_claude(openai_request)

        assert claude_request["system"] == "You are a helpful assistant."
        assert len(claude_request["messages"]) == 1
        assert claude_request["messages"][0]["role"] == "user"

    def test_transform_request_with_temperature(self):
        """Test transformation with temperature parameter."""
        transformer = Transformer()

        openai_request = {
            "model": "claude-4-5-haiku",
            "messages": [{"role": "user", "content": "Test"}],
            "temperature": 0.5,
            "max_tokens": 100,
        }

        claude_request = transformer.transform_request_openai_to_claude(openai_request)

        assert claude_request["temperature"] == 0.5

    def test_transform_request_with_top_p(self):
        """Test transformation with top_p parameter."""
        transformer = Transformer()

        openai_request = {
            "model": "claude-4-5-opus",
            "messages": [{"role": "user", "content": "Test"}],
            "top_p": 0.9,
            "max_tokens": 100,
        }

        claude_request = transformer.transform_request_openai_to_claude(openai_request)

        assert claude_request["top_p"] == 0.9

    def test_transform_response_claude_to_openai(self):
        """Test Claude to OpenAI response transformation."""
        transformer = Transformer()

        claude_response = {
            "id": "msg-123",
            "content": [{"type": "text", "text": "Hello!"}],
            "model": "claude-sonnet-4-5-20250514",
            "stop_reason": "end_turn",
            "usage": {"input_tokens": 10, "output_tokens": 5},
        }

        openai_response = transformer.transform_response_claude_to_openai(
            claude_response, "claude-4-5-sonnet"
        )

        assert openai_response.model == "claude-4-5-sonnet"
        assert openai_response.choices[0].message.content == "Hello!"
        assert openai_response.choices[0].finish_reason == "end_turn"
        assert openai_response.usage.prompt_tokens == 10
        assert openai_response.usage.completion_tokens == 5
        assert openai_response.usage.total_tokens == 15

    def test_transform_response_with_list_content(self):
        """Test transformation with list content format."""
        transformer = Transformer()

        claude_response = {
            "id": "msg-456",
            "content": [
                {"type": "text", "text": "Part 1"},
                {"type": "text", "text": "Part 2"},
            ],
            "model": "claude-sonnet-4-5-20250514",
            "stop_reason": "end_turn",
            "usage": {"input_tokens": 5, "output_tokens": 10},
        }

        openai_response = transformer.transform_response_claude_to_openai(
            claude_response, "claude-4-5-sonnet"
        )

        assert openai_response.choices[0].message.content == "Part 1Part 2"

    def test_transform_stream_chunk(self):
        """Test streaming chunk transformation."""
        transformer = Transformer()

        claude_chunk = {
            "type": "content_block_delta",
            "delta": {"type": "text_delta", "text": "Hello"},
        }

        openai_chunk = transformer.transform_stream_chunk_claude_to_openai(
            claude_chunk, "claude-4-5-sonnet", "chatcmpl-123"
        )

        assert openai_chunk["id"] == "chatcmpl-123"
        assert openai_chunk["model"] == "claude-4-5-sonnet"
        assert openai_chunk["object"] == "chat.completion.chunk"
        assert openai_chunk["choices"][0]["delta"]["content"] == "Hello"

    def test_transform_stream_end_chunk(self):
        """Test final streaming chunk transformation."""
        transformer = Transformer()

        final_chunk = transformer.transform_stream_end_chunk("claude-4-5-haiku", "chatcmpl-456")

        assert final_chunk["id"] == "chatcmpl-456"
        assert final_chunk["model"] == "claude-4-5-haiku"
        assert final_chunk["choices"][0]["finish_reason"] == "stop"
        assert final_chunk["choices"][0]["delta"] == {}

    def test_model_mapping(self):
        """Test that model names are correctly mapped."""
        transformer = Transformer()

        # Test sonnet mapping
        openai_request = {
            "model": "claude-4-5-sonnet",
            "messages": [{"role": "user", "content": "Test"}],
            "max_tokens": 100,
        }
        claude_request = transformer.transform_request_openai_to_claude(openai_request)
        assert claude_request["model"] == "claude-sonnet-4-5-20250514"

        # Test haiku mapping
        openai_request["model"] = "claude-4-5-haiku"
        claude_request = transformer.transform_request_openai_to_claude(openai_request)
        assert claude_request["model"] == "claude-haiku-4-5-20250514"

        # Test opus mapping
        openai_request["model"] = "claude-4-5-opus"
        claude_request = transformer.transform_request_openai_to_claude(openai_request)
        assert claude_request["model"] == "claude-opus-4-5-20250514"
