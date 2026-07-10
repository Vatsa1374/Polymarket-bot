"""Scanner orchestration."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Iterable
from datetime import UTC, datetime
from typing import Protocol

from app.api.polymarket import MarketQuery
from app.core.exceptions import PolymarketScannerError
from app.models.market import Market
from app.scanner.analyzer import MarketAnalyzer
from app.scanner.filters import MarketFilter
from app.scanner.result import ScanResult


class MarketWriter(Protocol):
    """Persistence boundary used by the scanner."""

    async def upsert_many(self, markets: Iterable[Market]) -> int:
        """Persist markets and return the number of saved records."""
        ...


class MarketReader(Protocol):
    """Market-loading boundary used by the scanner."""

    def iter_markets(
        self,
        query: MarketQuery,
        *,
        max_markets: int,
    ) -> AsyncIterator[tuple[Market, ...]]:
        """Yield pages of normalized markets."""
        ...

    async def get_market_by_id(self, market_id: str) -> Market:
        """Fetch a single market by identifier."""
        ...


class MarketScanner:
    """Loads, filters, analyzes, and optionally persists markets."""

    def __init__(
        self,
        *,
        client: MarketReader,
        market_filter: MarketFilter,
        analyzer: MarketAnalyzer,
        repository: MarketWriter | None,
        fetch_details: bool,
        max_concurrent_requests: int,
    ) -> None:
        self._client = client
        self._filter = market_filter
        self._analyzer = analyzer
        self._repository = repository
        self._fetch_details = fetch_details
        self._max_concurrent_requests = max_concurrent_requests
        self._logger = logging.getLogger(__name__)

    async def scan_once(self, query: MarketQuery, *, max_markets: int) -> ScanResult:
        """Run one complete market scan."""

        loaded_count = 0
        matched_markets: list[Market] = []

        async for page in self._client.iter_markets(query, max_markets=max_markets):
            loaded_count += len(page)
            page_matches = [market for market in page if self._filter.matches(market)]
            if self._fetch_details:
                page_matches = await self._hydrate_details(page_matches)
            matched_markets.extend(page_matches)

        analyses = tuple(
            sorted(
                (self._analyzer.analyze(market) for market in matched_markets),
                key=lambda analysis: analysis.score,
                reverse=True,
            ),
        )

        saved_count = 0
        if self._repository is not None:
            saved_count = await self._repository.upsert_many(matched_markets)

        return ScanResult(
            scanned_at=datetime.now(UTC),
            loaded_count=loaded_count,
            matched_count=len(matched_markets),
            saved_count=saved_count,
            analyses=analyses,
        )

    async def _hydrate_details(self, markets: list[Market]) -> list[Market]:
        semaphore = asyncio.Semaphore(self._max_concurrent_requests)

        async def hydrate(market: Market) -> Market:
            async with semaphore:
                try:
                    return await self._client.get_market_by_id(market.id)
                except PolymarketScannerError as exc:
                    self._logger.warning(
                        "Failed to fetch details for market %s: %s",
                        market.id,
                        exc,
                    )
                    return market

        return list(await asyncio.gather(*(hydrate(market) for market in markets)))
