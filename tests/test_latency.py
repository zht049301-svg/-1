"""Latency probe tests (no network)."""

from __future__ import annotations

import pytest

from baq_hft.latency import LatencySample, parse_server_time, probe_once, run_probe, summarize


def test_summarize_percentiles() -> None:
    result = summarize([1.0, 2.0, 3.0, 4.0, 5.0])
    assert result["count"] == 5
    assert result["min"] == 1.0
    assert result["p50"] == 3.0
    assert result["max"] == 5.0
    assert result["mean"] == 3.0


def test_summarize_rejects_empty() -> None:
    with pytest.raises(ValueError):
        summarize([])


def test_parse_server_time_requires_integer() -> None:
    assert parse_server_time({"serverTime": 1_700_000_000_000}) == 1_700_000_000_000
    with pytest.raises(ValueError):
        parse_server_time({})


def test_probe_once_computes_rtt_and_offset() -> None:
    wall = iter([1_000_000_000_000, 1_040_000_000_000])
    counter = iter([0, 20_000_000])

    sample = probe_once(
        clock_ns=lambda: next(wall),
        counter_ns=lambda: next(counter),
        fetch=lambda url: {"serverTime": 1_020_000},
    )
    assert sample.rtt_ms == 20.0
    assert sample.offset_ms == pytest.approx(0.0)


def test_run_probe_aggregates_without_sleeping() -> None:
    calls = {"n": 0}

    def fake_probe() -> LatencySample:
        calls["n"] += 1
        return LatencySample(rtt_ms=float(calls["n"]), offset_ms=0.5)

    result = run_probe(3, 0.0, probe=fake_probe, sleep=lambda _: None)
    assert calls["n"] == 3
    assert result["rtt_ms"]["p50"] == 2.0
    assert result["samples"] == 3
    assert result["exchange_internal_latency"] == "UNKNOWN"
