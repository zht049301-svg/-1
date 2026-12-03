"""Public REST market data helpers (no keys)."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass

FAPI_BASE = "https://fapi.binance.com"
SPOT_BASE = "https://api.binance.com"
INTERVAL_MS = {
    "1m": 60_000,
    "5m": 300_000,
    "1h": 3_600_000,
    "8h": 28_800_000,
    "1d": 86_400_000,
}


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


def fetch_kline_rows(
    symbol: str,
    *,
    interval: str = "1m",
    start_ms: int,
    end_ms: int,
    base_url: str = FAPI_BASE,
    timeout: float = 20.0,
) -> list[tuple[int, float, float, float, float, float, int]]:
    """Fetch raw OHLCV rows for a bounded public time range."""
    if interval not in INTERVAL_MS:
        raise ValueError(f"unsupported interval: {interval}")
    if end_ms <= start_ms:
        raise ValueError("end_ms must be greater than start_ms")
    rows = []
    cursor = int(start_ms)
    while cursor < end_ms:
        query = urllib.parse.urlencode(
            {
                "symbol": symbol.upper(),
                "interval": interval,
                "startTime": cursor,
                "endTime": int(end_ms),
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
        rows.extend(
            (
                int(row[0]),
                float(row[1]),
                float(row[2]),
                float(row[3]),
                float(row[4]),
                float(row[5]),
                int(row[6]),
            )
            for row in batch
        )
        next_cursor = int(batch[-1][0]) + 1
        if next_cursor <= cursor:
            break
        cursor = next_cursor
    return rows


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


def fetch_funding_rates(
    symbol: str,
    *,
    start_ms: int,
    end_ms: int,
    base_url: str = FAPI_BASE,
    timeout: float = 20.0,
) -> list[tuple[int, float]]:
    if end_ms <= start_ms:
        raise ValueError("end_ms must be greater than start_ms")
    events = []
    cursor = int(start_ms)
    while cursor < end_ms:
        query = urllib.parse.urlencode(
            {
                "symbol": symbol.upper(),
                "startTime": cursor,
                "endTime": int(end_ms),
                "limit": 1000,
            }
        )
        request = urllib.request.Request(
            f"{base_url}/fapi/v1/fundingRate?{query}",
            headers={"User-Agent": "baq-hft-lab/0.1"},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            batch = json.loads(response.read().decode("utf-8"))
        if not batch:
            break
        events.extend((int(row["fundingTime"]), float(row["fundingRate"])) for row in batch)
        next_cursor = int(batch[-1]["fundingTime"]) + 1
        if next_cursor <= cursor:
            break
        cursor = next_cursor
    return events


def fetch_spot_kline_rows(
    symbol: str,
    *,
    interval: str = "8h",
    start_ms: int,
    end_ms: int,
    base_url: str = SPOT_BASE,
    timeout: float = 20.0,
) -> list[tuple[int, float, float, float, float, float, int]]:
    """Fetch public spot OHLCV rows for cash-and-carry research."""
    if end_ms <= start_ms:
        raise ValueError("end_ms must be greater than start_ms")
    rows = []
    cursor = int(start_ms)
    while cursor < end_ms:
        query = urllib.parse.urlencode(
            {
                "symbol": symbol.upper(),
                "interval": interval,
                "startTime": cursor,
                "endTime": int(end_ms),
                "limit": 1000,
            }
        )
        request = urllib.request.Request(
            f"{base_url}/api/v3/klines?{query}",
            headers={"User-Agent": "baq-hft-lab/0.1"},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            batch = json.loads(response.read().decode("utf-8"))
        if not batch:
            break
        rows.extend(
            (
                int(row[0]),
                float(row[1]),
                float(row[2]),
                float(row[3]),
                float(row[4]),
                float(row[5]),
                int(row[6]),
            )
            for row in batch
        )
        next_cursor = int(batch[-1][0]) + 1
        if next_cursor <= cursor:
            break
        cursor = next_cursor
    return rows


def fetch_open_interest_hist(
    symbol: str,
    *,
    period: str = "5m",
    start_ms: int,
    end_ms: int,
    base_url: str = FAPI_BASE,
    timeout: float = 20.0,
) -> list[tuple[int, float]]:
    if end_ms <= start_ms:
        raise ValueError("end_ms must be greater than start_ms")
    rows = []
    cursor = int(start_ms)
    while cursor < end_ms:
        window_end = min(int(end_ms), cursor + 7 * 86_400_000)
        query = urllib.parse.urlencode(
            {
                "symbol": symbol.upper(),
                "period": period,
                "startTime": cursor,
                "endTime": window_end,
                "limit": 500,
            }
        )
        request = urllib.request.Request(
            f"{base_url}/futures/data/openInterestHist?{query}",
            headers={"User-Agent": "baq-hft-lab/0.1"},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            batch = json.loads(response.read().decode("utf-8"))
        if not batch:
            break
        rows.extend((int(row["timestamp"]), float(row["sumOpenInterest"])) for row in batch)
        next_cursor = int(batch[-1]["timestamp"]) + 1
        if next_cursor > window_end:
            next_cursor = window_end + 1
        if next_cursor <= cursor:
            break
        cursor = next_cursor
    return rows


def fetch_taker_long_short_ratio(
    symbol: str,
    *,
    period: str = "5m",
    start_ms: int,
    end_ms: int,
    base_url: str = FAPI_BASE,
    timeout: float = 20.0,
) -> list[tuple[int, float]]:
    if end_ms <= start_ms:
        raise ValueError("end_ms must be greater than start_ms")
    rows = []
    cursor = int(start_ms)
    while cursor < end_ms:
        window_end = min(int(end_ms), cursor + 7 * 86_400_000)
        query = urllib.parse.urlencode(
            {
                "symbol": symbol.upper(),
                "period": period,
                "startTime": cursor,
                "endTime": window_end,
                "limit": 500,
            }
        )
        request = urllib.request.Request(
            f"{base_url}/futures/data/takerlongshortRatio?{query}",
            headers={"User-Agent": "baq-hft-lab/0.1"},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            batch = json.loads(response.read().decode("utf-8"))
        if not batch:
            break
        rows.extend((int(row["timestamp"]), float(row["buySellRatio"])) for row in batch)
        next_cursor = int(batch[-1]["timestamp"]) + 1
        if next_cursor > window_end:
            next_cursor = window_end + 1
        if next_cursor <= cursor:
            break
        cursor = next_cursor
    return rows
