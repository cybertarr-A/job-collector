"""
SQLAlchemy ORM models.

These are the *persistence* representations of domain objects.
They live in the database layer and must never be imported by the
domain or collector layers — only by services and repositories.

Separation rationale
--------------------
The domain model (app/models/job.py) is a pure Pydantic value object.
The ORM model here is a SQLAlchemy mapped class.  Keeping them separate
means the domain does not depend on the database, which makes testing
collectors trivial (no database required).
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, String, Text, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


class JobRecord(Base):
    """
    Persisted job posting.

    Column choices
    --------------
    - `id`         UUID primary key — avoids integer sequence contention
                   under concurrent inserts from multiple collectors.
    - `source`     Indexed for fast per-source queries and deduplication.
    - `apply_url`  Indexed to detect duplicate postings across runs.
    - `created_at` Server-default UTC timestamp — never trust client clocks.
    - `updated_at` Updated whenever the record is refreshed from the source.
    """

    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # Core fields — mirrors app/models/job.py
    source: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    company: Mapped[str] = mapped_column(String(256), nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    apply_url: Mapped[str] = mapped_column(String(2048), nullable=False, index=True, unique=True)

    # Optional fields
    location: Mapped[str | None] = mapped_column(String(256), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    salary: Mapped[str | None] = mapped_column(String(128), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    remote: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    # Audit timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"<JobRecord id={self.id} source={self.source!r} title={self.title!r}>"
