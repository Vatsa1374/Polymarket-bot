# Filters

The default filter chain is configured in `app/scanner/filters.py`.

Included filters:

- `ClosedMarketFilter`
- `ActiveMarketFilter`
- `MinVolumeFilter`
- `MinLiquidityFilter`
- `CategoryFilter`
- `KeywordFilter`
- `OrderBookFilter`

Every filter implements:

```python
class MarketFilter(Protocol):
    @property
    def name(self) -> str:
        ...

    def matches(self, market: Market) -> bool:
        ...
```

This keeps custom filters independent from the HTTP client, database, and console output.

