"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from collections.abc import Mapping
from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.core.exceptions import ConfigurationError


class LogLevel(StrEnum):
    """Supported logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class Settings(BaseModel):
    """Validated runtime settings for Polymarket Scanner."""

    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    api_url: str = Field(
        default="https://gamma-api.polymarket.com",
        alias="API_URL",
    )
    database_url: str = Field(
        default="postgresql+asyncpg://polymarket:polymarket@localhost:5432/polymarket",
        alias="DATABASE_URL",
    )
    user_agent: str = Field(
        default="polymarket-scanner/0.1.0",
        alias="USER_AGENT",
    )
    update_interval: float = Field(default=300.0, alias="UPDATE_INTERVAL", gt=0)
    request_timeout: float = Field(default=10.0, alias="REQUEST_TIMEOUT", gt=0)
    log_level: LogLevel = Field(default=LogLevel.INFO, alias="LOG_LEVEL")
    max_retries: int = Field(default=3, alias="MAX_RETRIES", ge=0)
    retry_delay: float = Field(default=1.0, alias="RETRY_DELAY", ge=0)

    market_page_limit: int = Field(
        default=100,
        alias="MARKET_PAGE_LIMIT",
        ge=1,
        le=100,
    )
    max_markets: int = Field(default=100, alias="MAX_MARKETS", ge=1)
    market_order: str = Field(default="volume_num", alias="MARKET_ORDER")
    market_order_ascending: bool = Field(
        default=False,
        alias="MARKET_ORDER_ASCENDING",
    )
    include_closed: bool = Field(default=False, alias="INCLUDE_CLOSED")
    active_only: bool = Field(default=True, alias="ACTIVE_ONLY")
    require_order_book: bool = Field(
        default=False,
        alias="REQUIRE_ORDER_BOOK",
    )
    fetch_market_details: bool = Field(
        default=False,
        alias="FETCH_MARKET_DETAILS",
    )
    max_concurrent_requests: int = Field(
        default=5,
        alias="MAX_CONCURRENT_REQUESTS",
        ge=1,
    )
    save_to_database: bool = Field(default=True, alias="SAVE_TO_DATABASE")
    run_migrations: bool = Field(default=True, alias="RUN_MIGRATIONS")
    run_once: bool = Field(default=True, alias="RUN_ONCE")

    min_volume: Decimal = Field(
        default=Decimal("1000"),
        alias="MIN_VOLUME",
        ge=Decimal("0"),
    )
    min_liquidity: Decimal = Field(
        default=Decimal("500"),
        alias="MIN_LIQUIDITY",
        ge=Decimal("0"),
    )
    filter_categories: tuple[str, ...] = Field(
        default_factory=tuple,
        alias="FILTER_CATEGORIES",
    )
    filter_keywords: tuple[str, ...] = Field(
        default_factory=tuple,
        alias="FILTER_KEYWORDS",
    )
    tag_ids: tuple[int, ...] = Field(default_factory=tuple, alias="TAG_IDS")

    high_activity_volume: Decimal = Field(
        default=Decimal("10000"),
        alias="HIGH_ACTIVITY_VOLUME",
        gt=Decimal("0"),
    )
    high_liquidity: Decimal = Field(
        default=Decimal("10000"),
        alias="HIGH_LIQUIDITY",
        gt=Decimal("0"),
    )
    wide_spread_threshold: Decimal = Field(
        default=Decimal("0.08"),
        alias="WIDE_SPREAD_THRESHOLD",
        ge=Decimal("0"),
    )
    score_volume_weight: Decimal = Field(
        default=Decimal("0.45"),
        alias="SCORE_VOLUME_WEIGHT",
        ge=Decimal("0"),
    )
    score_liquidity_weight: Decimal = Field(
        default=Decimal("0.45"),
        alias="SCORE_LIQUIDITY_WEIGHT",
        ge=Decimal("0"),
    )
    score_spread_penalty_weight: Decimal = Field(
        default=Decimal("0.10"),
        alias="SCORE_SPREAD_PENALTY_WEIGHT",
        ge=Decimal("0"),
    )
    score_scale: Decimal = Field(
        default=Decimal("100"),
        alias="SCORE_SCALE",
        gt=Decimal("0"),
    )
    console_limit: int = Field(default=20, alias="CONSOLE_LIMIT", ge=1)
    json_export_path: Path | None = Field(
        default=None,
        alias="JSON_EXPORT_PATH",
    )

    @classmethod
    def from_env(cls, env_file: str | Path = ".env") -> Settings:
        """Load settings from a dotenv file and process environment."""

        load_dotenv(dotenv_path=env_file, override=False)
        return cls.from_mapping(os.environ)

    @classmethod
    def from_mapping(cls, values: Mapping[str, Any]) -> Settings:
        """Create settings from an arbitrary mapping."""

        try:
            return cls.model_validate(dict(values))
        except ValidationError as exc:
            raise ConfigurationError(str(exc)) from exc

    @field_validator("api_url")
    @classmethod
    def normalize_api_url(cls, value: str) -> str:
        """Keep HTTPX base URLs consistent."""

        return value.rstrip("/")

    @field_validator("log_level", mode="before")
    @classmethod
    def normalize_log_level(cls, value: object) -> object:
        """Accept lower-case logging levels from dotenv files."""

        if isinstance(value, str):
            return value.upper()
        return value

    @field_validator("filter_categories", "filter_keywords", mode="before")
    @classmethod
    def parse_csv_strings(cls, value: object) -> tuple[str, ...]:
        """Parse comma-separated string settings into tuples."""

        if value is None or value == "":
            return ()
        if isinstance(value, str):
            return tuple(item.strip() for item in value.split(",") if item.strip())
        if isinstance(value, tuple):
            return value
        if isinstance(value, list):
            return tuple(str(item).strip() for item in value if str(item).strip())
        raise TypeError("Expected a comma-separated string or a sequence.")

    @field_validator("tag_ids", mode="before")
    @classmethod
    def parse_tag_ids(cls, value: object) -> tuple[int, ...]:
        """Parse comma-separated tag identifiers."""

        if value is None or value == "":
            return ()
        if isinstance(value, str):
            return tuple(int(item.strip()) for item in value.split(",") if item.strip())
        if isinstance(value, tuple):
            return value
        if isinstance(value, list):
            return tuple(int(item) for item in value)
        raise TypeError("Expected a comma-separated string or a sequence.")

    @field_validator("json_export_path", mode="before")
    @classmethod
    def parse_optional_path(cls, value: object) -> Path | None:
        """Parse empty path settings as disabled."""

        if value is None or value == "":
            return None
        if isinstance(value, Path):
            return value
        if isinstance(value, str):
            return Path(value)
        raise TypeError("Expected a filesystem path.")

    @property
    def sqlalchemy_database_url(self) -> str:
        """Return an async SQLAlchemy-compatible database URL."""

        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace(
                "postgresql://",
                "postgresql+asyncpg://",
                1,
            )
        return self.database_url
