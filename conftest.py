"""
Pytest configuration and shared fixtures.

All fixtures that need to be shared across test modules go here.
pytest-asyncio is set to "auto" mode so individual test functions
don't need the @pytest.mark.asyncio decorator.
"""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import create_app

# ------------------------------------------------------------------
# pytest-asyncio configuration
# ------------------------------------------------------------------
# Tell pytest-asyncio to automatically handle async test functions.
pytest_plugins = ("pytest_asyncio",)


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    """
    Async test client for the FastAPI app.

    Uses ASGI transport — no real network connection, no database required
    for testing the API layer.
    """
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
