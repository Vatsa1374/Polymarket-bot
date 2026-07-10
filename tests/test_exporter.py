"""Exporter tests."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.models.market import Market
from app.scanner.result import MarketAnalysis, ScanResult
from app.services.exporter import ScanResultJsonExporter


def test_json_exporter_writes_scan_result(
    tmp_path: Path,
    make_market: Any,
) -> None:
    market: Market = make_market()
    result = ScanResult(
        scanned_at=datetime(2026, 7, 10, 12, 0, tzinfo=UTC),
        loaded_count=2,
        matched_count=1,
        saved_count=1,
        analyses=(
            MarketAnalysis(
                market=market,
                score=Decimal("88.50"),
                spread=Decimal("0.02"),
                warnings=("wide spread",),
            ),
        ),
    )
    output_path = tmp_path / "exports" / "latest.json"

    ScanResultJsonExporter(output_path).export(result)

    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert payload["scanned_at"] == "2026-07-10T12:00:00+00:00"
    assert payload["loaded_count"] == 2
    assert payload["markets"][0]["id"] == "123"
    assert payload["markets"][0]["score"] == "88.50"
    assert payload["markets"][0]["spread"] == "0.02"
    assert payload["markets"][0]["warnings"] == ["wide spread"]
    assert not output_path.with_suffix(".json.tmp").exists()
