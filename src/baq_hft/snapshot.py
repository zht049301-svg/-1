"""REST depth snapshot for order book synchronization (public, no keys)."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request

FAPI_BASE = "https://fapi.binance.com"


def parse_depth_snapshot(payload: dict) -> tuple[int, list[tuple[float, float]], list[tuple[float, float]]]:
    required = ("lastUpdateId", "bids", "asks")
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError(f"missing snapshot fields: {missing}")
    bids = [(float(level[0]), float(level[1])) for level in payload["bids"]]
    asks = [(float(level[0]), float(level[1])) for level in payload["asks"]]
    return int(payload["lastUpdateId"]), bids, asks


def fetch_depth_snapshot(
    symbol: str,
    *,
    limit: int = 1000,
    base_url: str = FAPI_BASE,
    timeout: float = 10.0,
) -> tuple[int, list[tuple[float, float]], list[tuple[float, float]]]:
    if limit not in (5, 10, 20, 50, 100, 500, 1000):
        raise ValueError("limit must be one of 5/10/20/50/100/500/1000")
    query = urllib.parse.urlencode({"symbol": symbol.upper(), "limit": limit})
    request = urllib.request.Request(
        f"{base_url}/fapi/v1/depth?{query}",
        headers={"User-Agent": "baq-hft-lab/0.1"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return parse_depth_snapshot(payload)
