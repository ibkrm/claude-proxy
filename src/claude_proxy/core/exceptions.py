"""Custom exceptions for the Claude proxy."""


class ClaudeProxyError(Exception):
    """Base exception for all Claude proxy errors."""

    def __init__(self, message: str, type: str = "proxy_error", code: str | None = None):
        self.message = message
        self.type = type
        self.code = code
        super().__init__(message)


class ConfigurationError(ClaudeProxyError):
    """Configuration related errors."""

    def __init__(self, message: str):
        super().__init__(message, type="configuration_error", code="config_error")


class ValidationError(ClaudeProxyError):
    """Request validation errors."""

    def __init__(self, message: str):
        super().__init__(message, type="validation_error", code="validation_error")


class AnthropicAPIError(ClaudeProxyError):
    """Errors from Anthropic API."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        anthropic_type: str | None = None,
    ):
        self.status_code = status_code
        self.anthropic_type = anthropic_type
        super().__init__(message, type="api_error", code="anthropic_api_error")


class RateLimitError(ClaudeProxyError):
    """Rate limiting errors."""

    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message, type="rate_limit_error", code="rate_limit_exceeded")


class AuthenticationError(ClaudeProxyError):
    """Authentication errors."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, type="authentication_error", code="auth_failed")


class TransformationError(ClaudeProxyError):
    """Errors during request/response transformation."""

    def __init__(self, message: str):
        super().__init__(message, type="transformation_error", code="transform_error")
