"""Market data gateway: endpoint builders and public WebSocket collection."""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import asdict, dataclass, field
from typing import Callable, Iterable

from websockets.asyncio.client import connect

from baq_hft.events import RawEvent

PUBLIC_BASE = "wss://fstream.binance.com/public"
MARKET_BASE = "wss://fstream.binance.com/market"
PUBLIC_MARKERS = ("@depth", "@rpiDepth", "@bookTicker")


@dataclass
class CollectorStats:
    connections: int = 0
    reconnects: int = 0
    errors: int = 0
    messages: int = 0
    last_error: str | None = None
    reconnect_latency_ms: list[float] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def classify_stream(stream: str) -> str:
    return "public" if any(marker in stream for marker in PUBLIC_MARKERS) else "market"


def build_url(category: str, streams: list[str]) -> str:
    if not streams:
        raise ValueError("streams must not be empty")
    base = PUBLIC_BASE if category == "public" else MARKET_BASE
    return f"{base}/stream?streams={'/'.join(streams)}"


def split_streams(streams: Iterable[str]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {"public": [], "market": []}
    for stream in streams:
        groups[classify_stream(stream)].append(stream)
    return {key: value for key, value in groups.items() if value}


async def _collect_group(
    category: str,
    streams: list[str],
    sink: Callable[[RawEvent], None],
    seconds: float,
    connector=connect,
    stats: CollectorStats | None = None,
    max_reconnects: int = 5,
    backoff_seconds: float = 0.05,
) -> int:
    count = 0
    deadline = asyncio.get_running_loop().time() + seconds
    reconnect_count = 0
    failure_started: float | None = None
    while True:
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining <= 0:
            break
        try:
            async with connector(build_url(category, streams)) as websocket:
                if stats:
                    stats.connections += 1
                    if failure_started is not None:
                        stats.reconnect_latency_ms.append(
                            (time.perf_counter() - failure_started) * 1000
                        )
                        failure_started = None
                while True:
                    remaining = deadline - asyncio.get_running_loop().time()
                    if remaining <= 0:
                        return count
                    try:
                        raw = await asyncio.wait_for(websocket.recv(), remaining)
                    except asyncio.TimeoutError:
                        return count
                    payload = json.loads(raw)
                    stream = str(payload.get("stream", streams[0]))
                    sink(
                        RawEvent(
                            connection_id=category,
                            stream_type=stream,
                            recv_wall_ns=time.time_ns(),
                            recv_mono_ns=time.perf_counter_ns(),
                            payload=payload,
                        )
                    )
                    count += 1
                    if stats:
                        stats.messages += 1
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            failure_started = time.perf_counter()
            if stats:
                stats.errors += 1
                stats.last_error = f"{type(exc).__name__}: {exc}"
            if reconnect_count >= max_reconnects:
                break
            reconnect_count += 1
            if stats:
                stats.reconnects += 1
            await asyncio.sleep(min(backoff_seconds * (2 ** (reconnect_count - 1)), 1.0))
    return count


async def collect(
    streams: Iterable[str],
    sink: Callable[[RawEvent], None],
    seconds: float,
    connector=connect,
    stats: CollectorStats | None = None,
    max_reconnects: int = 5,
) -> int:
    groups = split_streams(streams)
    tasks = [
        asyncio.create_task(
            _collect_group(
                category,
                values,
                sink,
                seconds,
                connector,
                stats,
                max_reconnects,
            )
        )
        for category, values in groups.items()
    ]
    counts = await asyncio.gather(*tasks)
    return sum(counts)
