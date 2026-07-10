"""Market analysis and scoring."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.config.settings import Settings
from app.models.market import Market
from app.scanner.result import MarketAnalysis


@dataclass(frozen=True, slots=True)
class AnalyzerConfig:
    """Configurable thresholds and score weights."""

    high_activity_volume: Decimal
    high_liquidity: Decimal
    wide_spread_threshold: Decimal
    score_volume_weight: Decimal
    score_liquidity_weight: Decimal
    score_spread_penalty_weight: Decimal
    score_scale: Decimal

    @classmethod
    def from_settings(cls, settings: Settings) -> AnalyzerConfig:
        """Build analyzer config from application settings."""

        return cls(
            high_activity_volume=settings.high_activity_volume,
            high_liquidity=settings.high_liquidity,
            wide_spread_threshold=settings.wide_spread_threshold,
            score_volume_weight=settings.score_volume_weight,
            score_liquidity_weight=settings.score_liquidity_weight,
            score_spread_penalty_weight=settings.score_spread_penalty_weight,
            score_scale=settings.score_scale,
        )


class MarketAnalyzer:
    """Calculates simple liquidity and activity signals for markets."""

    def __init__(self, config: AnalyzerConfig) -> None:
        self._config = config

    def analyze(self, market: Market) -> MarketAnalysis:
        """Analyze a market and return a display-ready score object."""

        volume_score = self._ratio(
            value=market.volume_24h or market.volume,
            threshold=self._config.high_activity_volume,
        )
        liquidity_score = self._ratio(
            value=market.liquidity,
            threshold=self._config.high_liquidity,
        )
        spread_penalty = self._spread_penalty(market.spread)

        score = (
            volume_score * self._config.score_volume_weight
            + liquidity_score * self._config.score_liquidity_weight
            - spread_penalty * self._config.score_spread_penalty_weight
        ) * self._config.score_scale

        return MarketAnalysis(
            market=market,
            score=max(score, Decimal("0")),
            spread=market.spread,
            warnings=self._warnings(market),
        )

    @staticmethod
    def _ratio(value: Decimal | None, threshold: Decimal) -> Decimal:
        if value is None:
            return Decimal("0")
        return min(value / threshold, Decimal("1"))

    def _spread_penalty(self, spread: Decimal | None) -> Decimal:
        if spread is None or self._config.wide_spread_threshold == Decimal("0"):
            return Decimal("0")
        return min(spread / self._config.wide_spread_threshold, Decimal("1"))

    def _warnings(self, market: Market) -> tuple[str, ...]:
        warnings: list[str] = []
        if market.liquidity is None or market.liquidity < self._config.high_liquidity:
            warnings.append("low liquidity")
        if (
            market.spread is not None
            and market.spread >= self._config.wide_spread_threshold
        ):
            warnings.append("wide spread")
        if market.enable_order_book is False:
            warnings.append("order book disabled")
        return tuple(warnings)
