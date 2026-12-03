"""Public exchangeInfo filter parsing tests."""

from __future__ import annotations

from baq_hft.market_rest import parse_exchange_filters


def test_parse_filters() -> None:
    filters = parse_exchange_filters(
        {
            "symbols": [
                {
                    "symbol": "BTCUSDT",
                    "filters": [
                        {"filterType": "PRICE_FILTER", "tickSize": "0.10"},
                        {"filterType": "LOT_SIZE", "minQty": "0.001", "stepSize": "0.001"},
                        {
                            "filterType": "MARKET_LOT_SIZE",
                            "minQty": "0.001",
                            "stepSize": "0.001",
                        },
                        {"filterType": "MIN_NOTIONAL", "notional": "50"},
                    ],
                }
            ]
        },
        "btcusdt",
    )
    assert filters.symbol == "BTCUSDT"
    assert filters.price_tick == 0.1
    assert filters.qty_step == 0.001
    assert filters.min_notional == 50.0
