"""OI/taker-flow exploratory IC calculations."""

from __future__ import annotations

from dataclasses import dataclass

from baq_hft.validation import spearman_ic


@dataclass(frozen=True)
class OIFlowPoint:
    timestamp_ms: int
    oi_change_1h: float
    taker_ratio: float
    forward_1h_bps: float
    forward_4h_bps: float


def _last_at_or_before(rows: list[tuple[int, float]], timestamp: int) -> float | None:
    value = None
    for ts, item in rows:
        if ts > timestamp:
            break
        value = item
    return value


def build_points(
    *,
    oi_rows: list[tuple[int, float]],
    taker_rows: list[tuple[int, float]],
    kline_rows: list[tuple[int, float, float, float, float, float, int]],
    lookback_ms: int = 3_600_000,
) -> list[OIFlowPoint]:
    points = []
    for index in range(4, len(kline_rows) - 4):
        timestamp = kline_rows[index][0]
        oi_now = _last_at_or_before(oi_rows, timestamp)
        oi_old = _last_at_or_before(oi_rows, timestamp - lookback_ms)
        taker = _last_at_or_before(taker_rows, timestamp)
        if not oi_now or not oi_old or taker is None:
            continue
        entry = kline_rows[index][4]
        forward_1h = (kline_rows[index + 1][4] / entry - 1) * 10_000
        forward_4h = (kline_rows[index + 4][4] / entry - 1) * 10_000
        points.append(
            OIFlowPoint(
                timestamp_ms=timestamp,
                oi_change_1h=oi_now / oi_old - 1,
                taker_ratio=taker,
                forward_1h_bps=forward_1h,
                forward_4h_bps=forward_4h,
            )
        )
    return points


def summarize_points(points: list[OIFlowPoint]) -> dict:
    if len(points) < 3:
        return {
            "samples": len(points),
            "status": "INSUFFICIENT_SAMPLE",
        }
    return {
        "samples": len(points),
        "status": "EXPLORATORY",
        "oi_ic_1h": spearman_ic(
            [point.oi_change_1h for point in points],
            [point.forward_1h_bps for point in points],
        ),
        "oi_ic_4h": spearman_ic(
            [point.oi_change_1h for point in points],
            [point.forward_4h_bps for point in points],
        ),
        "taker_ic_1h": spearman_ic(
            [point.taker_ratio for point in points],
            [point.forward_1h_bps for point in points],
        ),
        "taker_ic_4h": spearman_ic(
            [point.taker_ratio for point in points],
            [point.forward_4h_bps for point in points],
        ),
    }
