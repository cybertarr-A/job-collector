"""
Logging configuration.

Sets up loguru with a structured, level-controlled output format.
Call `configure_logging()` once at application startup.

Why loguru over stdlib logging
-------------------------------
- Single-call configuration.
- Structured context via `logger.bind()` (useful for per-collector logs).
- Exception pretty-printing with full tracebacks in one line.
- No handler boilerplate.
"""

import sys

from loguru import logger

from app.config import settings


def configure_logging() -> None:
    """
    Configure loguru for the application.

    Should be called exactly once, before any other module logs anything.
    Calling it multiple times is safe — the existing handler is removed first.
    """
    logger.remove()  # Remove the default stderr handler.
    logger.add(
        sys.stdout,
        level=settings.log_level.upper(),
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "{message}"
        ),
        colorize=True,
        backtrace=True,
        diagnose=True,
    )
    logger.info(f"Logging configured at level {settings.log_level.upper()}")


__all__ = ["configure_logging", "logger"]
