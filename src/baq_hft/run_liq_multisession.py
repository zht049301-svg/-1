"""Validate multiple liquidation sessions and build a non-overlapping study."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore, liquidation_events_dir
from baq_hft.liquidation import aggregate_liquidations
from baq_hft.liquidation_event_study import event_return, summarize_event_returns
from baq_hft.liquidation_multisession import select_non_overlapping
from baq_hft.liquidation_quality import evaluate_liquidation_capture
from baq_hft.market_rest import fetch_kline_rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", nargs="+", required=True)
    parser.add_argument("--min-notional", type=float, default=20_000.0)
    parser.add_argument("--min-gap-minutes", type=int, default=15)
    parser.add_argument("--out", default="reports/liq_multisession.json")
    args = parser.parse_args(argv)
    quality = []
    window_inputs = []
    for capture_name in args.captures:
        capture = Path(capture_name)
        q = evaluate_liquidation_capture(capture)
        quality.append(q)
        if q["status"] != "PASS":
            continue
        orders = ParquetEventStore(liquidation_events_dir(capture)).read_liquidations(um_only=True)
        for window in aggregate_liquidations(orders):
            if window.total_notional >= args.min_notional:
                window_inputs.append((capture.name, window))
    selected = select_non_overlapping(
        window_inputs,
        min_gap_ms=args.min_gap_minutes * 60_000,
    )
    results = []
    event_objects = []
    errors = []
    cache = {}
    for selected_window in selected:
        window = selected_window.window
        symbols = [s for s in window.symbols if s in {"BTCUSDT", "ETHUSDT", "SOLUSDT"}]
        for symbol in symbols:
            start = window.window_start_ms - 5 * 60_000
            end = window.window_start_ms + 20 * 60_000
            key = (symbol, start)
            try:
                rows = cache.get(key)
                if rows is None:
                    rows = fetch_kline_rows(symbol, start_ms=start, end_ms=end)
                    cache[key] = rows
                result = event_return(
                    window_start_ms=window.window_start_ms,
                    symbol=symbol,
                    side="BUY" if window.buy_notional >= window.sell_notional else "SELL",
                    rows=rows,
                )
                results.append(
                    {
                        "session": selected_window.session,
                        "window": window.to_dict(),
                        **result.to_dict(),
                    }
                )
                event_objects.append((selected_window.session, result))
            except Exception as exc:
                errors.append(
                    {
                        "session": selected_window.session,
                        "window_start_ms": window.window_start_ms,
                        "symbol": symbol,
                        "error": str(exc),
                    }
                )
    summary = summarize_event_returns([item[1] for item in event_objects])
    by_session = {
        session: summarize_event_returns(
            [item[1] for item in event_objects if item[0] == session]
        )
        for session in sorted({item[0] for item in event_objects})
    }
    cost_bps = 20.0
    cost_adjusted = {}
    for side in ("BUY", "SELL"):
        values = [item[1] for item in event_objects if item[1].side == side]
        cost_adjusted[side] = {}
        for horizon in ("post_1m_bps", "post_5m_bps", "post_15m_bps"):
            adjusted = [
                getattr(value, horizon) - cost_bps
                for value in values
                if getattr(value, horizon) is not None
            ]
            cost_adjusted[side][horizon] = {
                "count": len(adjusted),
                "mean_net_bps": sum(adjusted) / len(adjusted) if adjusted else None,
                "positive_share": (
                    sum(value > 0 for value in adjusted) / len(adjusted)
                    if adjusted
                    else None
                ),
            }
    payload = {
        "experiment_id": "LIQ-CASCADE-V1",
        "sessions": args.captures,
        "quality": quality,
        "selected_windows": [item.to_dict() for item in selected],
        "results": results,
        "summary": summary,
        "by_session": by_session,
        "cost_bps": cost_bps,
        "cost_adjusted": cost_adjusted,
        "errors": errors,
        "selection_rule": "chronological, non-overlapping, >=15m separation",
        "status": "OBSERVATION_ONLY",
        "boundary": "public data only; no order, no account",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "out": str(out),
                "sessions": len(args.captures),
                "selected": len(selected),
                "events": len(results),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
