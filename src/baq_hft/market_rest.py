"""Public REST market data helpers (no keys)."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

FAPI_BASE = "https://fapi.binance.com"
INTERVAL_MS = {"1m": 60_000, "5m": 300_000, "1h": 3_600_000}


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
