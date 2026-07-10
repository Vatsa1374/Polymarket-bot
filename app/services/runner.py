"""Application runner and dependency composition."""

from __future__ import annotations

import asyncio
import logging

from app.api.http_client import AsyncHttpClient, RetryPolicy
from app.api.polymarket import MarketQuery, PolymarketClient
from app.config.settings import Settings
from app.database.connection import Database
from app.database.migrations import run_migrations
from app.database.repositories import MarketRepository
from app.scanner.analyzer import AnalyzerConfig, MarketAnalyzer
from app.scanner.engine import MarketScanner
from app.scanner.filters import FilterFactory
from app.services.console import MarketConsoleRenderer
from app.services.exporter import ScanResultJsonExporter


class Application:
    """Composes dependencies and runs scan iterations."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._logger = logging.getLogger(__name__)
        self._renderer = MarketConsoleRenderer()
        self._json_exporter = (
            ScanResultJsonExporter(settings.json_export_path)
            if settings.json_export_path is not None
            else None
        )

    async def run(self) -> None:
        """Run the scanner either once or forever."""

        database = Database(self._settings.sqlalchemy_database_url)
        try:
            repository = None
            if self._settings.save_to_database:
                if self._settings.run_migrations:
                    self._logger.info("Running database migrations.")
                    await run_migrations(self._settings.sqlalchemy_database_url)
                else:
                    self._logger.warning(
                        "RUN_MIGRATIONS=false; falling back to SQLAlchemy create_all.",
                    )
                    await database.create_tables()
                repository = MarketRepository(database.session_factory)

            retry_policy = RetryPolicy(
                max_retries=self._settings.max_retries,
                retry_delay=self._settings.retry_delay,
            )
            async with AsyncHttpClient(
                base_url=self._settings.api_url,
                timeout=self._settings.request_timeout,
                retry_policy=retry_policy,
                user_agent=self._settings.user_agent,
            ) as http_client:
                scanner = self._build_scanner(
                    client=PolymarketClient(http_client),
                    repository=repository,
                )
                await self._run_scan_loop(scanner)
        finally:
            await database.close()

    def _build_scanner(
        self,
        *,
        client: PolymarketClient,
        repository: MarketRepository | None,
    ) -> MarketScanner:
        return MarketScanner(
            client=client,
            market_filter=FilterFactory.from_settings(self._settings),
            analyzer=MarketAnalyzer(AnalyzerConfig.from_settings(self._settings)),
            repository=repository,
            fetch_details=self._settings.fetch_market_details,
            max_concurrent_requests=self._settings.max_concurrent_requests,
        )

    async def _run_scan_loop(self, scanner: MarketScanner) -> None:
        query = MarketQuery(
            limit=self._settings.market_page_limit,
            order=self._settings.market_order,
            ascending=self._settings.market_order_ascending,
            closed=self._settings.include_closed,
            min_volume=self._settings.min_volume,
            min_liquidity=self._settings.min_liquidity,
            tag_ids=self._settings.tag_ids,
        )

        while True:
            self._logger.info("Starting market scan.")
            result = await scanner.scan_once(
                query,
                max_markets=self._settings.max_markets,
            )
            self._renderer.render(result, limit=self._settings.console_limit)
            if self._json_exporter is not None:
                self._json_exporter.export(result)
                self._logger.info(
                    "Scan result exported to %s.",
                    self._settings.json_export_path,
                )
            self._logger.info("Market scan completed.")

            if self._settings.run_once:
                return

            await asyncio.sleep(self._settings.update_interval)
