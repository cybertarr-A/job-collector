"""
Database engine and session management.

Uses SQLAlchemy 2.x async API with asyncpg as the driver.

Why a single module for engine + session factory
-------------------------------------------------
Both objects are tightly coupled — the session factory is created from
the engine.  Keeping them together avoids circular imports and makes
the startup/teardown lifecycle explicit.

Connection pool settings
------------------------
- pool_size=10, max_overflow=20 are reasonable defaults for a
  single-instance deployment.  Tune via environment variables
  or a future Config extension once load patterns are known.
- pool_pre_ping=True detects stale connections before use, which
  is critical for long-running services behind load balancers.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings
from app.database.models import Base

# ------------------------------------------------------------------
# Engine
# ------------------------------------------------------------------
engine: AsyncEngine = create_async_engine(
    settings.database_url,
    echo=False,          # Set True only for query debugging; too noisy in prod.
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
)

# Supabase uses PostgreSQL, so this app works with Supabase when the
# DATABASE_URL is the asyncpg-style PostgreSQL URI and includes SSL.
# Example: postgresql+asyncpg://postgres:pass@<project>.supabase.co:5432/postgres?sslmode=require

# ------------------------------------------------------------------
# Session factory
# ------------------------------------------------------------------
AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,  # Avoid lazy-load errors after commit in async context.
    autoflush=False,
    autocommit=False,
)


# ------------------------------------------------------------------
# Dependency / context manager
# ------------------------------------------------------------------
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Yield a database session, committing on success and rolling back on error.

    Designed to be used as a FastAPI dependency or an async context manager.

    Example (FastAPI)
    -----------------
    ```python
    @router.get("/jobs")
    async def list_jobs(db: AsyncSession = Depends(get_session)):
        ...
    ```
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ------------------------------------------------------------------
# Schema helpers (used only in tests and CLI init commands)
# ------------------------------------------------------------------
async def create_tables() -> None:
    """Create all tables defined in the ORM models.  Not for production use."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables() -> None:
    """Drop all tables.  Test teardown only — never call in production."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
