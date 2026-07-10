"""SQLAlchemy async database connection management."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.models.database import Base


@dataclass(slots=True)
class Database:
    """Owns the SQLAlchemy engine and session factory."""

    url: str
    echo: bool = False
    _engine: AsyncEngine | None = field(default=None, init=False)
    _session_factory: async_sessionmaker[AsyncSession] | None = field(
        default=None,
        init=False,
    )

    @property
    def engine(self) -> AsyncEngine:
        """Return a lazily created async engine."""

        if self._engine is None:
            self._engine = create_async_engine(
                self.url,
                echo=self.echo,
                pool_pre_ping=True,
            )
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Return a lazily created async session factory."""

        if self._session_factory is None:
            self._session_factory = async_sessionmaker(
                self.engine,
                expire_on_commit=False,
            )
        return self._session_factory

    async def create_tables(self) -> None:
        """Create database tables if they do not exist."""

        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """Provide an async session context manager."""

        async with self.session_factory() as session:
            yield session

    async def close(self) -> None:
        """Dispose of database connections."""

        if self._engine is not None:
            await self._engine.dispose()

