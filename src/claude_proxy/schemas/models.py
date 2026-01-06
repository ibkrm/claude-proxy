"""Pydantic models for the models list API."""

from pydantic import BaseModel


class Model(BaseModel):
    """Model information in OpenAI format."""

    id: str
    object: str = "model"
    created: int = 1677610602
    owned_by: str = "anthropic"


class ModelsResponse(BaseModel):
    """OpenAI-compatible models list response."""

    object: str = "list"
    data: list[Model]
