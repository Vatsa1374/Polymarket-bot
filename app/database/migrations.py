"""Database migration runner."""

from __future__ import annotations

import asyncio
from pathlib import Path

from alembic.config import Config

from alembic import command


async def run_migrations(database_url: str) -> None:
    """Upgrade the configured database to the latest Alembic revision."""

    await asyncio.to_thread(_run_upgrade, database_url)


def _run_upgrade(database_url: str) -> None:
    project_root = Path(__file__).resolve().parents[2]
    config = Config(str(project_root / "alembic.ini"))
    config.attributes["configure_logger"] = False
    config.set_main_option("script_location", str(project_root / "alembic"))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
