"""Configuration tests."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from app.config.settings import LogLevel, Settings


def test_settings_parse_env_like_mapping() -> None:
    settings = Settings.from_mapping(
        {
            "LOG_LEVEL": "debug",
            "DATABASE_URL": "postgresql://user:pass@db:5432/app",
            "FILTER_CATEGORIES": "Politics, Crypto",
            "FILTER_KEYWORDS": "bitcoin, election",
            "TAG_IDS": "1,2, 3",
            "SAVE_TO_DATABASE": "false",
            "RUN_MIGRATIONS": "false",
            "MIN_VOLUME": "42.5",
            "JSON_EXPORT_PATH": "exports/latest.json",
        },
    )

    assert settings.log_level == LogLevel.DEBUG
    assert settings.sqlalchemy_database_url == (
        "postgresql+asyncpg://user:pass@db:5432/app"
    )
    assert settings.filter_categories == ("Politics", "Crypto")
    assert settings.filter_keywords == ("bitcoin", "election")
    assert settings.tag_ids == (1, 2, 3)
    assert settings.save_to_database is False
    assert settings.run_migrations is False
    assert settings.min_volume == Decimal("42.5")
    assert settings.json_export_path == Path("exports/latest.json")


def test_api_url_is_normalized() -> None:
    settings = Settings.from_mapping({"API_URL": "https://example.com/"})

    assert settings.api_url == "https://example.com"
