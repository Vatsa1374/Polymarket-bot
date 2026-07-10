"""Parsing helpers for inconsistent API payload shapes."""

from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from typing import Any


def parse_json_sequence(value: object) -> tuple[Any, ...]:
    """Parse a list-like value that may be encoded as a JSON string."""

    if value is None or value == "":
        return ()
    if isinstance(value, tuple):
        return value
    if isinstance(value, list):
        return tuple(value)
    if isinstance(value, str):
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError("Expected a JSON-encoded sequence.") from exc
        if isinstance(decoded, list):
            return tuple(decoded)
    raise ValueError("Expected a sequence.")


def parse_decimal(value: object) -> Decimal | None:
    """Parse numeric API values into Decimal without float artifacts."""

    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, str):
        try:
            return Decimal(value.replace(",", ""))
        except InvalidOperation as exc:
            raise ValueError(f"Invalid decimal value: {value}") from exc
    raise ValueError(f"Unsupported decimal value: {value}")

