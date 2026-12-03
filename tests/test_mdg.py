"""WebSocket endpoint and fake collection tests (no network)."""

from __future__ import annotations

import asyncio
import json

from baq_hft.mdg import CollectorStats, build_url, classify_stream, collect, split_streams
from baq_hft.run_g0_fault_injection import FlakyConnector


def test_classify_and_split() -> None:
    assert classify_stream("btcusdt@depth@100ms") == "public"
    assert classify_stream("btcusdt@bookTicker") == "public"
    assert classify_stream("btcusdt@rpiDepth@500ms") == "public"
    assert classify_stream("btcusdt@aggTrade") == "market"
    groups = split_streams(["btcusdt@depth@100ms", "btcusdt@aggTrade"])
    assert groups == {
        "public": ["btcusdt@depth@100ms"],
        "market": ["btcusdt@aggTrade"],
    }


def test_urls_use_2026_endpoints() -> None:
    assert build_url("public", ["btcusdt@depth@100ms"]).startswith(
        "wss://fstream.binance.com/public/stream?streams="
    )
    assert build_url("market", ["btcusdt@aggTrade"]).startswith(
        "wss://fstream.binance.com/market/stream?streams="
    )


class FakeWebSocket:
    def __init__(self, messages):
        self.messages = list(messages)

    async def recv(self):
        if self.messages:
            return self.messages.pop(0)
        await asyncio.sleep(0.02)
        return json.dumps({"stream": "idle", "data": {}})


class FakeConnector:
    def __init__(self):
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        ws = FakeWebSocket(
            [
                json.dumps({"stream": "btcusdt@aggTrade", "data": {"e": "aggTrade"}}),
                json.dumps({"stream": "btcusdt@depth@100ms", "data": {"e": "depthUpdate"}}),
            ]
        )

        class Context:
            async def __aenter__(self):
                return ws

            async def __aexit__(self, *exc):
                return False

        return Context()


def test_collect_splits_connections() -> None:
    connector = FakeConnector()
    events = []
    count = asyncio.run(
        collect(
            ["btcusdt@aggTrade", "btcusdt@depth@100ms"],
            events.append,
            seconds=0.1,
            connector=connector,
        )
    )
    assert count >= 2
    assert len(connector.urls) == 2
    assert all(event.recv_mono_ns > 0 for event in events)


def test_controlled_disconnect_reconnects() -> None:
    connector = FlakyConnector()
    stats = CollectorStats()
    count = asyncio.run(
        collect(
            ["btcusdt@depth@100ms"],
            lambda event: None,
            seconds=0.2,
            connector=connector,
            stats=stats,
            max_reconnects=2,
        )
    )
    assert count == 1
    assert stats.errors == 1
    assert stats.reconnects == 1
    assert stats.connections == 1
    assert stats.reconnect_latency_ms
    assert stats.reconnect_latency_ms[0] >= 0
