"""
Domain model: Job.

This is the single normalised representation of a job posting.
Every collector — regardless of source — must transform its raw data
into this model before returning it.  Nothing upstream should ever
deal with source-specific shapes.
"""

from datetime import datetime
from typing import Optional

from pydantic import AnyHttpUrl, BaseModel, Field, field_validator


class Job(BaseModel):
    """
    Normalised job posting.

    All fields except the required ones are Optional so that collectors
    can populate what the source actually provides without inventing data.
    """

    # ------------------------------------------------------------------
    # Required fields — every source must supply these.
    # ------------------------------------------------------------------
    source: str = Field(
        ...,
        description="Identifier of the collector that produced this record, e.g. 'greenhouse'.",
        min_length=1,
        max_length=64,
    )
    company: str = Field(
        ...,
        description="Name of the hiring company.",
        min_length=1,
        max_length=256,
    )
    title: str = Field(
        ...,
        description="Job title as listed by the company.",
        min_length=1,
        max_length=256,
    )
    apply_url: AnyHttpUrl = Field(
        ...,
        description="Canonical URL the candidate should visit to apply.",
    )

    # ------------------------------------------------------------------
    # Optional fields — populate what the source provides.
    # ------------------------------------------------------------------
    location: Optional[str] = Field(
        default=None,
        description="Free-text location, e.g. 'San Francisco, CA' or 'Remote'.",
        max_length=256,
    )
    description: Optional[str] = Field(
        default=None,
        description="Full job description text (may contain HTML).",
    )
    salary: Optional[str] = Field(
        default=None,
        description="Raw salary string as returned by the source, e.g. '$120k–$160k'.",
        max_length=128,
    )
    posted_at: Optional[datetime] = Field(
        default=None,
        description="UTC datetime when the job was posted.  None if the source does not expose it.",
    )
    remote: Optional[bool] = Field(
        default=None,
        description="True = explicitly remote, False = explicitly on-site, None = unknown.",
    )

    # ------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------
    @field_validator("source", "company", "title", mode="before")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        """Remove leading/trailing whitespace from string fields."""
        return value.strip()

    model_config = {
        "frozen": True,  # Jobs are value objects; mutate by rebuilding.
        "str_strip_whitespace": True,
    }
