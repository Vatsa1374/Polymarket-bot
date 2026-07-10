"""PostgreSQL integration tests for repository persistence."""

from __future__ import annotations

import os
from collections.abc import Callable
from decimal import Decimal

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.migrations import run_migrations
from app.database.repositories import MarketRepository
from app.models.database import MarketRecord
from app.models.market import Market

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_market_repository_upserts_records(
    make_market: Callable[..., Market],
) -> None:
    database_url = os.environ.get("TEST_DATABASE_URL")
    if database_url is None:
        pytest.skip("Set TEST_DATABASE_URL to run PostgreSQL integration tests.")

    await run_migrations(database_url)

    engine = create_async_engine(database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    repository = MarketRepository(session_factory)
    market_id = "integration-market-1"

    market = make_market(
        id=market_id,
        question="Initial integration market",
        volume24hr="1000",
        liquidityNum="2000",
    )
    updated_market = make_market(
        id=market_id,
        question="Updated integration market",
        volume24hr="1500",
        liquidityNum="2500",
    )

    try:
        await _delete_market(session_factory, market_id)

        inserted_count = await repository.upsert_many([market])
        updated_count = await repository.upsert_many([updated_market])

        async with session_factory() as session:
            record = await session.scalar(
                select(MarketRecord).where(MarketRecord.polymarket_id == market_id),
            )

        assert inserted_count == 1
        assert updated_count == 1
        assert record is not None
        assert record.question == "Updated integration market"
        assert record.volume_24h == Decimal("1500")
        assert record.liquidity == Decimal("2500")
        assert record.outcomes == ["Yes", "No"]
    finally:
        await _delete_market(session_factory, market_id)
        await engine.dispose()


async def _delete_market(
    session_factory: async_sessionmaker[AsyncSession],
    market_id: str,
) -> None:
    async with session_factory() as session:
        await session.execute(
            delete(MarketRecord).where(MarketRecord.polymarket_id == market_id),
        )
        await session.commit()
