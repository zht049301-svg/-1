"""Market data gateway: endpoint builders (network layer comes in P1)."""

from __future__ import annotations

PUBLIC_BASE = "wss://fstream.binance.com/public"
MARKET_BASE = "wss://fstream.binance.com/market"
PUBLIC_MARKERS = ("@depth", "@bookTicker")


def classify_stream(stream: str) -> str:
    return "public" if any(marker in stream for marker in PUBLIC_MARKERS) else "market"


def build_url(category: str, streams: list[str]) -> str:
    if not streams:
        raise ValueError("streams must not be empty")
    base = PUBLIC_BASE if category == "public" else MARKET_BASE
    return f"{base}/stream?streams={'/'.join(streams)}"
