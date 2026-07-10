"""SQLAlchemy ORM models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


class MarketRecord(Base):
    """Database representation of a Polymarket market snapshot."""

    __tablename__ = "markets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    polymarket_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    question: Mapped[str | None] = mapped_column(Text)
    condition_id: Mapped[str | None] = mapped_column(String(128), index=True)
    slug: Mapped[str | None] = mapped_column(String(255), index=True)
    category: Mapped[str | None] = mapped_column(String(128), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    outcomes: Mapped[list[str]] = mapped_column(JSON)
    outcome_prices: Mapped[list[str]] = mapped_column(JSON)
    volume: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    volume_24h: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    liquidity: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    best_bid: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    best_ask: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    active: Mapped[bool | None] = mapped_column(Boolean)
    closed: Mapped[bool | None] = mapped_column(Boolean)
    enable_order_book: Mapped[bool | None] = mapped_column(Boolean)
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSON)
    last_synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

