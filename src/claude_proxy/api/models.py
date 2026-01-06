"""Models list API endpoint."""

from fastapi import APIRouter

from claude_proxy.core import get_logger
from claude_proxy.schemas.models import Model, ModelsResponse

router = APIRouter()
logger = get_logger(__name__)


@router.get("/v1/models", response_model=ModelsResponse)
async def list_models():
    """List available models in OpenAI format.

    Returns configured Claude models mapped to OpenAI-style identifiers.
    """
    models = [
        Model(id="claude-4-5-sonnet", owned_by="anthropic"),
        Model(id="claude-4-5-opus", owned_by="anthropic"),
        Model(id="claude-4-5-haiku", owned_by="anthropic"),
    ]

    logger.info("Models listed", count=len(models))

    return ModelsResponse(data=models)
