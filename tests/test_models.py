"""Tests for models endpoint."""

import pytest


class TestModelsEndpoint:
    """Test suite for models list endpoint."""

    @pytest.mark.asyncio
    async def test_list_models_returns_correct_format(self, client):
        """Test that /v1/models returns OpenAI-compatible format."""
        response = await client.get("/v1/models")

        assert response.status_code == 200
        data = response.json()

        assert "object" in data
        assert data["object"] == "list"
        assert "data" in data
        assert isinstance(data["data"], list)

    @pytest.mark.asyncio
    async def test_list_models_includes_expected_models(self, client):
        """Test that all expected models are present."""
        response = await client.get("/v1/models")

        data = response.json()
        model_ids = [m["id"] for m in data["data"]]

        assert "claude-4-5-sonnet" in model_ids
        assert "claude-4-5-haiku" in model_ids
        assert "claude-4-5-opus" in model_ids

    @pytest.mark.asyncio
    async def test_list_models_each_model_has_required_fields(self, client):
        """Test that each model has all required fields."""
        response = await client.get("/v1/models")

        data = response.json()

        for model in data["data"]:
            assert "id" in model
            assert "object" in model
            assert model["object"] == "model"
            assert "created" in model
            assert "owned_by" in model

    @pytest.mark.asyncio
    async def test_list_models_owned_by_anthropic(self, client):
        """Test that models are marked as owned by anthropic."""
        response = await client.get("/v1/models")

        data = response.json()

        for model in data["data"]:
            assert model["owned_by"] == "anthropic"

    @pytest.mark.asyncio
    async def test_list_models_count(self, client):
        """Test that we have exactly 3 models."""
        response = await client.get("/v1/models")

        data = response.json()
        assert len(data["data"]) == 3
