"""Typed dictionaries for outbound API parameters."""

from __future__ import annotations

from typing import TypedDict


class MarketListParams(TypedDict, total=False):
    """Query parameters accepted by Gamma API market listing endpoints."""

    limit: int
    order: str
    ascending: bool
    after_cursor: str
    closed: bool
    volume_num_min: str
    liquidity_num_min: str
    tag_id: list[int]

