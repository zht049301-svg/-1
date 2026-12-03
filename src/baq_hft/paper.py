"""No-trade Paper control harness (used because Taker branch is NO-GO)."""

from __future__ import annotations

from dataclasses import dataclass

from baq_hft.features import FeatureVector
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


@dataclass(frozen=True)
class FeaturePaperDecision:
    timestamp_ns: int
    action: str
    research_action: str
    reason: str
    feature_digest: str


class ForwardFeaturePaper:
    """No-order forward paper harness.

    ``approved_strategy=False`` is the only valid setting while the Taker
    cost gate is NO-GO.  Research actions are retained for diagnostics but can
    never become fills in this harness.
    """

    def __init__(self, symbol: str, *, approved_strategy: bool = False) -> None:
        if approved_strategy:
            raise ValueError(
                "this harness is local Paper-only; no strategy is approved for fills"
            )
        self.symbol = symbol
        self.decisions: list[FeaturePaperDecision] = []

    def on_feature(self, feature: FeatureVector) -> None:
        self.decisions.append(
            FeaturePaperDecision(
                timestamp_ns=feature.timestamp_ns,
                action="NO_TRADE",
                research_action=feature.h09_action,
                reason="taker_cost_gate" if feature.h09_action != "NO_TRADE" else "no_trade_filter",
                feature_digest=feature.digest(),
            )
        )

    def summary(self) -> dict:
        research = [decision.research_action for decision in self.decisions]
        return {
            "symbol": self.symbol,
            "events": len(self.decisions),
            "trades": 0,
            "net_u": 0.0,
            "research_actions": {
                action: research.count(action)
                for action in sorted(set(research))
            },
            "reasons": sorted({decision.reason for decision in self.decisions}),
            "feature_digests": [decision.feature_digest for decision in self.decisions],
        }
