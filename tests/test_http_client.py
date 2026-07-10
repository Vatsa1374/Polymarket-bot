"""Async HTTP client tests."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

import httpx
import pytest

from app.api.http_client import AsyncHttpClient, RetryPolicy
from app.core.exceptions import ApiParsingError


@pytest.mark.asyncio
async def test_get_json_retries_transient_errors() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(500, json={"error": "temporary"})
        return httpx.Response(200, json={"ok": True})

    async def sleep(delay: float) -> None:
        sleeps.append(delay)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="https://example.com",
    ) as raw_client:
        client = AsyncHttpClient(
            base_url="https://example.com",
            timeout=1,
            retry_policy=RetryPolicy(max_retries=1, retry_delay=0.25),
            user_agent="test",
            client=raw_client,
            sleep=sleep,
        )

        payload = await client.get_json("/markets")

    assert payload == {"ok": True}
    assert calls == 2
    assert sleeps == [0.25]


@pytest.mark.asyncio
async def test_get_json_honors_retry_after() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, headers={"Retry-After": "2"})
        return httpx.Response(200, json={"ok": True})

    async def sleep(delay: float) -> None:
        sleeps.append(delay)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="https://example.com",
    ) as raw_client:
        client = AsyncHttpClient(
            base_url="https://example.com",
            timeout=1,
            retry_policy=RetryPolicy(max_retries=1, retry_delay=0.25),
            user_agent="test",
            client=raw_client,
            sleep=sleep,
        )

        payload = await client.get_json("/markets")

    assert payload == {"ok": True}
    assert sleeps == [2.0]


@pytest.mark.asyncio
async def test_get_json_rejects_invalid_json() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not-json")

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="https://example.com",
    ) as raw_client:
        client = AsyncHttpClient(
            base_url="https://example.com",
            timeout=1,
            retry_policy=RetryPolicy(max_retries=0, retry_delay=0),
            user_agent="test",
            client=raw_client,
        )

        with pytest.raises(ApiParsingError):
            await client.get_json("/markets")


def test_sleep_callable_type_is_async() -> None:
    async def sleep(_: float) -> None:
        return None

    typed_sleep: Callable[[float], Awaitable[None]] = sleep

    assert typed_sleep is sleep

