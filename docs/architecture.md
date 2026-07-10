# Architecture

Polymarket Scanner is split into narrow modules so each part can be replaced independently.

## Flow

1. `Settings` loads `.env` values and validates runtime configuration.
2. `Application` composes the HTTP client, API client, filters, analyzer, repository, and renderer.
3. Alembic migrations run before repository usage when `RUN_MIGRATIONS=true`.
4. `PolymarketClient` fetches markets from Gamma API using keyset pagination.
5. `MarketScanner` applies the configured filter chain.
6. `MarketAnalyzer` calculates a score and warnings for each matching market.
7. `MarketRepository` upserts normalized snapshots into PostgreSQL.
8. `MarketConsoleRenderer` prints the current top results.
9. `ScanResultJsonExporter` optionally writes the latest scan to JSON.

## Extension Points

- Add filters by implementing `MarketFilter`.
- Add new outputs by consuming `ScanResult`.
- Add richer analysis by extending `MarketAnalyzer` or replacing it behind the same call site.
- Add API enrichment by expanding `PolymarketClient`.
- Add schema changes as Alembic revisions under `alembic/versions`.
