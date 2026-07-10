"""Market filter tests."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from app.config.settings import Settings
from app.models.market import Market
from app.scanner.filters import FilterFactory, KeywordFilter, MinLiquidityFilter


def test_min_liquidity_filter_matches_market(make_market: Any) -> None:
    market: Market = make_market(liquidityNum="150")

    assert MinLiquidityFilter(Decimal("100")).matches(market)
    assert not MinLiquidityFilter(Decimal("200")).matches(market)


def test_keyword_filter_searches_question_slug_and_description(
    make_market: Any,
) -> None:
    market: Market = make_market()

    assert KeywordFilter(("btc",)).matches(market)
    assert KeywordFilter(("sample",)).matches(market)
    assert not KeywordFilter(("unrelated",)).matches(market)


def test_filter_factory_uses_settings(make_market: Any) -> None:
    market: Market = make_market(category="Crypto")
    settings = Settings.from_mapping(
        {
            "MIN_VOLUME": "1000",
            "MIN_LIQUIDITY": "1000",
            "FILTER_CATEGORIES": "Crypto",
            "FILTER_KEYWORDS": "BTC",
        },
    )

    configured_filter = FilterFactory.from_settings(settings)

    assert configured_filter.matches(market)

