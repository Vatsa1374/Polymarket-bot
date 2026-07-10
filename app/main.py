"""Application entrypoint."""

from __future__ import annotations

import asyncio
import logging

from app.config.settings import Settings
from app.core.exceptions import PolymarketScannerError
from app.core.logging import configure_logging
from app.services.runner import Application


async def run() -> None:
    """Load settings, configure logging, and start the app."""

    settings = Settings.from_env()
    configure_logging(settings.log_level)

    try:
        await Application(settings).run()
    except PolymarketScannerError:
        logging.getLogger(__name__).exception("Application stopped with an error.")
        raise


def main() -> None:
    """Synchronous console entrypoint."""

    asyncio.run(run())


if __name__ == "__main__":
    main()

