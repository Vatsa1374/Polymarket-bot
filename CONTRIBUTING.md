# Contributing

Thanks for taking a look at Polymarket Scanner.

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
```

## Quality Checks

```bash
pytest
ruff check .
mypy app tests
```

Or use the unit check target:

```bash
make check
```

To run the PostgreSQL integration test with Docker:

```bash
make integration-db
```

## Development Notes

- Keep configuration in `.env` and `Settings`.
- Add new scanner rules as small `MarketFilter` implementations.
- Add database schema changes as Alembic revisions.
- Keep API parsing isolated in `app/api` and Pydantic models.
- Prefer tests with `httpx.MockTransport` for HTTP behavior.
- Do not commit local `.env`, cache folders, or virtual environments.
