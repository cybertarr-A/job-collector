"""Collector package."""

from .base import BaseCollector, CollectorError

REGISTRY: dict[str, type[BaseCollector]] = {}

__all__ = ["BaseCollector", "CollectorError", "REGISTRY"]
