"""No-trade Paper control harness (used because Taker branch is NO-GO)."""

from __future__ import annotations

from dataclasses import dataclass

from baq_hft.obr import BookView


@dataclass(frozen=True)
class PaperDecision:
    last_update_id: int
    state: str
    action: str
    reason: str


class NoTradePaper:
    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        self.decisions: list[PaperDecision] = []

    def on_book(self, view: BookView) -> None:
        reason = (
            "taker_cost_gate"
            if view.state.value == "LIVE_VALID"
            else f"book_{view.state.value.lower()}"
        )
        self.decisions.append(
            PaperDecision(
                last_update_id=view.last_update_id,
                state=view.state.value,
                action="NO_TRADE",
                reason=reason,
            )
        )

    def summary(self) -> dict:
        return {
            "symbol": self.symbol,
            "events": len(self.decisions),
            "trades": 0,
            "net_u": 0.0,
            "actions": {"NO_TRADE": len(self.decisions)},
            "reasons": sorted({item.reason for item in self.decisions}),
        }
