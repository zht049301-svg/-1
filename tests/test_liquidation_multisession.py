"""Multi-session liquidation selection tests."""

from __future__ import annotations

from baq_hft.liquidation import LiquidationWindow
from baq_hft.liquidation_multisession import select_non_overlapping


def window(start: int, symbols=("BTCUSDT",)) -> LiquidationWindow:
    return LiquidationWindow(
        window_start_ms=start,
        count=2,
        buy_notional=25_000,
        sell_notional=0,
        total_notional=25_000,
        imbalance=1.0,
        symbols=symbols,
    )


def test_selection_is_chronological_and_non_overlapping() -> None:
    values = [
        ("a", window(0)),
        ("a", window(60_000)),
        ("b", window(1_000_000)),
        ("b", window(1_500_000)),
    ]
    selected = select_non_overlapping(values, min_gap_ms=900_000)
    assert [item.window.window_start_ms for item in selected] == [0, 1_000_000]
