"""Public REST market data helpers (no keys)."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass

FAPI_BASE = "https://fapi.binance.com"
INTERVAL_MS = {"1m": 60_000, "5m": 300_000, "1h": 3_600_000}


@dataclass(frozen=True)
class InstrumentFilters:
    symbol: str
    price_tick: float
    min_qty: float
    qty_step: float
    market_min_qty: float
    market_qty_step: float
    min_notional: float


def parse_exchange_filters(payload: dict, symbol: str) -> InstrumentFilters:
    wanted = symbol.upper()
    instruments = [
        item for item in payload.get("symbols", []) if item.get("symbol") == wanted
    ]
    if not instruments:
        raise ValueError(f"symbol not found: {wanted}")
    item = instruments[0]
    filters = {entry["filterType"]: entry for entry in item.get("filters", [])}
    price = filters.get("PRICE_FILTER", {})
    lot = filters.get("LOT_SIZE", {})
    market = filters.get("MARKET_LOT_SIZE", lot)
    notional = filters.get("MIN_NOTIONAL", {})
    return InstrumentFilters(
        symbol=wanted,
        price_tick=float(price.get("tickSize", 0)),
        min_qty=float(lot.get("minQty", 0)),
        qty_step=float(lot.get("stepSize", 0)),
        market_min_qty=float(market.get("minQty", 0)),
        market_qty_step=float(market.get("stepSize", 0)),
        min_notional=float(notional.get("notional", notional.get("minNotional", 0))),
    )


def fetch_klines(
    symbol: str,
    *,
    interval: str = "1m",
    days: int = 30,
    base_url: str = FAPI_BASE,
    timeout: float = 20.0,
) -> list[float]:
    if interval not in INTERVAL_MS:
        raise ValueError(f"unsupported interval: {interval}")
    end_ms = int(time.time() * 1000)
    start_ms = end_ms - days * 86_400_000
    closes: list[float] = []
    cursor = start_ms
    while cursor < end_ms:
        query = urllib.parse.urlencode(
            {
                "symbol": symbol.upper(),
                "interval": interval,
                "startTime": cursor,
                "endTime": end_ms,
                "limit": 1500,
            }
        )
        request = urllib.request.Request(
            f"{base_url}/fapi/v1/klines?{query}",
            headers={"User-Agent": "baq-hft-lab/0.1"},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            batch = json.loads(response.read().decode("utf-8"))
        if not batch:
            break
        closes.extend(float(row[4]) for row in batch)
        next_cursor = int(batch[-1][0]) + 1
        if next_cursor <= cursor:
            break
        cursor = next_cursor
    return closes


def fetch_exchange_filters(
    symbol: str,
    *,
    base_url: str = FAPI_BASE,
    timeout: float = 20.0,
) -> InstrumentFilters:
    request = urllib.request.Request(
        f"{base_url}/fapi/v1/exchangeInfo",
        headers={"User-Agent": "baq-hft-lab/0.1"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return parse_exchange_filters(payload, symbol)
