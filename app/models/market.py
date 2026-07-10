"""Pydantic domain models for Polymarket markets."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.utils.parsing import parse_decimal, parse_json_sequence


class MarketStatus(StrEnum):
    """Normalized market lifecycle status."""

    ACTIVE = "active"
    CLOSED = "closed"
    INACTIVE = "inactive"
    UNKNOWN = "unknown"


class Market(BaseModel):
    """Normalized market payload from Polymarket Gamma API."""

    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    id: str
    question: str | None = None
    condition_id: str | None = Field(default=None, alias="conditionId")
    slug: str | None = None
    category: str | None = None
    description: str | None = None
    outcomes: tuple[str, ...] = Field(default_factory=tuple)
    outcome_prices: tuple[Decimal, ...] = Field(
        default_factory=tuple,
        alias="outcomePrices",
    )
    volume: Decimal | None = None
    volume_24h: Decimal | None = Field(default=None, alias="volume24hr")
    liquidity: Decimal | None = None
    best_bid: Decimal | None = Field(default=None, alias="bestBid")
    best_ask: Decimal | None = Field(default=None, alias="bestAsk")
    active: bool | None = None
    closed: bool | None = None
    enable_order_book: bool | None = Field(default=None, alias="enableOrderBook")
    start_date: datetime | None = Field(default=None, alias="startDate")
    end_date: datetime | None = Field(default=None, alias="endDate")
    raw: dict[str, Any] = Field(default_factory=dict, exclude=True)

    @model_validator(mode="before")
    @classmethod
    def normalize_input(cls, value: object) -> object:
        """Prefer numeric API fields while preserving original payload."""

        if not isinstance(value, dict):
            return value

        raw = dict(value)
        data = dict(value)

        for target, source in (
            ("volume", "volumeNum"),
            ("liquidity", "liquidityNum"),
            ("startDate", "startDateIso"),
            ("endDate", "endDateIso"),
        ):
            source_value = data.get(source)
            if source_value is not None:
                data[target] = source_value

        data["raw"] = raw
        return data

    @field_validator("outcomes", mode="before")
    @classmethod
    def parse_outcomes(cls, value: object) -> tuple[str, ...]:
        """Parse Gamma API outcome arrays that may arrive as JSON strings."""

        return tuple(str(item) for item in parse_json_sequence(value))

    @field_validator("outcome_prices", mode="before")
    @classmethod
    def parse_outcome_prices(cls, value: object) -> tuple[Decimal, ...]:
        """Parse Gamma API outcome prices into Decimal values."""

        prices: list[Decimal] = []
        for item in parse_json_sequence(value):
            decimal = parse_decimal(item)
            if decimal is not None:
                prices.append(decimal)
        return tuple(prices)

    @field_validator(
        "volume",
        "volume_24h",
        "liquidity",
        "best_bid",
        "best_ask",
        mode="before",
    )
    @classmethod
    def parse_decimal_fields(cls, value: object) -> Decimal | None:
        """Normalize numeric fields from strings, ints, and floats."""

        return parse_decimal(value)

    @property
    def status(self) -> MarketStatus:
        """Return a stable status enum derived from API flags."""

        if self.closed is True:
            return MarketStatus.CLOSED
        if self.active is True:
            return MarketStatus.ACTIVE
        if self.active is False:
            return MarketStatus.INACTIVE
        return MarketStatus.UNKNOWN

    @property
    def spread(self) -> Decimal | None:
        """Return best ask minus best bid when both values are present."""

        if self.best_ask is None or self.best_bid is None:
            return None
        return max(self.best_ask - self.best_bid, Decimal("0"))

    @property
    def display_title(self) -> str:
        """Return a human-readable market title."""

        return self.question or self.slug or self.id

