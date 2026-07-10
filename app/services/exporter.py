"""Result exporters for downstream integrations."""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from app.scanner.result import MarketAnalysis, ScanResult


@dataclass(frozen=True, slots=True)
class ScanResultJsonExporter:
    """Exports the latest scan result to a JSON file."""

    path: Path
    indent: int = 2
    decimal_places: int = 2

    def export(self, result: ScanResult) -> None:
        """Write a scan result to disk using an atomic replace."""

        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.path.with_suffix(f"{self.path.suffix}.tmp")
        temporary_path.write_text(
            json.dumps(
                self._serialize_result(result),
                indent=self.indent,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        temporary_path.replace(self.path)

    def _serialize_result(self, result: ScanResult) -> dict[str, Any]:
        return {
            "scanned_at": result.scanned_at.isoformat(),
            "loaded_count": result.loaded_count,
            "matched_count": result.matched_count,
            "saved_count": result.saved_count,
            "markets": [
                self._serialize_analysis(analysis) for analysis in result.analyses
            ],
        }

    def _serialize_analysis(self, analysis: MarketAnalysis) -> dict[str, Any]:
        market = analysis.market
        return {
            "id": market.id,
            "question": market.question,
            "slug": market.slug,
            "category": market.category,
            "status": market.status.value,
            "score": self._decimal_to_string(analysis.score),
            "spread": self._decimal_to_string(analysis.spread),
            "volume": self._decimal_to_string(market.volume),
            "volume_24h": self._decimal_to_string(market.volume_24h),
            "liquidity": self._decimal_to_string(market.liquidity),
            "best_bid": self._decimal_to_string(market.best_bid),
            "best_ask": self._decimal_to_string(market.best_ask),
            "warnings": list(analysis.warnings),
        }

    def _decimal_to_string(
        self,
        value: Decimal | None,
        decimal_places: int | None = None,
    ) -> str | None:
        if value is None:
            return None
        places = decimal_places if decimal_places is not None else self.decimal_places
        exponent = Decimal("1").scaleb(-places)
        return format(value.quantize(exponent, rounding=ROUND_HALF_UP), "f")
