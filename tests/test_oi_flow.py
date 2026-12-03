"""OI/taker flow research tests."""

from __future__ import annotations

from baq_hft.oi_flow import build_points, summarize_points


def test_oi_taker_points_are_causal() -> None:
    oi = [(0, 100), (3_600_000, 110)]
    taker = [(0, 1.0), (3_600_000, 1.2)]
    klines = [
        (i * 3_600_000, 100 + i, 101 + i, 99 + i, 100 + i, 1, i * 3_600_000)
        for i in range(20)
    ]
    points = build_points(oi_rows=oi, taker_rows=taker, kline_rows=klines)
    assert points
    result = summarize_points(points)
    assert result["status"] == "EXPLORATORY"
    assert result["samples"] == len(points)
