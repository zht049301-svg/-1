"""Public-endpoint latency probe (read-only, no API key).

Measures client-to-edge round-trip time and the client clock offset implied by
the exchange server time.  It does not measure exchange-internal matching
latency, order acknowledgement latency or network jitter inside the venue;
those remain UNKNOWN without an authenticated order path.
"""

from __future__ import annotations

import json
import time
import urllib.request
from dataclasses import dataclass

FAPI_TIME_URL = "https://fapi.binance.com/fapi/v1/time"


def summarize(values: list[float]) -> dict:
    """Deterministic percentile summary (linear interpolation)."""
    if not values:
        raise ValueError("values must not be empty")
    ordered = sorted(float(value) for value in values)
    if any(value < 0 for value in ordered):
        raise ValueError("values must be non-negative")

    def quantile(q: float) -> float:
        if len(ordered) == 1:
            return ordered[0]
        position = q * (len(ordered) - 1)
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        fraction = position - lower
        return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction

    return {
        "count": len(ordered),
        "min": ordered[0],
        "p50": quantile(0.50),
        "p90": quantile(0.90),
        "p99": quantile(0.99),
        "max": ordered[-1],
        "mean": sum(ordered) / len(ordered),
    }


@dataclass(frozen=True)
class LatencySample:
    rtt_ms: float
    offset_ms: float


def parse_server_time(payload: dict) -> int:
    server_time = payload.get("serverTime")
    if not isinstance(server_time, int):
        raise ValueError("payload missing integer serverTime")
    return server_time


def probe_once(
    *,
    clock_ns=time.time_ns,
    counter_ns=time.perf_counter_ns,
    fetch=None,
) -> LatencySample:
    """One HTTPS round trip to the public time endpoint."""
    if fetch is None:

        def fetch(url: str) -> dict:
            with urllib.request.urlopen(url, timeout=5.0) as response:
                return json.loads(response.read().decode("utf-8"))

    start_wall = clock_ns()
    start_counter = counter_ns()
    payload = fetch(FAPI_TIME_URL)
    end_counter = counter_ns()
    end_wall = clock_ns()
    server_time_ns = parse_server_time(payload) * 1_000_000
    rtt_ns = end_counter - start_counter
    midpoint = (start_wall + end_wall) // 2
    return LatencySample(
        rtt_ms=rtt_ns / 1_000_000,
        offset_ms=(server_time_ns - midpoint) / 1_000_000,
    )


def run_probe(
    samples: int = 30,
    interval_s: float = 0.25,
    *,
    probe=probe_once,
    sleep=time.sleep,
) -> dict:
    if samples <= 0:
        raise ValueError("samples must be positive")
    if interval_s < 0:
        raise ValueError("interval_s must be non-negative")
    results: list[LatencySample] = []
    for index in range(samples):
        results.append(probe())
        if index + 1 < samples and interval_s:
            sleep(interval_s)
    rtt = summarize([item.rtt_ms for item in results])
    offsets = [item.offset_ms for item in results]
    return {
        "endpoint": FAPI_TIME_URL,
        "samples": samples,
        "rtt_ms": rtt,
        "clock_offset_ms": {
            "p50": summarize([abs(value) for value in offsets])["p50"],
            "min_signed": min(offsets),
            "max_signed": max(offsets),
        },
        "scope": "CLIENT_TO_EDGE_HTTPS_RTT",
        "exchange_internal_latency": "UNKNOWN",
        "order_ack_latency": "UNKNOWN",
    }
