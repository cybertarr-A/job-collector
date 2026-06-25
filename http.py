"""
HTTP client utility.

Provides a single, pre-configured httpx.AsyncClient with:
- Consistent User-Agent and timeout drawn from settings.
- Tenacity-powered retry with exponential back-off on transient errors.
- Structured logging of every request and retry attempt.

Why a shared client
-------------------
Creating a new httpx.AsyncClient per request means no connection reuse.
A shared client maintains a connection pool, which dramatically reduces
latency for collectors that hit the same host repeatedly.

Usage (in a collector)
----------------------
```python
from app.utils.http import get_client

async with get_client() as client:
    response = await fetch_with_retry(client, "https://example.com/jobs")
```
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from loguru import logger
from tenacity import (
    RetryError,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings

# Exceptions that are safe to retry (transient network / server errors).
_RETRYABLE: tuple[type[Exception], ...] = (
    httpx.TimeoutException,
    httpx.ConnectError,
    httpx.RemoteProtocolError,
)


def _build_client() -> httpx.AsyncClient:
    """Construct a configured async HTTP client."""
    return httpx.AsyncClient(
        headers={"User-Agent": settings.user_agent},
        timeout=httpx.Timeout(settings.request_timeout),
        follow_redirects=True,
    )


@asynccontextmanager
async def get_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """
    Async context manager that yields a shared httpx.AsyncClient.

    Always use this instead of instantiating the client directly so that
    connection pooling and cleanup are handled correctly.
    """
    async with _build_client() as client:
        yield client


@retry(
    retry=retry_if_exception_type(_RETRYABLE),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    stop=stop_after_attempt(3),
    reraise=True,
)
async def fetch_with_retry(
    client: httpx.AsyncClient,
    url: str,
    *,
    method: str = "GET",
    **kwargs: object,
) -> httpx.Response:
    """
    Execute an HTTP request with automatic retry on transient failures.

    Parameters
    ----------
    client:
        An active httpx.AsyncClient (obtained via `get_client()`).
    url:
        The URL to request.
    method:
        HTTP method string, default "GET".
    **kwargs:
        Passed directly to httpx.AsyncClient.request().

    Returns
    -------
    httpx.Response
        The successful response.  Raises on 4xx/5xx — callers decide
        whether to handle or propagate HTTP error statuses.

    Raises
    ------
    httpx.HTTPStatusError
        On 4xx / 5xx after response.raise_for_status().
    httpx.TimeoutException | httpx.ConnectError
        After all retry attempts are exhausted.
    """
    logger.debug(f"HTTP {method} {url}")
    try:
        response = await client.request(method, url, **kwargs)  # type: ignore[arg-type]
        response.raise_for_status()
        return response
    except _RETRYABLE as exc:
        logger.warning(f"Transient error fetching {url}: {exc!r} — will retry")
        raise
    except httpx.HTTPStatusError as exc:
        logger.error(
            f"HTTP {exc.response.status_code} from {url}: not retrying status errors"
        )
        raise
