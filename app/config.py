"""
Application configuration.

Uses pydantic-settings so every value can be overridden by an environment
variable or a .env file without touching code.  Import `settings` wherever
configuration is needed — never read os.environ directly.
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed, validated application settings loaded from environment / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ------------------------------------------------------------------
    # Database
    # ------------------------------------------------------------------
    database_url: str = Field(
        ...,
        description=(
            "Async SQLAlchemy database URL, e.g. "
            "postgresql+asyncpg://postgres:pass@host/db?sslmode=require"
        ),
    )

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------
    log_level: str = Field(
        default="INFO",
        description="Loguru log level: TRACE | DEBUG | INFO | WARNING | ERROR | CRITICAL",
    )

    # ------------------------------------------------------------------
    # HTTP networking
    # ------------------------------------------------------------------
    user_agent: str = Field(
        default="JobCollector/1.0",
        description="User-Agent header sent with every outbound HTTP request.",
    )
    request_timeout: int = Field(
        default=30,
        ge=1,
        description="HTTP request timeout in seconds.",
    )


# Module-level singleton — import this, do not instantiate Settings elsewhere.
settings = Settings()  # type: ignore[call-arg]
