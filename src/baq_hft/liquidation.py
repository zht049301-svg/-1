"""Liquidation-event aggregation and no-trade research features."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass

from baq_hft.events import LiquidationOrder


@dataclass(frozen=True)
class LiquidationWindow:
    window_start_ms: int
    count: int
    buy_notional: float
    sell_notional: float
    total_notional: float
    imbalance: float
    symbols: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def aggregate_liquidations(
    orders: list[LiquidationOrder],
    *,
    window_ms: int = 1_000,
) -> list[LiquidationWindow]:
    if window_ms <= 0:
        raise ValueError("window_ms must be positive")
    buckets: dict[int, list[LiquidationOrder]] = defaultdict(list)
    for order in orders:
        buckets[order.trade_time // window_ms].append(order)
    windows = []
    for key in sorted(buckets):
        values = buckets[key]
        buy = sum(order.average_price * order.qty for order in values if order.side == "BUY")
        sell = sum(
            order.average_price * order.qty for order in values if order.side == "SELL"
        )
        total = buy + sell
        windows.append(
            LiquidationWindow(
                window_start_ms=key * window_ms,
                count=len(values),
                buy_notional=buy,
                sell_notional=sell,
                total_notional=total,
                imbalance=(buy - sell) / (total + 1e-12),
                symbols=tuple(sorted({order.symbol for order in values})),
            )
        )
    return windows


def summarize_liquidations(orders: list[LiquidationOrder]) -> dict:
    windows = aggregate_liquidations(orders)
    buy = sum(order.average_price * order.qty for order in orders if order.side == "BUY")
    sell = sum(order.average_price * order.qty for order in orders if order.side == "SELL")
    return {
        "events": len(orders),
        "windows": len(windows),
        "buy_notional": buy,
        "sell_notional": sell,
        "total_notional": buy + sell,
        "max_window_notional": max((window.total_notional for window in windows), default=0.0),
        "top_symbols": sorted(
            ((symbol, sum(o.average_price * o.qty for o in orders if o.symbol == symbol))
             for symbol in {o.symbol for o in orders}),
            key=lambda item: item[1],
            reverse=True,
        )[:10],
    }
