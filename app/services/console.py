"""Rich console renderer for scan results."""

from __future__ import annotations

from decimal import Decimal

from rich.console import Console
from rich.table import Table

from app.scanner.result import ScanResult


class MarketConsoleRenderer:
    """Pretty-prints scanner output to the terminal."""

    def __init__(self, console: Console | None = None) -> None:
        self._console = console or Console()

    def render(self, result: ScanResult, *, limit: int) -> None:
        """Render a scan result summary and top matching markets."""

        self._console.rule("[bold cyan]Polymarket Scanner")
        self._console.print(
            f"Loaded: [bold]{result.loaded_count}[/bold] | "
            f"Matched: [bold green]{result.matched_count}[/bold green] | "
            f"Saved: [bold blue]{result.saved_count}[/bold blue] | "
            f"Scanned at: {result.scanned_at.isoformat()}",
        )

        table = Table(show_header=True, header_style="bold cyan", expand=True)
        table.add_column("#", justify="right", no_wrap=True)
        table.add_column("Score", justify="right", no_wrap=True)
        table.add_column("Question", ratio=5, overflow="fold")
        table.add_column("24h Vol", justify="right", no_wrap=True)
        table.add_column("Liquidity", justify="right", no_wrap=True)
        table.add_column("Spread", justify="right", no_wrap=True)
        table.add_column("Notes", ratio=2, overflow="fold")

        for index, analysis in enumerate(result.analyses[:limit], start=1):
            table.add_row(
                str(index),
                self._format_decimal(analysis.score),
                analysis.market.display_title,
                self._format_decimal(analysis.market.volume_24h),
                self._format_decimal(analysis.market.liquidity),
                self._format_decimal(analysis.spread),
                ", ".join(analysis.warnings) if analysis.warnings else "ok",
            )

        self._console.print(table)

    @staticmethod
    def _format_decimal(value: Decimal | None) -> str:
        if value is None:
            return "-"
        return f"{value:,.2f}"
