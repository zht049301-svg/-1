"""REST depth snapshot for order book synchronization (public, no keys)."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request

FAPI_BASE = "https://fapi.binance.com"
DEPTH_REQUEST_WEIGHTS = {
    5: 2,
    10: 2,
    20: 2,
    50: 2,
    100: 5,
    500: 10,
    1000: 20,
}


def depth_request_weight(limit: int) -> int:
    if limit not in DEPTH_REQUEST_WEIGHTS:
        raise ValueError("unsupported depth limit")
    return DEPTH_REQUEST_WEIGHTS[limit]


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


def parse_rpi_depth_snapshot(
    payload: dict,
) -> tuple[int, list[tuple[float, float]], list[tuple[float, float]]]:
    """Parse the official ``/fapi/v1/rpiDepth`` response.

    The endpoint is documented as including non-crossed RPI orders.  It uses
    the same snapshot tuple shape as the ordinary depth endpoint so the OBR can
    be reused without mixing the two books.
    """
    return parse_depth_snapshot(payload)


def fetch_rpi_depth_snapshot(
    symbol: str,
    *,
    base_url: str = FAPI_BASE,
    timeout: float = 10.0,
) -> tuple[int, list[tuple[float, float]], list[tuple[float, float]]]:
    """Fetch the public RPI depth snapshot (no API key).

    Binance documents limit=1000 as the only accepted value for this endpoint,
    with request weight 20.
    """
    query = urllib.parse.urlencode({"symbol": symbol.upper(), "limit": 1000})
    request = urllib.request.Request(
        f"{base_url}/fapi/v1/rpiDepth?{query}",
        headers={"User-Agent": "baq-hft-lab/0.1"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return parse_rpi_depth_snapshot(payload)
