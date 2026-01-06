"""Configuration management with YAML and environment variable support."""

import os
from pathlib import Path

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ServerConfig(BaseModel):
    """Server configuration."""

    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    reload: bool = False


class AnthropicConfig(BaseModel):
    """Anthropic API configuration."""

    api_key_env: str = "ANTHROPIC_API_KEY"
    base_url: str = "https://api.anthropic.com"
    timeout: int = 120
    max_retries: int = 3
    retry_on_timeout: bool = True


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: str = "INFO"
    format: str = "json"
    include_request_body: bool = True
    include_response_body: bool = False
    redact_headers: list[str] = ["authorization", "x-api-key"]


class ModelsConfig(BaseModel):
    """Model name mappings."""

    claude_4_5_sonnet: str = "claude-sonnet-4-5-20250514"
    claude_4_5_opus: str = "claude-opus-4-5-20250514"
    claude_4_5_haiku: str = "claude-haiku-4-5-20250514"


class Settings(BaseSettings):
    """Application settings with hierarchy: YAML defaults → env vars → overrides."""

    model_config = SettingsConfigDict(
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    server: ServerConfig = Field(default_factory=ServerConfig)
    anthropic: AnthropicConfig = Field(default_factory=AnthropicConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    models: ModelsConfig = Field(default_factory=ModelsConfig)

    @classmethod
    def from_yaml(cls, config_path: str | Path) -> "Settings":
        """Load settings from YAML file with environment variable fallback."""
        config_path = Path(config_path)

        if not config_path.exists():
            return cls()

        with open(config_path) as f:
            yaml_data = yaml.safe_load(f) or {}

        return cls(**yaml_data)

    def get_anthropic_api_key(self) -> str | None:
        """Get Anthropic API key from environment."""
        api_key_env = self.anthropic.api_key_env
        return os.getenv(api_key_env)


# Global settings instance
_settings: Settings | None = None


def get_settings(config_path: str | Path | None = None) -> Settings:
    """Get or create global settings instance."""
    global _settings

    if _settings is None:
        if config_path:
            _settings = Settings.from_yaml(config_path)
        else:
            # Try default config locations
            default_paths = [
                "config/settings.yaml",
                "config/settings.yml",
                "settings.yaml",
                "settings.yml",
            ]

            for path in default_paths:
                if Path(path).exists():
                    _settings = Settings.from_yaml(path)
                    break

            if _settings is None:
                _settings = Settings()

    return _settings


def reload_settings(config_path: str | Path | None = None) -> Settings:
    """Force reload settings from file."""
    global _settings
    _settings = None
    return get_settings(config_path)
