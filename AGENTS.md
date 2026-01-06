# AGENTS.md

A simple, open format for guiding coding agents working on the claude-proxy project.

> **Note:** A companion file `CLAUDE.md` exists containing only `@AGENTS.md`. This allows Claude Code (the CLI tool) to reference these instructions while maintaining compatibility with other AI agents that read AGENTS.md directly (Cursor, Aider, etc.).

## Project Overview

Claude Proxy is a production-grade OpenAI-compatible proxy server that routes requests to Claude via the Claude Agent SDK. It enables AI agents to use tools, run commands, and perform multi-step reasoning behind a standard OpenAI API interface.

**Key Design Decision**: This proxy uses the `claude-agent-sdk` (not the `anthropic` package), meaning the proxy itself is an agent-based system with tool use capabilities.

## Architecture

- **Layered structure** (not domain-based):
  - `api/` - FastAPI endpoints (chat completions, models)
  - `core/` - Configuration, errors, logging
  - `schemas/` - Pydantic models for requests/responses
  - `services/` - Claude Agent SDK wrapper and format transformers

- **Service patterns**:
  - `ClaudeAgent` - Wrapper around SDK `query()` function, returns async generator
  - `Transformer` - Bidirectional OpenAI ↔ Claude format conversion

## Setup Commands

### Prerequisites
- Python 3.10+
- uv package manager (required)

### Installation
```bash
uv sync
```

### Development Server
```bash
make dev
# Or with custom host/port:
make dev HOST=127.0.0.1 PORT=3000
```

### Production Server
```bash
make run
```

### Testing
```bash
make test          # Run all tests with coverage
make test-verbose  # Verbose mode
```

### Linting & Formatting
```bash
make lint          # Run ruff checks
make format        # Format code with ruff
make check         # Run both linting and type checks
```

## Code Style

- **Python 3.10+** with strict type annotations
- **Ruff** for linting and formatting (configured in `pyproject.toml`)
- **Line length**: 100 characters
- **Imports**: Organized with isort (stdlib → third-party → local)
- **Type hints**: Required on all function signatures
- **Async/await**: Used extensively - I/O operations must be async

### Critical: Auto-Linting Required

**ALL AGENTS MUST AUTO-LINT CODE AFTER MODIFYING FILES**

After editing any `.py` file:
```bash
uv run ruff format <file>
uv run ruff check --fix <file>
```

Or use the provided script:
```bash
python3 scripts/agent_write.py <file_path> <content>
```

Git hooks are installed to enforce this - commits with unformatted code will be rejected.

## Key Conventions

### 1. Async Generators for Streaming

The `ClaudeAgent.create_message()` method is an **async generator** that always yields:

```python
# ✅ CORRECT - Use async for
async for response in agent.create_message(..., stream=False):
    return response

# ✅ CORRECT - Streaming
async for chunk in agent.create_message(..., stream=True):
    yield chunk

# ❌ WRONG - Never await the generator
response = await agent.create_message(...)  # WRONG!
```

### 2. Configuration Hierarchy

Settings are loaded in this order (later overrides earlier):
1. `config/settings.yaml` defaults
2. Environment variables (use `__` for nested keys, e.g., `SERVER__HOST`)
3. Runtime overrides

Example env vars:
```bash
export SERVER__HOST=127.0.0.1
export SERVER__PORT=3000
export ANTHROPIC__API_KEY_ENV=ANTHROPIC_API_KEY
```

### 3. Error Handling

- Use custom exceptions from `claude_proxy.core`
- All errors returned in OpenAI-compatible format
- Log with structured data (use `logger.info()`, `logger.error()` with kwargs)

```python
from claude_proxy.core import AnthropicAPIError

raise AnthropicAPIError(
    "Failed to process request",
    anthropic_type="api_error"
)
```

### 4. File Organization

- Keep layered architecture - don't cross layers
- API endpoints in `api/` should be thin - delegate to services
- Business logic in `services/`
- Models/schemas in `schemas/`

### 5. Testing

- Use `pytest` with `pytest-asyncio`
- Test fixtures in `tests/conftest.py`
- Async tests must use `async def test_*()` and `pytest.mark.asyncio`
- Target coverage: 80%+

## Testing Instructions

1. **Before committing**:
   ```bash
   make test
   make lint
   ```

2. **Run specific test**:
   ```bash
   uv run pytest tests/test_chat_completions.py -v
   ```

3. **Run with coverage**:
   ```bash
   uv run pytest --cov=src/claude_proxy --cov-report=html
   open htmlcov/index.html
   ```

4. **Integration tests** require real Claude API key:
   ```bash
   export ANTHROPIC_API_KEY=sk-ant-...
   uv run pytest tests/integration/
   ```

## Important Notes

### Claude Agent SDK Integration

- The SDK uses Claude Code CLI under the hood
- No direct API key management in code (uses CLI's auth)
- Agents can use tools: Read, Write, Bash, etc.
- Multi-step reasoning via `max_turns` parameter (default: 10)

### Streaming Implementation

Streaming is implemented via async generators:
1. Agent SDK's `query()` returns async generator
2. `_transform_stream()` converts SDK messages to our format
3. API layer formats as SSE (Server-Sent Events)

Common issues:
- **Error**: "async_generator can't be used in 'await' expression"
  - **Fix**: Don't await, use `async for` to iterate
- **Error**: "'async for' requires an object with __aiter__ method, got coroutine"
  - **Fix**: Make the function an async generator, not async def

### Model Mapping

OpenAI model names → Claude models:
- `claude-4-5-sonnet` → `claude-sonnet-4-5-20250514`
- `claude-4-5-opus` → `claude-opus-4-5-20250514`
- `claude-4-5-haiku` → `claude-haiku-4-5-20250514`

Mappings are in `Transformer.model_map` and `config/settings.yaml`.

### Files to Ignore

- `src/claude_proxy/services/claude_client.py` - Old implementation, replaced by `claude_agent.py`
- Test fixtures may have `ARG002` ruff warnings (allowed in config)

## Makefile Targets

The Makefile provides useful commands with sensible defaults:

```bash
make dev        # Start dev server (HOST=0.0.0.0, PORT=8000)
make run        # Start production server
make test       # Run tests
make lint       # Run ruff linter
make format     # Format code
make check      # Run linting and type checks
make install    # Install dependencies
make clean      # Clean cache and build artifacts
```

All variables can be overridden:
```bash
make dev HOST=127.0.0.1 PORT=3000 WORKERS=2
```

## Security Considerations

- Never commit API keys or secrets
- Use environment variables for sensitive config
- Validate all user input with Pydantic models
- Sanitize error messages (don't leak internals)
- Log security-relevant events (auth failures, etc.)

## Debugging Tips

1. **Enable debug logging**:
   ```bash
   export LOGGING__LEVEL=DEBUG
   make dev
   ```

2. **Check logs**:
   ```bash
   tail -f /tmp/uvicorn.log
   ```

3. **Test endpoints manually**:
   ```bash
   # Models
   curl http://localhost:8000/v1/models

   # Non-streaming
   curl -X POST http://localhost:8000/v1/chat/completions \
     -H "Content-Type: application/json" \
     -d '{"model": "claude-4-5-sonnet", "messages": [{"role": "user", "content": "Hello"}]}'

   # Streaming
   curl -X POST http://localhost:8000/v1/chat/completions \
     -H "Content-Type: application/json" \
     -d '{"model": "claude-4-5-sonnet", "messages": [{"role": "user", "content": "Hello"}], "stream": true}'
   ```

## Common Tasks

### Add a new model mapping

1. Update `config/settings.yaml`:
   ```yaml
   models:
     new_model: "claude-model-id"
   ```

2. Update `Transformer.model_map` in `src/claude_proxy/services/transformer.py`

### Add a new endpoint

1. Create route file in `src/claude_proxy/api/`
2. Register in `src/claude_proxy/main.py`
3. Add Pydantic models in `src/claude_proxy/schemas/`
4. Add tests in `tests/`

### Modify request/response transformation

Edit `src/claude_proxy/services/transformer.py`:
- `transform_request_openai_to_claude()` - Request conversion
- `transform_response_claude_to_openai()` - Response conversion
- `transform_stream_chunk_claude_to_openai()` - Streaming chunks

## Getting Help

- Check `README.md` for user-facing documentation
- Check `config/settings.yaml` for all configuration options
- Review test files for usage examples
- Run `make help` or check `Makefile` for available commands
