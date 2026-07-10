"""Reusable async HTTP client with retries and rate-limit handling."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.exceptions import (
    ApiParsingError,
    ApiRateLimitError,
    ApiRequestError,
    NetworkError,
)

JsonResponse = dict[str, Any] | list[Any]
QueryParamValue = (
    str | int | float | bool | None | Sequence[str | int | float | bool | None]
)
SleepCallable = Callable[[float], Awaitable[None]]


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """Retry settings for transient HTTP failures."""

    max_retries: int
    retry_delay: float


class AsyncHttpClient:
    """Small HTTPX wrapper that centralizes resilient request behavior."""

    def __init__(
        self,
        *,
        base_url: str,
        timeout: float,
        retry_policy: RetryPolicy,
        user_agent: str,
        client: httpx.AsyncClient | None = None,
        sleep: SleepCallable = asyncio.sleep,
    ) -> None:
        self._retry_policy = retry_policy
        self._sleep = sleep
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            headers={"User-Agent": user_agent},
        )

    async def __aenter__(self) -> AsyncHttpClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        if self._owns_client:
            await self.close()

    async def close(self) -> None:
        """Close the underlying HTTP connection pool."""

        await self._client.aclose()

    async def get_json(
        self,
        path: str,
        *,
        params: Mapping[str, QueryParamValue] | None = None,
    ) -> JsonResponse:
        """Execute a GET request and return parsed JSON."""

        last_error: Exception | None = None
        attempts = self._retry_policy.max_retries + 1

        for attempt in range(attempts):
            try:
                response = await self._client.get(path, params=params)
                if self._is_rate_limited(response):
                    if self._is_last_attempt(attempt):
                        raise ApiRateLimitError(
                            "Polymarket API rate limit exceeded.",
                            status_code=response.status_code,
                        )
                    await self._sleep(self._retry_delay(response, attempt))
                    continue

                if self._is_retryable_response(response):
                    if self._is_last_attempt(attempt):
                        raise ApiRequestError(
                            "Polymarket API returned a transient error.",
                            status_code=response.status_code,
                            response_text=response.text,
                        )
                    await self._sleep(self._retry_delay(response, attempt))
                    continue

                response.raise_for_status()
                return self._decode_json(response)
            except httpx.HTTPStatusError as exc:
                raise ApiRequestError(
                    "Polymarket API returned an unexpected HTTP status.",
                    status_code=exc.response.status_code,
                    response_text=exc.response.text,
                ) from exc
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_error = exc
                if self._is_last_attempt(attempt):
                    break
                await self._sleep(self._retry_delay(None, attempt))

        raise NetworkError("Failed to reach Polymarket API.") from last_error

    def _decode_json(self, response: httpx.Response) -> JsonResponse:
        try:
            payload = response.json()
        except ValueError as exc:
            raise ApiParsingError("Polymarket API returned invalid JSON.") from exc

        if not isinstance(payload, (dict, list)):
            raise ApiParsingError("Polymarket API returned unsupported JSON.")
        return payload

    def _is_last_attempt(self, attempt: int) -> bool:
        return attempt >= self._retry_policy.max_retries

    def _retry_delay(
        self,
        response: httpx.Response | None,
        attempt: int,
    ) -> float:
        if response is not None:
            retry_after = response.headers.get("Retry-After")
            if retry_after is not None:
                try:
                    return max(float(retry_after), self._retry_policy.retry_delay)
                except ValueError:
                    return self._base_retry_delay(attempt)

        return self._base_retry_delay(attempt)

    def _base_retry_delay(self, attempt: int) -> float:
        return self._retry_policy.retry_delay * float(attempt + 1)

    @staticmethod
    def _is_rate_limited(response: httpx.Response) -> bool:
        return response.status_code == httpx.codes.TOO_MANY_REQUESTS

    @staticmethod
    def _is_retryable_response(response: httpx.Response) -> bool:
        return response.status_code >= httpx.codes.INTERNAL_SERVER_ERROR
