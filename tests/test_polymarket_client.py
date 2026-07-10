"""Polymarket API client tests."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import httpx
import pytest

from app.api.http_client import AsyncHttpClient, RetryPolicy
from app.api.polymarket import MarketQuery, PolymarketClient


@pytest.mark.asyncio
async def test_list_markets_page_parses_keyset_response(
    market_payload: dict[str, Any],
) -> None:
    captured_params: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_params
        captured_params = dict(request.url.params.multi_items())
        return httpx.Response(
            200,
            json={"markets": [market_payload], "next_cursor": "cursor-1"},
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="https://gamma-api.polymarket.com",
    ) as raw_client:
        http_client = AsyncHttpClient(
            base_url="https://gamma-api.polymarket.com",
            timeout=1,
            retry_policy=RetryPolicy(max_retries=0, retry_delay=0),
            user_agent="test",
            client=raw_client,
        )
        client = PolymarketClient(http_client)

        page = await client.list_markets_page(
            MarketQuery(
                limit=10,
                order="volume_num",
                ascending=False,
                closed=False,
                min_volume=Decimal("1000"),
                min_liquidity=Decimal("500"),
                tag_ids=(100, 200),
            ),
        )

    assert page.next_cursor == "cursor-1"
    assert len(page.markets) == 1
    assert page.markets[0].id == "123"
    assert captured_params["limit"] == "10"
    assert captured_params["volume_num_min"] == "1000"
    assert captured_params["liquidity_num_min"] == "500"

