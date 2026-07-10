"""Project-specific exceptions."""

from __future__ import annotations

from dataclasses import dataclass


class PolymarketScannerError(Exception):
    """Base exception for all application errors."""


class ConfigurationError(PolymarketScannerError):
    """Raised when environment configuration is invalid."""


class ApiParsingError(PolymarketScannerError):
    """Raised when API payloads cannot be parsed safely."""


class NetworkError(PolymarketScannerError):
    """Raised when the API cannot be reached after retries."""


@dataclass(slots=True)
class ApiRequestError(PolymarketScannerError):
    """Raised for non-retryable or exhausted HTTP errors."""

    message: str
    status_code: int | None = None
    response_text: str | None = None

    def __str__(self) -> str:
        if self.status_code is None:
            return self.message
        return f"{self.message} Status code: {self.status_code}"


class ApiRateLimitError(ApiRequestError):
    """Raised when Polymarket API rate limit retries are exhausted."""


class DatabaseError(PolymarketScannerError):
    """Raised for database persistence failures."""

