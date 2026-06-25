"""
Base collector abstraction.

Every job source (Greenhouse, Lever, Ashby, LinkedIn, Reddit, etc.) is
implemented as a subclass of BaseCollector.  This module defines the
contract — nothing more.

Design decisions:
- Abstract to prevent accidental instantiation of the base.
- Async collect() because all I/O will be network-bound.
- source_name as a class-level constant so the framework can identify
  collectors without instantiating them (useful for registration,
  admin dashboards, health checks, etc.).
"""

from abc import ABC, abstractmethod

from app.models.job import Job


class BaseCollector(ABC):
    """
    Abstract base class for all job collectors.

    Subclassing rules
    -----------------
    1.  Set `source_name` as a non-empty class-level string constant.
    2.  Implement `collect()` to return a list of normalised Job objects.
    3.  Never let raw source data leak outside the collector module.
    4.  Raise `CollectorError` (or a subclass) for unrecoverable failures
        so callers can handle errors uniformly.

    Example
    -------
    ```python
    class GreenhouseCollector(BaseCollector):
        source_name = "greenhouse"

        async def collect(self) -> list[Job]:
            raw = await self._fetch(...)
            return [self._parse(item) for item in raw]
    ```
    """

    #: Unique slug for this source.  Used as Job.source and for logging.
    source_name: str = ""

    def __init_subclass__(cls, **kwargs: object) -> None:
        """
        Enforce that every concrete subclass declares a non-empty source_name.

        This check runs at class *definition* time, not at runtime, so
        misconfigured collectors are caught immediately on import.
        """
        super().__init_subclass__(**kwargs)
        # Skip the check for intermediate abstract classes.
        if not getattr(cls, "__abstractmethods__", None):
            if not cls.source_name:
                raise TypeError(
                    f"{cls.__name__} must define a non-empty `source_name` class attribute."
                )

    @abstractmethod
    async def collect(self) -> list[Job]:
        """
        Fetch and return all available job postings from this source.

        Returns
        -------
        list[Job]
            A (possibly empty) list of normalised Job domain objects.

        Raises
        ------
        CollectorError
            When the source is unreachable or returns malformed data that
            cannot be recovered from.
        """


class CollectorError(Exception):
    """
    Raised by a collector when it encounters an unrecoverable error.

    Wrap lower-level exceptions (httpx errors, parse errors, etc.) in
    CollectorError so callers deal with one exception type per collector.
    """

    def __init__(self, source: str, message: str, cause: BaseException | None = None) -> None:
        self.source = source
        self.message = message
        self.cause = cause
        super().__init__(f"[{source}] {message}")
