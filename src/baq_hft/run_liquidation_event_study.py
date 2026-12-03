"""Fetch short kline context around top liquidation windows."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore, liquidation_events_dir
from baq_hft.liquidation import aggregate_liquidations
from baq_hft.liquidation_event_study import event_return, summarize_event_returns, top_windows
from baq_hft.market_rest import fetch_kline_rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/liquidations_300s")
    parser.add_argument("--top-windows", type=int, default=8)
    parser.add_argument("--min-notional", type=float, default=20_000.0)
    parser.add_argument("--out", default="reports/liquidation_event_study_300s.json")
    args = parser.parse_args(argv)
    orders = ParquetEventStore(liquidation_events_dir(args.capture)).read_liquidations(um_only=True)
    windows = aggregate_liquidations(orders)
    selected = top_windows(
        windows,
        limit=args.top_windows,
        min_notional=args.min_notional,
    )
    by_window: dict[int, list] = {}
    for order in orders:
        window_start = (order.trade_time // 1000) * 1000
        by_window.setdefault(window_start, []).append(order)
    results = []
    errors = []
    cache: dict[tuple[str, int], list] = {}
    for window in selected:
        values = by_window.get(window.window_start_ms, [])
        for symbol in {order.symbol for order in values}:
            side_orders = [order for order in values if order.symbol == symbol]
            buy_notional = sum(
                order.average_price * order.qty
                for order in side_orders
                if order.side == "BUY"
            )
            sell_notional = sum(
                order.average_price * order.qty
                for order in side_orders
                if order.side == "SELL"
            )
            side = "BUY" if buy_notional >= sell_notional else "SELL"
            start = window.window_start_ms - 5 * 60_000
            end = window.window_start_ms + 20 * 60_000
            key = (symbol, start)
            try:
                rows = cache.get(key)
                if rows is None:
                    rows = fetch_kline_rows(symbol, start_ms=start, end_ms=end)
                    cache[key] = rows
                results.append(
                    event_return(
                        window_start_ms=window.window_start_ms,
                        symbol=symbol,
                        side=side,
                        rows=rows,
                    )
                )
            except Exception as exc:
                errors.append(
                    {
                        "window_start_ms": window.window_start_ms,
                        "symbol": symbol,
                        "error": str(exc),
                    }
                )
    summary = summarize_event_returns(results)
    payload = {
        "capture": args.capture,
        "selected_windows": [window.to_dict() for window in selected],
        "results": [result.to_dict() for result in results],
        "summary": summary,
        "errors": errors,
        "exploratory": True,
        "selection_bias": "top windows by notional were selected after observing the capture",
        "sample_warning": (
            "16 symbol-window observations come from 5 overlapping liquidation "
            "windows; they are not independent trades."
        ),
        "boundary": "public klines only; observation, no order or fill",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "out": str(out),
                "windows": len(selected),
                "events": len(results),
                "status": summary["status"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
