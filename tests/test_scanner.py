"""Scanner orchestration tests."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

import pytest

from app.api.polymarket import MarketQuery
from app.models.market import Market
from app.scanner.analyzer import AnalyzerConfig, MarketAnalyzer
from app.scanner.engine import MarketScanner
from app.scanner.filters import MinVolumeFilter


@dataclass(slots=True)
class FakeClient:
    """Minimal scanner client double."""

    pages: tuple[tuple[Market, ...], ...]

    async def iter_markets(
        self,
        _: MarketQuery,
        *,
        max_markets: int,
    ) -> AsyncIterator[tuple[Market, ...]]:
        loaded = 0
        for page in self.pages:
            if loaded >= max_markets:
                return
            loaded += len(page)
            yield page

    async def get_market_by_id(self, market_id: str) -> Market:
        for page in self.pages:
            for market in page:
                if market.id == market_id:
                    return market
        raise AssertionError(f"Unexpected market id: {market_id}")


@dataclass(slots=True)
class FakeRepository:
    """Repository test double."""

    saved: list[Market] = field(default_factory=list)

    async def upsert_many(self, markets: Iterable[Market]) -> int:
        market_list = list(markets)
        self.saved.extend(market_list)
        return len(market_list)


@pytest.mark.asyncio
async def test_scanner_filters_analyzes_and_persists(make_market: Any) -> None:
    market = make_market(volume24hr=Decimal("12000"), liquidityNum=Decimal("15000"))
    skipped = make_market(id="skipped", volume24hr=Decimal("10"))
    repository = FakeRepository()
    scanner = MarketScanner(
        client=FakeClient(pages=((market, skipped),)),
        market_filter=MinVolumeFilter(Decimal("1000")),
        analyzer=MarketAnalyzer(
            AnalyzerConfig(
                high_activity_volume=Decimal("10000"),
                high_liquidity=Decimal("10000"),
                wide_spread_threshold=Decimal("0.08"),
                score_volume_weight=Decimal("0.45"),
                score_liquidity_weight=Decimal("0.45"),
                score_spread_penalty_weight=Decimal("0.10"),
                score_scale=Decimal("100"),
            ),
        ),
        repository=repository,
        fetch_details=False,
        max_concurrent_requests=2,
    )

    result = await scanner.scan_once(
        MarketQuery(limit=10, order="volume_num", ascending=False, closed=False),
        max_markets=10,
    )

    assert result.loaded_count == 2
    assert result.matched_count == 1
    assert result.saved_count == 1
    assert result.analyses[0].market.id == "123"
    assert repository.saved == [market]
