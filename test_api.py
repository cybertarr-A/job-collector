"""
Tests: FastAPI endpoints.

Uses the ASGI test client from conftest.py — no real database or network.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestHealthEndpoint:
    async def test_health_returns_200(self, client: AsyncClient) -> None:
        response = await client.get("/")
        assert response.status_code == 200

    async def test_health_returns_correct_body(self, client: AsyncClient) -> None:
        response = await client.get("/")
        assert response.json() == {"status": "running"}


@pytest.mark.asyncio
class TestSourcesEndpoint:
    async def test_sources_returns_200(self, client: AsyncClient) -> None:
        response = await client.get("/jobs/sources")
        assert response.status_code == 200

    async def test_sources_returns_list(self, client: AsyncClient) -> None:
        response = await client.get("/jobs/sources")
        data = response.json()
        assert "sources" in data
        assert isinstance(data["sources"], list)


@pytest.mark.asyncio
class TestCollectEndpoint:
    async def test_collect_unknown_source_returns_404(self, client: AsyncClient) -> None:
        response = await client.post("/jobs/collect/nonexistent_source")
        assert response.status_code == 404

    async def test_collect_all_returns_list(self, client: AsyncClient) -> None:
        # With no collectors registered, should return an empty list, not 500.
        response = await client.post("/jobs/collect")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
