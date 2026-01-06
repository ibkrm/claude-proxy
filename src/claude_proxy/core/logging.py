"""Structured logging configuration with structlog."""

import logging
import sys
from typing import Any

import structlog
from structlog.types import EventDict, Processor


def add_request_id(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """Add request_id if available."""
    return event_dict


def redact_headers(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """Redact sensitive headers from logs."""
    if "headers" in event_dict:
        headers = event_dict["headers"]
        if isinstance(headers, dict):
            redacted = {
                k: "***REDACTED***" for k in headers if k.lower() in ["authorization", "x-api-key"]
            }
            headers.update(redacted)
    return event_dict


def configure_logging(
    level: str = "INFO",
    format_type: str = "json",
    include_request_body: bool = True,
    include_response_body: bool = False,
    redact_headers_list: list[str] | None = None,
) -> None:
    """Configure structlog for the application.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
        format_type: Log format type ('json' or 'console')
        include_request_body: Whether to include request bodies in logs
        include_response_body: Whether to include response bodies in logs
        redact_headers_list: List of headers to redact
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Shared processors
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    if format_type == "json":
        # JSON format for production
        processors = shared_processors + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ]
        renderer = structlog.processors.JSONRenderer()
    else:
        # Console format for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True),
        ]
        renderer = None  # Console renderer handles output

    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    if format_type == "json":
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            structlog.stdlib.ProcessorFormatter(
                processor=renderer,
            )
        )
        # Clear existing handlers and add our custom one
        root_logger = logging.getLogger()
        root_logger.handlers.clear()
        root_logger.addHandler(handler)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance.

    Args:
        name: Logger name (typically __name__ of the module)

    Returns:
        Configured structlog logger
    """
    return structlog.get_logger(name)
