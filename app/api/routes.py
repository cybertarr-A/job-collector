"""
API routers.

Registered on the FastAPI app in main.py.  Each router group is its own
module so adding new endpoint groups doesn't bloat a single file.

Health check
------------
GET /  →  {"status": "running"}
A dependency-free probe — no database call — so it can be used as both
a Kubernetes liveness probe and a quick smoke test.

Jobs
----
GET /jobs  →  paginated list of persisted job records.
POST /jobs/collect/{source}  →  trigger a single collector run.
POST /jobs/collect  →  trigger all registered collectors.
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from loguru import logger
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors import REGISTRY
from app.database.db import get_session
from app.services.job_service import JobService

# ------------------------------------------------------------------
# Health router
# ------------------------------------------------------------------
health_router = APIRouter(tags=["health"])


@health_router.get("/")
async def health_check() -> dict[str, str]:
    """Liveness probe — confirms the process is alive."""
    return {"status": "running"}


# ------------------------------------------------------------------
# Response schemas
# ------------------------------------------------------------------
class CollectResponse(BaseModel):
    """Summary returned after a collector run."""

    source: str
    jobs_collected: int


# ------------------------------------------------------------------
# Jobs router
# ------------------------------------------------------------------
jobs_router = APIRouter(prefix="/jobs", tags=["jobs"])


@jobs_router.get("/sources")
async def list_sources() -> dict[str, list[str]]:
    """Return all registered collector source names."""
    return {"sources": sorted(REGISTRY.keys())}


@jobs_router.get("/")
async def list_jobs(
    source: str | None = Query(default=None, description="Filter by source slug."),
    remote: bool | None = Query(default=None, description="Filter by remote status."),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """
    Return paginated job records from the database.

    All filters are optional and combinable.
    """
    service = JobService(db)
    records = await service.list_jobs(source=source, remote=remote, limit=limit, offset=offset)

    return {
        "total": len(records),
        "limit": limit,
        "offset": offset,
        "jobs": [
            {
                "id": str(record.id),
                "source": record.source,
                "company": record.company,
                "title": record.title,
                "location": record.location,
                "salary": record.salary,
                "remote": record.remote,
                "apply_url": record.apply_url,
                "posted_at": record.posted_at.isoformat() if record.posted_at else None,
                "created_at": record.created_at.isoformat(),
            }
            for record in records
        ],
    }


@jobs_router.post("/collect/{source}", response_model=CollectResponse)
async def collect_by_source(
    source: str,
    db: AsyncSession = Depends(get_session),
) -> CollectResponse:
    """
    Trigger a single collector run by source slug.

    Returns the number of jobs collected and persisted.
    """
    if source not in REGISTRY:
        raise HTTPException(
            status_code=404,
            detail=f"Source {source!r} not found. Available: {sorted(REGISTRY.keys())}",
        )

    service = JobService(db)
    jobs = await service.run_collector(source)
    logger.info(f"API triggered collection for {source!r}: {len(jobs)} jobs")
    return CollectResponse(source=source, jobs_collected=len(jobs))


@jobs_router.post("/collect", response_model=list[CollectResponse])
async def collect_all(
    db: AsyncSession = Depends(get_session),
) -> list[CollectResponse]:
    """
    Trigger all registered collectors in sequence.

    Returns a per-source summary.  Collector failures are included in the
    response with `jobs_collected: 0` rather than aborting the request.
    """
    service = JobService(db)
    results = await service.run_all_collectors()
    logger.info(f"API triggered full collection: {len(results)} sources")
    return [
        CollectResponse(source=source, jobs_collected=len(jobs))
        for source, jobs in results.items()
    ]
