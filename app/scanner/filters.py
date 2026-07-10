"""Composable market filters."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from app.config.settings import Settings
from app.models.market import Market


class MarketFilter(Protocol):
    """Filtering contract for user-defined market filters."""

    @property
    def name(self) -> str:
        """Human-readable filter name."""

    def matches(self, market: Market) -> bool:
        """Return True when a market should pass the filter."""


@dataclass(frozen=True, slots=True)
class CompositeMarketFilter:
    """Combines multiple filters using AND logic."""

    filters: Sequence[MarketFilter]

    @property
    def name(self) -> str:
        return " && ".join(market_filter.name for market_filter in self.filters)

    def matches(self, market: Market) -> bool:
        return all(market_filter.matches(market) for market_filter in self.filters)


@dataclass(frozen=True, slots=True)
class ActiveMarketFilter:
    """Keeps only active markets when enabled."""

    enabled: bool

    @property
    def name(self) -> str:
        return "active_only"

    def matches(self, market: Market) -> bool:
        return not self.enabled or market.active is True


@dataclass(frozen=True, slots=True)
class ClosedMarketFilter:
    """Rejects closed markets unless closed scanning is enabled."""

    include_closed: bool

    @property
    def name(self) -> str:
        return "include_closed"

    def matches(self, market: Market) -> bool:
        return self.include_closed or market.closed is not True


@dataclass(frozen=True, slots=True)
class MinVolumeFilter:
    """Filters markets by total or 24-hour volume."""

    min_volume: Decimal

    @property
    def name(self) -> str:
        return f"min_volume:{self.min_volume}"

    def matches(self, market: Market) -> bool:
        volume = market.volume_24h or market.volume or Decimal("0")
        return volume >= self.min_volume


@dataclass(frozen=True, slots=True)
class MinLiquidityFilter:
    """Filters markets by available liquidity."""

    min_liquidity: Decimal

    @property
    def name(self) -> str:
        return f"min_liquidity:{self.min_liquidity}"

    def matches(self, market: Market) -> bool:
        liquidity = market.liquidity or Decimal("0")
        return liquidity >= self.min_liquidity


@dataclass(frozen=True, slots=True)
class CategoryFilter:
    """Keeps markets whose category is listed in config."""

    categories: tuple[str, ...]

    @property
    def name(self) -> str:
        return "category"

    def matches(self, market: Market) -> bool:
        if not self.categories:
            return True
        if market.category is None:
            return False
        normalized_categories = {category.lower() for category in self.categories}
        return market.category.lower() in normalized_categories


@dataclass(frozen=True, slots=True)
class KeywordFilter:
    """Filters markets by keywords in title, slug, or description."""

    keywords: tuple[str, ...]

    @property
    def name(self) -> str:
        return "keywords"

    def matches(self, market: Market) -> bool:
        if not self.keywords:
            return True

        haystack = " ".join(
            part
            for part in (market.question, market.slug, market.description)
            if part is not None
        ).lower()
        return any(keyword.lower() in haystack for keyword in self.keywords)


@dataclass(frozen=True, slots=True)
class OrderBookFilter:
    """Keeps markets with order book enabled when required."""

    required: bool

    @property
    def name(self) -> str:
        return "order_book"

    def matches(self, market: Market) -> bool:
        return not self.required or market.enable_order_book is True


class FilterFactory:
    """Builds configured filters for the scanner."""

    @staticmethod
    def from_settings(settings: Settings) -> CompositeMarketFilter:
        """Create the default filter chain."""

        return CompositeMarketFilter(
            filters=(
                ClosedMarketFilter(include_closed=settings.include_closed),
                ActiveMarketFilter(enabled=settings.active_only),
                MinVolumeFilter(min_volume=settings.min_volume),
                MinLiquidityFilter(min_liquidity=settings.min_liquidity),
                CategoryFilter(categories=settings.filter_categories),
                KeywordFilter(keywords=settings.filter_keywords),
                OrderBookFilter(required=settings.require_order_book),
            ),
        )

