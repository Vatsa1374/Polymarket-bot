# Polymarket Scanner

Small async service for scanning Polymarket markets.

The scanner reads markets from the public Gamma API, applies configurable filters, calculates a simple activity/liquidity score, stores market snapshots in PostgreSQL, and prints a compact report in the terminal.

## What It Does

- Fetches markets from Polymarket Gamma API
- Handles pagination, timeouts, retries, and rate limits
- Parses API responses with Pydantic models
- Filters markets by volume, liquidity, category, keywords, status, and order book availability
- Scores markets by volume, liquidity, and spread
- Stores market snapshots in PostgreSQL
- Runs Alembic migrations on startup
- Can export the latest scan result to JSON
- Runs locally or with Docker Compose

## Stack

- Python 3.12+
- asyncio
- HTTPX
- Pydantic
- SQLAlchemy
- Alembic
- PostgreSQL
- Rich
- Pytest
- Docker Compose

## Quick Start

```bash
docker compose up --build