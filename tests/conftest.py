"""Shared test fixtures."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from app.models.market import Market


@pytest.fixture
def market_payload() -> dict[str, Any]:
    """Return a realistic subset of Gamma API market payload fields."""

    return {
        "id": "123",
        "question": "Will BTC close above $100k in 2026?",
        "conditionId": "0xabc",
        "slug": "btc-above-100k-2026",
        "category": "Crypto",
        "description": "A sample market used in tests.",
        "outcomes": '["Yes", "No"]',
        "outcomePrices": '["0.42", "0.58"]',
        "volumeNum": 25000,
        "volume24hr": 12000,
        "liquidityNum": "15000.5",
        "bestBid": "0.41",
        "bestAsk": "0.43",
        "active": True,
        "closed": False,
        "enableOrderBook": True,
        "startDateIso": "2026-01-01T00:00:00Z",
        "endDateIso": "2026-12-31T23:59:59Z",
    }


@pytest.fixture
def make_market(
    market_payload: dict[str, Any],
) -> Callable[..., Market]:
    """Return a small factory for Market models."""

    def factory(**overrides: Any) -> Market:
        payload = dict(market_payload)
        payload.update(overrides)
        return Market.model_validate(payload)

    return factory

