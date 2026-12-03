"""Fetch public USDⓈ-M symbol filters and save the 50U compatibility evidence."""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from pathlib import Path

from baq_hft.market_rest import fetch_exchange_filters


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--out", default="reports/exchange_filters.json")
    args = parser.parse_args(argv)
    filters = fetch_exchange_filters(args.symbol)
    payload = {
        "source": "GET https://fapi.binance.com/fapi/v1/exchangeInfo",
        "checked_wall_ns": time.time_ns(),
        "symbol": args.symbol.upper(),
        "filters": asdict(filters),
        "note": "public read-only exchangeInfo; no key",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
