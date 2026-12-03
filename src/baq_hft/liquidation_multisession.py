"""Non-overlapping multi-session liquidation event selection."""

from __future__ import annotations

from dataclasses import dataclass

from baq_hft.liquidation import LiquidationWindow


@dataclass(frozen=True)
class SelectedLiquidationWindow:
    window: LiquidationWindow
    session: str

    def to_dict(self) -> dict:
        return {
            "window": self.window.to_dict(),
            "session": self.session,
        }


def select_non_overlapping(
    windows: list[tuple[str, LiquidationWindow]],
    *,
    min_gap_ms: int = 15 * 60_000,
    majors: tuple[str, ...] = ("BTCUSDT", "ETHUSDT", "SOLUSDT"),
) -> list[SelectedLiquidationWindow]:
    if min_gap_ms <= 0:
        raise ValueError("min_gap_ms must be positive")
    eligible = [
        (session, window)
        for session, window in windows
        if any(symbol in majors for symbol in window.symbols)
    ]
    eligible.sort(key=lambda item: (item[1].window_start_ms, item[0]))
    selected = []
    last_start = None
    for session, window in eligible:
        if last_start is not None and window.window_start_ms - last_start < min_gap_ms:
            continue
        selected.append(SelectedLiquidationWindow(window=window, session=session))
        last_start = window.window_start_ms
    return selected
