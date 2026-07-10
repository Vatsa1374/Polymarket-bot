# Polymarket Scanner

Async Python service for scanning Polymarket markets.

The scanner fetches markets from the public Polymarket Gamma API, applies configurable filters, calculates a simple activity/liquidity score, stores market snapshots in PostgreSQL, and prints a compact report in the terminal.

## Features

- Async HTTP client based on HTTPX
- Cursor-based market loading from Polymarket Gamma API
- Retry, timeout, network error, and rate-limit handling
- Pydantic models for API payload parsing
- Composable market filters
- Simple scoring based on volume, liquidity, and spread
- PostgreSQL persistence through SQLAlchemy async ORM
- Alembic migrations on startup
- Rich terminal output
- Optional JSON export for the latest scan
- Docker Compose setup for app + PostgreSQL
- Unit tests and optional PostgreSQL integration test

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

## Project Layout

```text
app/
  api/          HTTP client and Polymarket API wrapper
  config/       Environment settings
  core/         Exceptions and logging
  database/     Engine, migration runner, repositories
  models/       Pydantic and SQLAlchemy models
  scanner/      Filters, scoring, scan orchestration
  services/     Runner, console output, JSON export
  utils/        Parsing helpers

alembic/        Database migrations
tests/          Unit and integration tests
docs/           Architecture notes
```

## How It Works

1. Settings are loaded from environment variables.
2. Alembic migrations run if database persistence is enabled.
3. The Polymarket client loads market pages from Gamma API.
4. The scanner applies configured filters.
5. Matching markets are scored and sorted.
6. Results are printed to the terminal.
7. Market snapshots are saved to PostgreSQL when enabled.
8. The latest scan can also be exported to JSON.

## Quick Start

```bash
docker compose up --build
```

Docker Compose starts PostgreSQL, waits for it to become healthy, applies migrations, and starts the scanner.

For a short smoke run:

```bash
RUN_ONCE=true MAX_MARKETS=5 docker compose up --build
```

## Local Run Without PostgreSQL

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
cp .env.example .env
```

Edit `.env`:

```env
RUN_ONCE=true
SAVE_TO_DATABASE=false
MAX_MARKETS=10
MIN_VOLUME=0
MIN_LIQUIDITY=0
```

Run:

```bash
python -m app.main
```

## Configuration

All runtime settings are read from environment variables. The full list is in [.env.example](.env.example).

Common settings:

| Variable | Description | Default |
| --- | --- | --- |
| `API_URL` | Polymarket Gamma API base URL | `https://gamma-api.polymarket.com` |
| `DATABASE_URL` | Async SQLAlchemy PostgreSQL URL | compose database URL |
| `RUN_ONCE` | Stop after one scan cycle | `false` in Docker |
| `UPDATE_INTERVAL` | Delay between scan cycles, seconds | `300` |
| `SAVE_TO_DATABASE` | Persist matching markets | `true` |
| `RUN_MIGRATIONS` | Run Alembic before scanning | `true` |
| `MAX_MARKETS` | Max markets to load per scan | `100` |
| `MIN_VOLUME` | Minimum market volume filter | `1000` |
| `MIN_LIQUIDITY` | Minimum liquidity filter | `500` |
| `JSON_EXPORT_PATH` | Optional path for latest scan JSON | empty |

## Example Output

```text
Polymarket Scanner
Loaded: 100 | Matched: 18 | Saved: 18 | Scanned at: 2026-07-10T12:00:00+00:00

 #   Score   Question                              24h Vol   Liquidity   Spread   Notes
 1   89.50   Will BTC close above $100k in 2026?   12000.0    15000.50     0.02   ok
```

## JSON Export

Set `JSON_EXPORT_PATH` to save the latest scan result:

```env
JSON_EXPORT_PATH=exports/latest-scan.json
```

Example shape:

```json
{
  "scanned_at": "2026-07-10T12:00:00+00:00",
  "loaded_count": 100,
  "matched_count": 18,
  "saved_count": 18,
  "markets": [
    {
      "id": "123",
      "question": "Will BTC close above $100k in 2026?",
      "status": "active",
      "score": "89.50",
      "spread": "0.02",
      "volume_24h": "12000.00",
      "liquidity": "15000.50",
      "warnings": []
    }
  ]
}
```

## Filters

Filters are small classes that implement the `MarketFilter` protocol. The default filter chain includes:

- closed/open status
- active market flag
- minimum volume
- minimum liquidity
- category match
- keyword match
- order book availability

A custom filter can be added by implementing `matches()` and wiring it into `FilterFactory`.

```python
from dataclasses import dataclass

from app.models.market import Market


@dataclass(frozen=True, slots=True)
class QuestionLengthFilter:
    min_length: int

    @property
    def name(self) -> str:
        return "question_length"

    def matches(self, market: Market) -> bool:
        return len(market.display_title) >= self.min_length
```

## Database Migrations

Migrations are stored in `alembic/`.

Run manually:

```bash
DATABASE_URL=postgresql+asyncpg://polymarket:polymarket@localhost:5432/polymarket alembic upgrade head
```

The application runs migrations automatically before saving markets when:

```env
SAVE_TO_DATABASE=true
RUN_MIGRATIONS=true
```

## Tests

Unit checks:

```bash
make check
```

This runs:

```bash
python -m ruff check .
python -m mypy app tests
python -m pytest -m "not integration"
```

PostgreSQL integration test:

```bash
make integration-db
```

Manual integration test:

```bash
docker compose --profile test up -d --wait db-test
TEST_DATABASE_URL=postgresql+asyncpg://polymarket:polymarket@localhost:5433/polymarket_test pytest -m integration
```

## Useful Commands

```bash
make install          # create .venv and install locked dependencies
make check            # lint, type-check, unit tests
make integration-db   # run repository test against PostgreSQL in Docker
make docker-config    # validate Docker Compose config
make docker-up        # docker compose up --build
```

## Notes

- The scoring model is intentionally simple and easy to replace.
- The scanner core does not depend on Telegram, web UI, or any specific output channel.
- Database writes are isolated behind `MarketRepository`.
- The API client is separated from filtering and analysis logic.

## Roadmap

- Store historical scan runs
- Add notification backends
- Add a small web dashboard
- Add richer market scoring signals
- Add optional CLOB order book enrichment
- Add a GitHub Actions workflow after configuring a token with `workflow` scope

## License

MIT. See [LICENSE](LICENSE).
