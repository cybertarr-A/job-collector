"""
Tests: BaseCollector contract.

Verifies that the abstract base class enforces its contract correctly
at class-definition time, not at runtime.
"""

import pytest

from app.collectors.base import BaseCollector, CollectorError
from app.models.job import Job


class TestBaseCollectorContract:
    def test_cannot_instantiate_base_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseCollector()  # type: ignore[abstract]

    def test_concrete_without_source_name_raises_at_definition(self) -> None:
        with pytest.raises(TypeError, match="source_name"):

            class BadCollector(BaseCollector):
                # source_name intentionally omitted
                async def collect(self) -> list[Job]:
                    return []

    def test_concrete_without_collect_raises_at_instantiation(self) -> None:
        with pytest.raises(TypeError):

            class IncompleteCollector(BaseCollector):
                source_name = "incomplete"
                # collect() not implemented

            IncompleteCollector()  # type: ignore[abstract]

    def test_valid_concrete_collector_can_be_instantiated(self) -> None:
        class GoodCollector(BaseCollector):
            source_name = "good"

            async def collect(self) -> list[Job]:
                return []

        instance = GoodCollector()
        assert instance.source_name == "good"


class TestCollectorError:
    def test_collector_error_message_format(self) -> None:
        err = CollectorError(source="greenhouse", message="Connection refused")
        assert "greenhouse" in str(err)
        assert "Connection refused" in str(err)

    def test_collector_error_with_cause(self) -> None:
        cause = ValueError("underlying issue")
        err = CollectorError(source="lever", message="Parse failed", cause=cause)
        assert err.cause is cause
        assert err.source == "lever"
