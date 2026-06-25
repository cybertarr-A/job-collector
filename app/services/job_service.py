"""
Job service.

Coordinates between collectors and the database.  This is the only layer
that knows about both.  The API layer calls this service; it never talks
to collectors or the database directly.

Responsibilities
----------------
- Run one or all registered collectors.
- Persist returned Jobs via upsert (conflict on apply_url → update).
- Return domain Job objects to callers, not ORM objects.

Why upsert
----------
Collectors run repeatedly on a schedule.  A plain INSERT would create
duplicate rows.  An upsert on apply_url keeps the row count stable and
updates fields that might change (salary, description) between runs.
"""

from datetime import datetime, timezone

from loguru import logger
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors import REGISTRY, BaseCollector, CollectorError
from app.database.models import JobRecord
from app.models.job import Job


class JobService:
    """Orchestrates job collection and persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Collection
    # ------------------------------------------------------------------

    async def run_collector(self, source: str) -> list[Job]:
        """
        Run a single registered collector by its source name.

        Parameters
        ----------
        source:
            The slug that matches `BaseCollector.source_name`, e.g. "greenhouse".

        Returns
        -------
        list[Job]
            Jobs collected and persisted in this run.

        Raises
        ------
        KeyError
            If `source` is not in the registry.
        CollectorError
            If the collector itself fails unrecoverably.
        """
        collector_cls: type[BaseCollector] = REGISTRY[source]
        collector: BaseCollector = collector_cls()
        logger.info(f"Starting collector: {source}")

        try:
            jobs = await collector.collect()
        except CollectorError:
            logger.exception(f"Collector {source!r} failed")
            raise

        logger.info(f"Collector {source!r} returned {len(jobs)} jobs")
        await self._persist(jobs)
        return jobs

    async def run_all_collectors(self) -> dict[str, list[Job]]:
        """
        Run every registered collector and return a per-source result map.

        Failures in one collector are logged but do not abort the others.
        """
        results: dict[str, list[Job]] = {}
        for source in REGISTRY:
            try:
                results[source] = await self.run_collector(source)
            except (CollectorError, Exception):
                logger.exception(f"Skipping {source!r} due to error")
                results[source] = []
        return results

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    async def _persist(self, jobs: list[Job]) -> None:
        """
        Upsert a list of Jobs into the database.

        Conflict target is `apply_url` — if the URL already exists,
        all mutable fields are updated.
        """
        if not jobs:
            return

        rows = [self._job_to_row(job) for job in jobs]

        stmt = pg_insert(JobRecord).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["apply_url"],
            set_={
                "company": stmt.excluded.company,
                "title": stmt.excluded.title,
                "location": stmt.excluded.location,
                "description": stmt.excluded.description,
                "salary": stmt.excluded.salary,
                "posted_at": stmt.excluded.posted_at,
                "remote": stmt.excluded.remote,
                "updated_at": datetime.now(timezone.utc),
            },
        )
        await self._session.execute(stmt)
        logger.debug(f"Upserted {len(rows)} job records")

    @staticmethod
    def _job_to_row(job: Job) -> dict[str, object]:
        """Convert a domain Job to a flat dict for ORM insertion."""
        return {
            "source": job.source,
            "company": job.company,
            "title": job.title,
            "apply_url": str(job.apply_url),
            "location": job.location,
            "description": job.description,
            "salary": job.salary,
            "posted_at": job.posted_at,
            "remote": job.remote,
        }

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    async def list_jobs(
        self,
        *,
        source: str | None = None,
        remote: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[JobRecord]:
        """
        Query persisted jobs with optional filters.

        Parameters
        ----------
        source:
            Filter by collector slug.
        remote:
            True = remote only, False = on-site only, None = both.
        limit:
            Max rows to return.
        offset:
            Pagination offset.
        """
        query = select(JobRecord).order_by(JobRecord.created_at.desc())

        if source is not None:
            query = query.where(JobRecord.source == source)
        if remote is not None:
            query = query.where(JobRecord.remote == remote)

        query = query.limit(limit).offset(offset)
        result = await self._session.execute(query)
        return list(result.scalars().all())
