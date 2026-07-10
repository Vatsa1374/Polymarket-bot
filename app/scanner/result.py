"""Result objects returned by the scanner."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.models.market import Market


@dataclass(frozen=True, slots=True)
class MarketAnalysis:
    """Calculated scanner output for one market."""

    market: Market
    score: Decimal
    spread: Decimal | None
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ScanResult:
    """Summary of a complete scan iteration."""

    scanned_at: datetime
    loaded_count: int
    matched_count: int
    saved_count: int
    analyses: tuple[MarketAnalysis, ...]

