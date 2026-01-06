"""Main FastAPI application for Claude proxy."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from claude_proxy.api import chat_router, models_router
from claude_proxy.core import configure_logging, get_logger, get_settings
from claude_proxy.core.exceptions import ClaudeProxyError

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    settings = get_settings()

    # Configure logging
    configure_logging(
        level=settings.logging.level,
        format_type=settings.logging.format,
        include_request_body=settings.logging.include_request_body,
        include_response_body=settings.logging.include_response_body,
        redact_headers_list=settings.logging.redact_headers,
    )

    logger.info(
        "Starting Claude Proxy",
        version="0.1.0",
        host=settings.server.host,
        port=settings.server.port,
    )

    yield

    logger.info("Shutting down Claude Proxy")


# Create FastAPI app
app = FastAPI(
    title="Claude Proxy",
    description="OpenAI-compatible proxy for Claude API",
    version="0.1.0",
    lifespan=lifespan,
)

# Include routers
app.include_router(chat_router)
app.include_router(models_router)


# Exception handlers
@app.exception_handler(ClaudeProxyError)
async def claude_proxy_error_handler(request: Request, exc: ClaudeProxyError):
    """Handle custom ClaudeProxyError exceptions."""
    logger.error(
        "Claude proxy error",
        error_type=exc.type,
        error_code=exc.code,
        error_message=exc.message,
        path=request.url.path,
    )

    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "message": exc.message,
                "type": exc.type,
                "code": exc.code,
            }
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger.exception(
        "Unhandled exception",
        error_type=type(exc).__name__,
        error_message=str(exc),
        path=request.url.path,
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "message": "Internal server error",
                "type": "internal_error",
            }
        },
    )


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "claude-proxy"}


# Metrics endpoint (for Prometheus/Docker monitoring)
@app.get("/metrics")
async def metrics():
    """Basic metrics endpoint for monitoring probes."""
    return {
        "service": "claude-proxy",
        "status": "healthy",
        "message": "Metrics not implemented. Use application logs for monitoring.",
    }


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "claude-proxy",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "chat_completions": "/v1/chat/completions",
            "models": "/v1/models",
        },
    }


def main():
    """Run the application."""
    import uvicorn

    settings = get_settings()

    uvicorn.run(
        "claude_proxy.main:app",
        host=settings.server.host,
        port=settings.server.port,
        workers=settings.server.workers,
        reload=settings.server.reload,
        log_config=None,  # Use structlog instead
    )


if __name__ == "__main__":
    main()
