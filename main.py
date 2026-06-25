"""
Application entry point.

Constructs and configures the FastAPI application.
Run with:
    uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from loguru import logger

from app.api.routes import health_router, jobs_router
from app.utils.logging import configure_logging


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.

    Startup: configure logging, validate config, log registered collectors.
    Shutdown: graceful cleanup (nothing needed at this milestone).

    Using lifespan instead of deprecated @app.on_event("startup") per
    FastAPI >= 0.93 recommendations.
    """
    # --- Startup ---
    configure_logging()
    logger.info("Job Collector starting up")

    # Import collectors here to trigger __init_subclass__ registration.
    # At this milestone there are none, but the import block is the right
    # pattern — add one import per collector module as they are implemented.
    # Example:
    #   from app.collectors import greenhouse  # noqa: F401
    from app.collectors import REGISTRY  # noqa: F401 — ensures package is loaded

    logger.info(f"Registered collectors: {sorted(REGISTRY.keys()) or 'none yet'}")

    yield

    # --- Shutdown ---
    logger.info("Job Collector shutting down")


def create_app() -> FastAPI:
    """
    Application factory.

    Returns a fully configured FastAPI instance.  Using a factory function
    (rather than a module-level `app`) makes testing straightforward — each
    test can call `create_app()` to get a fresh instance.
    """
    application = FastAPI(
        title="Job Collector",
        description="Extensible framework for collecting job postings from 50+ sources.",
        version="0.1.0",
        lifespan=lifespan,
    )

    application.include_router(health_router)
    application.include_router(jobs_router)

    return application


app: FastAPI = create_app()
