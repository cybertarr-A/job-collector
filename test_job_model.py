"""
Tests: Job domain model.

Validates field rules, validators, and the frozen config.
No database.  No collectors.  Pure unit tests.
"""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.job import Job


def make_job(**overrides: object) -> Job:
    """Helper: build a valid Job with optional overrides."""
    defaults: dict[str, object] = {
        "source": "test",
        "company": "Acme Corp",
        "title": "Backend Engineer",
        "apply_url": "https://acme.com/jobs/1",
    }
    defaults.update(overrides)
    return Job(**defaults)  # type: ignore[arg-type]


class TestJobRequiredFields:
    def test_valid_minimal_job(self) -> None:
        job = make_job()
        assert job.source == "test"
        assert job.company == "Acme Corp"
        assert job.title == "Backend Engineer"
        assert str(job.apply_url) == "https://acme.com/jobs/1"

    def test_missing_source_raises(self) -> None:
        with pytest.raises(ValidationError):
            Job(company="A", title="B", apply_url="https://a.com")  # type: ignore[call-arg]

    def test_empty_source_raises(self) -> None:
        with pytest.raises(ValidationError):
            make_job(source="")

    def test_empty_company_raises(self) -> None:
        with pytest.raises(ValidationError):
            make_job(company="")

    def test_invalid_url_raises(self) -> None:
        with pytest.raises(ValidationError):
            make_job(apply_url="not-a-url")


class TestJobOptionalFields:
    def test_optional_fields_default_to_none(self) -> None:
        job = make_job()
        assert job.location is None
        assert job.description is None
        assert job.salary is None
        assert job.posted_at is None
        assert job.remote is None

    def test_optional_fields_populated(self) -> None:
        now = datetime.now(timezone.utc)
        job = make_job(
            location="Remote",
            description="A great role.",
            salary="$120k–$160k",
            posted_at=now,
            remote=True,
        )
        assert job.location == "Remote"
        assert job.remote is True
        assert job.posted_at == now


class TestJobValidators:
    def test_whitespace_stripped_from_source(self) -> None:
        job = make_job(source="  greenhouse  ")
        assert job.source == "greenhouse"

    def test_whitespace_stripped_from_title(self) -> None:
        job = make_job(title="  Software Engineer  ")
        assert job.title == "Software Engineer"


class TestJobImmutability:
    def test_job_is_frozen(self) -> None:
        job = make_job()
        with pytest.raises(Exception):  # ValidationError or TypeError depending on Pydantic version
            job.title = "Changed"  # type: ignore[misc]
