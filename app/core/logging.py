"""Logging configuration using Rich."""

from __future__ import annotations

import logging

from rich.logging import RichHandler

from app.config.settings import LogLevel


def configure_logging(level: LogLevel) -> None:
    """Configure readable structured console logs."""

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(level.value)

    handler = RichHandler(
        markup=True,
        rich_tracebacks=True,
        show_path=False,
    )
    handler.setFormatter(logging.Formatter("%(message)s"))
    root_logger.addHandler(handler)

    if level is not LogLevel.DEBUG:
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)
