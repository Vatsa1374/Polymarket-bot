"""Database repositories."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.exceptions import DatabaseError
from app.models.database import MarketRecord
from app.models.market import Market


class MarketRepository:
    """Persists normalized Polymarket market snapshots."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def upsert_many(self, markets: Iterable[Market]) -> int:
        """Insert or update market records."""

        market_list = list(markets)
        if not market_list:
            return 0

        try:
            async with self._session_factory() as session:
                existing_records = await self._load_existing_records(
                    session,
                    [market.id for market in market_list],
                )

                synced_at = datetime.now(UTC)
                for market in market_list:
                    record = existing_records.get(market.id)
                    if record is None:
                        session.add(self._build_record(market, synced_at))
                    else:
                        self._apply_market(record, market, synced_at)

                await session.commit()
                return len(market_list)
        except SQLAlchemyError as exc:
            raise DatabaseError("Failed to persist markets.") from exc

    async def _load_existing_records(
        self,
        session: AsyncSession,
        market_ids: list[str],
    ) -> dict[str, MarketRecord]:
        result = await session.scalars(
            select(MarketRecord).where(MarketRecord.polymarket_id.in_(market_ids)),
        )
        return {record.polymarket_id: record for record in result}

    def _build_record(self, market: Market, synced_at: datetime) -> MarketRecord:
        record = MarketRecord(polymarket_id=market.id)
        self._apply_market(record, market, synced_at)
        return record

    def _apply_market(
        self,
        record: MarketRecord,
        market: Market,
        synced_at: datetime,
    ) -> None:
        record.question = market.question
        record.condition_id = market.condition_id
        record.slug = market.slug
        record.category = market.category
        record.description = market.description
        record.outcomes = list(market.outcomes)
        record.outcome_prices = [str(price) for price in market.outcome_prices]
        record.volume = market.volume
        record.volume_24h = market.volume_24h
        record.liquidity = market.liquidity
        record.best_bid = market.best_bid
        record.best_ask = market.best_ask
        record.active = market.active
        record.closed = market.closed
        record.enable_order_book = market.enable_order_book
        record.start_date = market.start_date
        record.end_date = market.end_date
        record.raw_data = self._json_safe_raw_data(market.raw)
        record.last_synced_at = synced_at

    @staticmethod
    def _json_safe_raw_data(raw_data: dict[str, Any]) -> dict[str, Any]:
        return dict(raw_data)

