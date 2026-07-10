"""Market model tests."""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal

from app.models.market import Market, MarketStatus


def test_market_parses_gamma_payload(
    make_market: Callable[..., Market],
) -> None:
    market = make_market()

    assert market.id == "123"
    assert market.condition_id == "0xabc"
    assert market.outcomes == ("Yes", "No")
    assert market.outcome_prices == (Decimal("0.42"), Decimal("0.58"))
    assert market.volume == Decimal("25000")
    assert market.volume_24h == Decimal("12000")
    assert market.liquidity == Decimal("15000.5")
    assert market.spread == Decimal("0.02")
    assert market.status == MarketStatus.ACTIVE


def test_market_status_prefers_closed_flag(
    make_market: Callable[..., Market],
) -> None:
    market = make_market(active=True, closed=True)

    assert market.status == MarketStatus.CLOSED
