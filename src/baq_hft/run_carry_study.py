"""Run a small 100U cash-and-carry funding study on public data."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from baq_hft.carry import CarryAssumptions, carry_result
from baq_hft.market_rest import (
    fetch_funding_rates,
    fetch_kline_rows,
    fetch_spot_kline_rows,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbols", nargs="+", default=["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--capital", type=float, default=100.0)
    parser.add_argument("--notional", type=float, default=50.0)
    parser.add_argument("--fee-bps", type=float, default=5.0)
    parser.add_argument("--out", default="reports/carry_100u_30d.json")
    args = parser.parse_args(argv)
    end = int(time.time() * 1000)
    start = end - args.days * 86_400_000
    assumptions = CarryAssumptions(
        capital_u=args.capital,
        notional_u=args.notional,
        fee_bps_per_side=args.fee_bps,
        days=args.days,
    )
    results = []
    for symbol in args.symbols:
        try:
            funding = fetch_funding_rates(symbol, start_ms=start, end_ms=end)
            spot = fetch_spot_kline_rows(symbol, interval="8h", start_ms=start, end_ms=end)
            perp = fetch_kline_rows(
                symbol,
                interval="8h",
                start_ms=start,
                end_ms=end,
            )
            results.append(
                {
                    "symbol": symbol,
                    **carry_result(
                        funding_rates=funding,
                        spot_rows=spot,
                        perp_rows=perp,
                        assumptions=assumptions,
                    ),
                }
            )
        except Exception as exc:
            results.append({"symbol": symbol, "error": str(exc)})
    payload = {
        "days": args.days,
        "results": results,
        "status": "OBSERVATION_ONLY",
        "boundary": "public spot/perp/funding data only; no order, no account",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "symbols": len(results), "status": payload["status"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
