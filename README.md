# Claude Proxy

A production-grade OpenAI-compatible proxy server powered by **Claude Agent SDK**. This proxy enables Claude to use tools, run commands, read/write files, and perform multi-step reasoning while maintaining OpenAI API compatibility.

## Features

- **Agent-Based Architecture**: Uses Claude Agent SDK for intelligent, tool-enabled responses
- **Tool Use Capabilities**: Claude can read files, write files, run bash commands, and more
- **Multi-Step Reasoning**: Agent can break down complex tasks and execute multiple steps
- **OpenAI-Compatible Endpoints**: Drop-in replacement for OpenAI API
- **Chat Completions**: Full support with streaming and non-streaming modes
- **Models Endpoint**: List available Claude models in OpenAI format
- **Production-Ready**: Structured logging, error handling, and retry logic
- **Configuration-Driven**: YAML and environment variable support
- **Fast & Modern**: Built with FastAPI, uv, and async Python

## What Makes This Different?

Unlike simple API proxies, this proxy runs **Claude as an agent** that can:

1. **Use Tools**: Read files, write files, execute bash commands
2. **Reason**: Break down complex requests into multiple steps
3. **Interact**: Work with your file system and environment
4. **Autonomy**: Make decisions about the best approach to complete tasks

## Installation

### Prerequisites

- Python 3.10 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- Claude Code CLI (automatically bundled with claude-agent-sdk)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd claude-proxy
```

2. Install dependencies:
```bash
make install
# or
uv sync --all-extras
```

3. Run the server:
```bash
make dev
# or for production
make run
```

## Configuration

The proxy uses a hierarchical configuration system:

1. **YAML defaults** (`config/settings.yaml`)
2. **Environment variables** (override YAML settings)
3. **Runtime settings** (code-level overrides)

### Configuration File

Edit `config/settings.yaml`:

```yaml
server:
  host: "0.0.0.0"
  port: 8000
  workers: 1
  reload: false

anthropic:
  api_key_env: "ANTHROPIC_API_KEY"
  base_url: "https://api.anthropic.com"
  timeout: 120
  max_retries: 3

models:
  claude_4_5_sonnet: "claude-sonnet-4-5-20250514"
  claude_4_5_opus: "claude-opus-4-5-20250514"
  claude_4_5_haiku: "claude-haiku-4-5-20250514"

logging:
  level: "INFO"
  format: "json"
  include_request_body: true
  include_response_body: false
  redact_headers: ["authorization", "x-api-key"]
```

### Environment Variables

Create a `.env` file:

```bash
# Required
ANTHROPIC_API_KEY=your_api_key_here

# Optional overrides
SERVER__HOST=127.0.0.1
SERVER__PORT=8000
LOGGING__LEVEL=DEBUG
LOGGING__FORMAT=console
```

## API Usage

### Chat Completions

**Endpoint**: `POST /v1/chat/completions`

#### Non-Streaming Request

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ANTHROPIC_API_KEY" \
  -d '{
    "model": "claude-4-5-sonnet",
    "messages": [
      {"role": "user", "content": "Hello, Claude!"}
    ],
    "max_tokens": 100
  }'
```

#### Streaming Request

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ANTHROPIC_API_KEY" \
  -d '{
    "model": "claude-4-5-sonnet",
    "messages": [
      {"role": "user", "content": "Count to 10"}
    ],
    "stream": true
  }'
```

### List Models

**Endpoint**: `GET /v1/models`

```bash
curl http://localhost:8000/v1/models
```

Response:
```json
{
  "object": "list",
  "data": [
    {
      "id": "claude-4-5-sonnet",
      "object": "model",
      "created": 1677610602,
      "owned_by": "anthropic"
    },
    {
      "id": "claude-4-5-haiku",
      "object": "model",
      "created": 1677610602,
      "owned_by": "anthropic"
    }
  ]
}
```

## Development

### Project Structure

```
claude-proxy/
├── src/
│   └── claude_proxy/
│       ├── api/              # API routes
│       │   ├── chat.py       # Chat completions endpoint
│       │   └── models.py     # Models list endpoint
│       ├── core/             # Core functionality
│       │   ├── config.py     # Configuration management
│       │   ├── exceptions.py # Custom exceptions
│       │   └── logging.py    # Structured logging
│       ├── schemas/          # Pydantic models
│       │   ├── chat.py       # Chat schemas
│       │   └── models.py     # Model schemas
│       ├── services/         # Business logic
│       │   ├── claude_client.py  # Claude API wrapper
│       │   └── transformer.py    # Format conversion
│       └── main.py           # FastAPI application
├── tests/                    # Test suite
├── config/                   # Configuration files
├── pyproject.toml           # uv project config
└── Makefile                 # Useful commands
```

### Available Commands

```bash
make dev       # Run development server with hot reload
make run       # Run production server
make test      # Run tests with coverage
make lint      # Run linter
make format    # Format code
make check     # Run linting and format checks
make clean     # Clean cache and build artifacts
```

### Running Tests

```bash
# Run all tests
make test

# Run specific test file
uv run pytest tests/test_chat_completions.py -v

# Run with coverage report
uv run pytest --cov=src/claude_proxy --cov-report=html
```

### Code Quality

The project uses:
- **ruff**: Linting and formatting
- **pytest**: Testing framework
- **structlog**: Structured logging

Format code:
```bash
make format
```

Check code quality:
```bash
make check
```

## Authentication

The proxy uses **pass-through authentication**:
- API keys from requests are forwarded to Anthropic
- No validation at the proxy level
- Set `ANTHROPIC_API_KEY` environment variable for the proxy to use

## Error Handling

All errors are returned in OpenAI-compatible format:

```json
{
  "error": {
    "message": "Error description",
    "type": "error_type",
    "code": "error_code"
  }
}
```

Error types:
- `authentication_error`: Invalid API key
- `rate_limit_error`: Rate limit exceeded
- `validation_error`: Invalid request
- `api_error`: Anthropic API error

## Logging

Structured JSON logging by default. Logs include:
- Request method, path, status, duration
- API calls to Anthropic with timing
- Errors with stack traces
- Request/response bodies (configurable)

View logs (development, console format):
```bash
LOGGING__FORMAT=console make dev
```

## Production Deployment

### Using Docker (example)

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY . .

RUN pip install uv
RUN uv sync --frozen --all-extras

ENV SERVER__HOST=0.0.0.0
ENV SERVER__PORT=8000
ENV SERVER__WORKERS=4

CMD ["uv", "run", "uvicorn", "claude_proxy.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Using systemd (example)

```ini
[Unit]
Description=Claude Proxy
After=network.target

[Service]
Type=exec
User=claude-proxy
WorkingDirectory=/opt/claude-proxy
Environment="ANTHROPIC_API_KEY=your_key"
ExecStart=/usr/local/bin/uv run uvicorn claude_proxy.main:app --host 0.0.0.0 --port 8000 --workers 4

[Install]
WantedBy=multi-user.target
```

## Model Mapping

The proxy maps OpenAI-style model names to Claude model IDs:

| OpenAI Name | Claude Model ID |
|-------------|-----------------|
| claude-4-5-sonnet | claude-sonnet-4-5-20250514 |
| claude-4-5-opus | claude-opus-4-5-20250514 |
| claude-4-5-haiku | claude-haiku-4-5-20250514 |

Customize mappings in `config/settings.yaml` under the `models` section.

## License

[Your License Here]

## Contributing

Contributions welcome! Please read `AGENTS.md` for AI agent guidelines.

> **Note:** The companion file `CLAUDE.md` contains only `@AGENTS.md`, allowing Claude Code to reference these instructions while maintaining compatibility with other AI agents.
