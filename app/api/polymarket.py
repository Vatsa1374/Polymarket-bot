"""Polymarket Gamma API client."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Any, cast

from pydantic import ValidationError

from app.api.http_client import AsyncHttpClient, QueryParamValue
from app.api.types import MarketListParams
from app.core.exceptions import ApiParsingError
from app.models.market import Market


@dataclass(frozen=True, slots=True)
class MarketQuery:
    """Query parameters for market discovery."""

    limit: int
    order: str
    ascending: bool
    closed: bool
    min_volume: Decimal | None = None
    min_liquidity: Decimal | None = None
    tag_ids: tuple[int, ...] = ()

    def to_params(self, *, after_cursor: str | None = None) -> MarketListParams:
        """Convert the domain query to Gamma API request parameters."""

        params: MarketListParams = {
            "limit": self.limit,
            "order": self.order,
            "ascending": self.ascending,
            "closed": self.closed,
        }
        if after_cursor is not None:
            params["after_cursor"] = after_cursor
        if self.min_volume is not None:
            params["volume_num_min"] = str(self.min_volume)
        if self.min_liquidity is not None:
            params["liquidity_num_min"] = str(self.min_liquidity)
        if self.tag_ids:
            params["tag_id"] = list(self.tag_ids)
        return params


@dataclass(frozen=True, slots=True)
class MarketPage:
    """A page of markets returned by the keyset endpoint."""

    markets: tuple[Market, ...]
    next_cursor: str | None


class PolymarketClient:
    """Typed wrapper over public Gamma API market endpoints."""

    def __init__(self, http_client: AsyncHttpClient) -> None:
        self._http_client = http_client

    async def list_markets_page(
        self,
        query: MarketQuery,
        *,
        after_cursor: str | None = None,
    ) -> MarketPage:
        """Fetch one page of markets using cursor pagination."""

        params = cast(
            dict[str, QueryParamValue],
            query.to_params(after_cursor=after_cursor),
        )
        payload = await self._http_client.get_json("/markets/keyset", params=params)
        if not isinstance(payload, dict):
            raise ApiParsingError("Expected an object from /markets/keyset.")

        raw_markets = payload.get("markets", [])
        if not isinstance(raw_markets, list):
            raise ApiParsingError("Expected 'markets' to be a list.")

        return MarketPage(
            markets=self._parse_markets(raw_markets),
            next_cursor=self._parse_cursor(payload.get("next_cursor")),
        )

    async def iter_markets(
        self,
        query: MarketQuery,
        *,
        max_markets: int,
    ) -> AsyncIterator[tuple[Market, ...]]:
        """Yield markets page by page until the configured cap is reached."""

        cursor: str | None = None
        fetched = 0

        while fetched < max_markets:
            page_limit = min(query.limit, max_markets - fetched)
            page_query = replace(query, limit=page_limit)
            page = await self.list_markets_page(page_query, after_cursor=cursor)

            if not page.markets:
                break

            yield page.markets
            fetched += len(page.markets)

            if page.next_cursor is None:
                break
            cursor = page.next_cursor

    async def get_market_by_id(self, market_id: str) -> Market:
        """Fetch a single market by its Polymarket identifier."""

        payload = await self._http_client.get_json(f"/markets/{market_id}")
        if not isinstance(payload, dict):
            raise ApiParsingError("Expected a market object.")

        try:
            return Market.model_validate(payload)
        except ValidationError as exc:
            raise ApiParsingError("Failed to parse Polymarket market data.") from exc

    def _parse_markets(self, raw_markets: list[Any]) -> tuple[Market, ...]:
        markets: list[Market] = []
        for raw_market in raw_markets:
            if not isinstance(raw_market, dict):
                raise ApiParsingError("Market item is not an object.")
            try:
                markets.append(Market.model_validate(raw_market))
            except ValidationError as exc:
                message = "Failed to parse Polymarket market data."
                raise ApiParsingError(message) from exc
        return tuple(markets)

    @staticmethod
    def _parse_cursor(raw_cursor: object) -> str | None:
        if raw_cursor is None:
            return None
        if isinstance(raw_cursor, str) and raw_cursor:
            return raw_cursor
        return None
