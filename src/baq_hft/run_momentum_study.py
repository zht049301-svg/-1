"""Run fixed TSMOM-1D-V1 on public daily perp klines."""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from baq_hft.market_rest import fetch_kline_rows
from baq_hft.momentum_research import MomentumConfig, run_momentum, split_metrics


def timestamp_ms(year: int) -> int:
    return int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbols", nargs="+", default=["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    parser.add_argument("--years", type=int, default=5)
    parser.add_argument("--out", default="reports/tsmom_1d_v1.json")
    args = parser.parse_args(argv)
    end = int(time.time() * 1000)
    start = end - args.years * 365 * 86_400_000
    results = []
    for symbol in args.symbols:
        try:
            rows = fetch_kline_rows(
                symbol,
                interval="1d",
                start_ms=start,
                end_ms=end,
            )
            result = run_momentum(rows, config=MomentumConfig())
            result["periods"] = split_metrics(
                result["trades"],
                capital_u=MomentumConfig().capital_u,
                train_end_ms=timestamp_ms(2024),
                validation_end_ms=timestamp_ms(2026),
            )
            results.append({"symbol": symbol, **result})
        except Exception as exc:
            results.append({"symbol": symbol, "error": str(exc)})
    payload = {
        "experiment_id": "TSMOM-1D-V1",
        "status": "OBSERVATION_ONLY",
        "years": args.years,
        "results": results,
        "boundary": "public klines only; no account, no order",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "symbols": len(results), "status": payload["status"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
