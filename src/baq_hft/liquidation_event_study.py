"""Observational event study around liquidation snapshot windows."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from statistics import mean, median

from baq_hft.liquidation import LiquidationWindow


@dataclass(frozen=True)
class EventReturn:
    window_start_ms: int
    symbol: str
    side: str
    entry_close: float
    pre_5m_bps: float
    post_1m_bps: float | None
    post_5m_bps: float | None
    post_15m_bps: float | None

    def to_dict(self) -> dict:
        return asdict(self)


def _bps(new: float, old: float) -> float:
    if old <= 0:
        raise ValueError("price must be positive")
    return (new / old - 1) * 10_000


def event_return(
    *,
    window_start_ms: int,
    symbol: str,
    side: str,
    rows: list[tuple[int, float, float, float, float, float, int]],
) -> EventReturn:
    if not rows:
        raise ValueError("rows must not be empty")
    event_index = None
    for index, row in enumerate(rows):
        if row[0] <= window_start_ms <= row[6]:
            event_index = index
            break
    if event_index is None:
        raise ValueError("no kline covers liquidation window")
    entry_index = max(0, event_index - 1)
    entry = rows[entry_index][4]
    pre_index = max(0, entry_index - 5)

    def future(bars: int) -> float | None:
        target = event_index + bars - 1
        if target >= len(rows):
            return None
        return _bps(rows[target][4], entry)

    return EventReturn(
        window_start_ms=window_start_ms,
        symbol=symbol,
        side=side,
        entry_close=entry,
        pre_5m_bps=_bps(entry, rows[pre_index][4]),
        post_1m_bps=future(1),
        post_5m_bps=future(5),
        post_15m_bps=future(15),
    )


def summarize_event_returns(results: list[EventReturn]) -> dict:
    if not results:
        return {"events": 0, "status": "OBSERVATION_ONLY"}

    def stats(values: list[float]) -> dict:
        if not values:
            return {"count": 0}
        return {
            "count": len(values),
            "mean_bps": mean(values),
            "median_bps": median(values),
            "positive_share": sum(value > 0 for value in values) / len(values),
        }

    grouped = {}
    for side in ("BUY", "SELL"):
        subset = [item for item in results if item.side == side]
        grouped[side] = {
            "post_1m": stats([item.post_1m_bps for item in subset if item.post_1m_bps is not None]),
            "post_5m": stats([item.post_5m_bps for item in subset if item.post_5m_bps is not None]),
            "post_15m": stats(
                [item.post_15m_bps for item in subset if item.post_15m_bps is not None]
            ),
        }
    return {
        "events": len(results),
        "by_side": grouped,
        "status": "OBSERVATION_ONLY",
        "note": "1m close observation; not executable fills and not a strategy verdict",
    }


def top_windows(
    windows: list[LiquidationWindow],
    *,
    limit: int = 8,
    min_notional: float = 20_000.0,
) -> list[LiquidationWindow]:
    if limit <= 0 or min_notional < 0:
        raise ValueError("invalid window selection")
    eligible = [window for window in windows if window.total_notional >= min_notional]
    return sorted(eligible, key=lambda window: window.total_notional, reverse=True)[:limit]
