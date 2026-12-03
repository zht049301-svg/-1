"""Feature primitives and streaming H01-H09 research features.

The functions are deliberately pure and deterministic.  The streaming engine
only consumes an already validated ``LIVE_VALID`` book; it never repairs or
interpolates an invalid book.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import deque
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field

from baq_hft.obr import BookState, OrderBook
from baq_hft.validity import DataValidity

EPS = 1e-12


def tbi(buy_qty: float, sell_qty: float) -> float:
    return (buy_qty - sell_qty) / (buy_qty + sell_qty + EPS)


def tbi_from_trades(trades: Iterable[tuple[float, float, bool]]) -> tuple[float, float]:
    """Return (TBI_q, TBI_nq) from (q, nq, buyer_is_maker) trades."""
    buy_q = sell_q = buy_nq = sell_nq = 0.0
    for qty, normal_qty, maker in trades:
        if maker:
            sell_q += qty
            sell_nq += normal_qty
        else:
            buy_q += qty
            buy_nq += normal_qty
    return tbi(buy_q, sell_q), tbi(buy_nq, sell_nq)


def obi(bid_depth: float, ask_depth: float) -> float:
    return (bid_depth - ask_depth) / (bid_depth + ask_depth + EPS)


def multi_level_obi(bid_depths: list[float], ask_depths: list[float]) -> float:
    if len(bid_depths) != len(ask_depths):
        raise ValueError("bid/ask depth levels must match")
    return obi(sum(bid_depths), sum(ask_depths))


def microprice(best_bid: float, bid_qty: float, best_ask: float, ask_qty: float) -> float:
    depth = bid_qty + ask_qty
    if depth <= 0:
        return 0.0
    return (best_ask * bid_qty + best_bid * ask_qty) / depth


def ofi(
    prev_bid: float,
    prev_bid_qty: float,
    bid: float,
    bid_qty: float,
    prev_ask: float,
    prev_ask_qty: float,
    ask: float,
    ask_qty: float,
) -> float:
    bid_part = (bid_qty if bid >= prev_bid else 0.0) - (
        prev_bid_qty if bid <= prev_bid else 0.0
    )
    ask_part = (ask_qty if ask <= prev_ask else 0.0) - (
        prev_ask_qty if ask >= prev_ask else 0.0
    )
    return bid_part - ask_part


def _valid_level(level: tuple[float, float] | None) -> tuple[float, float]:
    if level is None:
        return 0.0, 0.0
    price, qty = level
    if price <= 0 or qty < 0:
        return 0.0, 0.0
    return float(price), float(qty)


def multi_level_ofi(
    prev_bids: list[tuple[float, float]],
    prev_asks: list[tuple[float, float]],
    bids: list[tuple[float, float]],
    asks: list[tuple[float, float]],
    *,
    levels: int = 5,
) -> float:
    """Sum the H01 best-level OFI over the first ``levels`` book levels.

    A missing level contributes zero.  Both books must already be sorted in
    market order (bids descending, asks ascending), as returned by
    ``OrderBook.depth``.
    """
    if levels <= 0:
        raise ValueError("levels must be positive")
    total = 0.0
    for index in range(levels):
        pb, qb = _valid_level(prev_bids[index] if index < len(prev_bids) else None)
        pa, qa = _valid_level(prev_asks[index] if index < len(prev_asks) else None)
        b, qb_now = _valid_level(bids[index] if index < len(bids) else None)
        a, qa_now = _valid_level(asks[index] if index < len(asks) else None)
        if pb <= 0 or pa <= 0 or b <= 0 or a <= 0:
            continue
        total += ofi(pb, qb, b, qb_now, pa, qa, a, qa_now)
    return total


def window_sum(values: Iterable[float], window: int) -> float:
    if window <= 0:
        raise ValueError("window must be positive")
    values_list = list(values)
    return sum(values_list[-window:])


def rolling_mean(values: Iterable[float]) -> float:
    values_list = list(values)
    if not values_list:
        return float("nan")
    return sum(values_list) / len(values_list)


def rolling_std(values: Iterable[float]) -> float:
    values_list = list(values)
    if len(values_list) < 2:
        return float("nan")
    mean = rolling_mean(values_list)
    variance = sum((value - mean) ** 2 for value in values_list) / len(values_list)
    return math.sqrt(variance)


def standardized_ofi(value: float, history: Iterable[float]) -> float:
    std = rolling_std(history)
    if not math.isfinite(std) or std <= EPS:
        return float("nan")
    return value / std


def momentum(mid: float, previous_mid: float) -> float:
    if mid <= 0 or previous_mid <= 0:
        raise ValueError("prices must be positive")
    return math.log(mid / previous_mid)


def reversal(momentum_value: float) -> float:
    return -momentum_value


def zscore(value: float, history: Iterable[float]) -> float:
    values = list(history)
    if len(values) < 2:
        return float("nan")
    mean = rolling_mean(values)
    std = rolling_std(values)
    if std <= EPS:
        return float("nan")
    return (value - mean) / std


def absorption(aggressive_volume: float, impact: float, depth: float) -> float:
    if aggressive_volume < 0 or impact < 0 or depth < 0:
        raise ValueError("absorption inputs must be non-negative")
    return aggressive_volume / (impact * depth + EPS)


def ofi_tbi_combo(ofi_z: float, tbi_q: float) -> float:
    """H03: equal-weight combination of standardized OFI and TBI_q.

    This is a research score, not an order instruction.
    """
    return 0.5 * ofi_z + 0.5 * tbi_q


def continuation_score(momentum_value: float, tbi_q: float) -> float:
    """H07: momentum conditioned on aggressive-flow sign.

    Positive means continuation-friendly; it remains a diagnostic until an
    experiment is pre-registered.
    """
    return momentum_value * tbi_q


@dataclass(frozen=True)
class H09Decision:
    action: str
    reasons: tuple[str, ...]
    spread_bps: float
    depth_notional: float
    age_ms: float | None

    def to_dict(self) -> dict:
        return asdict(self)


def no_trade_classifier(
    direction: str,
    *,
    validity: DataValidity,
    spread_bps: float,
    depth_notional: float,
    age_ms: float | None,
    max_spread_bps: float = 2.0,
    min_depth_notional: float = 100.0,
    max_age_ms: float = 1_000.0,
) -> H09Decision:
    """H09 gate.  It can only downgrade a research direction to NO_TRADE."""
    normalized = direction.upper()
    if normalized not in {"LONG_RESEARCH", "SHORT_RESEARCH"}:
        normalized = "NO_TRADE"
    reasons: list[str] = []
    if validity is not DataValidity.VALID:
        reasons.append(f"validity_{validity.value.lower()}")
    if spread_bps > max_spread_bps:
        reasons.append("spread_too_wide")
    if depth_notional < min_depth_notional:
        reasons.append("depth_too_thin")
    if age_ms is None or age_ms > max_age_ms:
        reasons.append("stale")
    action = "NO_TRADE" if reasons or normalized == "NO_TRADE" else normalized
    return H09Decision(
        action=action,
        reasons=tuple(reasons),
        spread_bps=spread_bps,
        depth_notional=depth_notional,
        age_ms=age_ms,
    )


@dataclass(frozen=True)
class FeatureVector:
    timestamp_ns: int
    mid: float
    spread_bps: float
    ofi_1l: float
    ofi_5l: float
    ofi_5s: float
    ofi_z: float
    tbi_q: float
    tbi_nq: float
    obi_1l: float
    obi_5l: float
    microprice: float
    microprice_edge_bps: float
    momentum_5s: float
    reversal_5s: float
    absorption: float
    h03_combo: float
    h07_continuation: float
    h09_action: str
    h09_reasons: tuple[str, ...]
    windows: dict[int, dict[str, float]] = field(default_factory=dict)

    def digest(self) -> str:
        payload = asdict(self)
        payload["h09_reasons"] = list(self.h09_reasons)
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, allow_nan=True).encode("utf-8")
        ).hexdigest()


class FeatureEngine:
    """Event-by-event implementation of H01-H09 for a single symbol.

    Windows are measured in nanoseconds.  ``update`` receives only information
    available at or before ``timestamp_ns``; future truncation therefore leaves
    every emitted vector unchanged.
    """

    def __init__(self, *, stale_after_ms: float = 1_000.0) -> None:
        if stale_after_ms <= 0:
            raise ValueError("stale_after_ms must be positive")
        self.stale_after_ms = stale_after_ms
        self._previous_depth: tuple[
            list[tuple[float, float]], list[tuple[float, float]]
        ] | None = None
        self._mid_history: deque[tuple[int, float]] = deque()
        self._ofi_history: deque[tuple[int, float]] = deque()
        self._vectors: list[FeatureVector] = []

    @property
    def vectors(self) -> list[FeatureVector]:
        return list(self._vectors)

    def _trim(self, now_ns: int) -> None:
        cutoff = now_ns - 60_000_000_000
        while self._mid_history and self._mid_history[0][0] < cutoff:
            self._mid_history.popleft()
        while self._ofi_history and self._ofi_history[0][0] < cutoff:
            self._ofi_history.popleft()

    def update(
        self,
        book: OrderBook,
        timestamp_ns: int,
        *,
        trades: Iterable[tuple[float, float, bool]] = (),
        validity: DataValidity = DataValidity.VALID,
        age_ms: float = 0.0,
    ) -> FeatureVector:
        if book.state is not BookState.LIVE_VALID:
            raise ValueError(f"feature engine requires LIVE_VALID, got {book.state.value}")
        trades_list = list(trades)
        bids, asks = book.depth(5)
        if not bids or not asks:
            raise ValueError("LIVE_VALID book must have both sides")
        best_bid, bid_qty = bids[0]
        best_ask, ask_qty = asks[0]
        mid = (best_bid + best_ask) / 2
        spread_bps = (best_ask - best_bid) / mid * 10_000
        bid_depth = sum(qty for _, qty in bids)
        ask_depth = sum(qty for _, qty in asks)
        obi_1l = obi(bid_qty, ask_qty)
        obi_5l = obi(bid_depth, ask_depth)
        mp = microprice(best_bid, bid_qty, best_ask, ask_qty)
        mp_edge_bps = (mp - mid) / mid * 10_000
        tbi_q, tbi_nq = tbi_from_trades(trades_list)
        if self._previous_depth is None:
            ofi_1l = 0.0
            ofi_5l = 0.0
        else:
            prev_bids, prev_asks = self._previous_depth
            ofi_1l = multi_level_ofi(prev_bids, prev_asks, bids, asks, levels=1)
            ofi_5l = multi_level_ofi(prev_bids, prev_asks, bids, asks, levels=5)
        self._previous_depth = (bids, asks)
        self._mid_history.append((timestamp_ns, mid))
        self._ofi_history.append((timestamp_ns, ofi_5l))
        self._trim(timestamp_ns)
        windows: dict[int, dict[str, float]] = {}
        for seconds in (1, 5, 10, 30, 60):
            cutoff = timestamp_ns - seconds * 1_000_000_000
            recent_mid = [value for ts, value in self._mid_history if ts >= cutoff]
            recent_ofi = [value for ts, value in self._ofi_history if ts >= cutoff]
            window_momentum = (
                momentum(mid, recent_mid[0]) if len(recent_mid) >= 2 else float("nan")
            )
            window_ofi = window_sum(recent_ofi, len(recent_ofi)) if recent_ofi else 0.0
            windows[seconds] = {
                "momentum": window_momentum,
                "reversal": reversal(window_momentum)
                if math.isfinite(window_momentum)
                else float("nan"),
                "ofi": window_ofi,
                "ofi_z": zscore(window_ofi, recent_ofi)
                if len(recent_ofi) >= 2
                else float("nan"),
            }
        five = windows[5]
        momentum_5s = five["momentum"]
        rev_5s = reversal(momentum_5s) if math.isfinite(momentum_5s) else float("nan")
        ofi_5s = five["ofi"]
        ofi_z = five["ofi_z"]
        agg_volume = sum(float(qty) for qty, _, _ in trades_list)
        impact = (
            abs(mid - mid / math.exp(windows[5]["momentum"]))
            if math.isfinite(windows[5]["momentum"])
            else 0.0
        )
        notional_depth = (bid_depth * best_bid) + (ask_depth * best_ask)
        h08 = absorption(agg_volume, impact, notional_depth)
        h03 = ofi_tbi_combo(ofi_z, tbi_q)
        h07 = continuation_score(momentum_5s, tbi_q)
        direction = (
            "LONG_RESEARCH"
            if math.isfinite(h03) and h03 > 0
            else "SHORT_RESEARCH"
            if math.isfinite(h03) and h03 < 0
            else "NO_TRADE"
        )
        h09 = no_trade_classifier(
            direction,
            validity=validity,
            spread_bps=spread_bps,
            depth_notional=notional_depth,
            age_ms=age_ms,
            max_age_ms=self.stale_after_ms,
        )
        vector = FeatureVector(
            timestamp_ns=timestamp_ns,
            mid=mid,
            spread_bps=spread_bps,
            ofi_1l=ofi_1l,
            ofi_5l=ofi_5l,
            ofi_5s=ofi_5s,
            ofi_z=ofi_z,
            tbi_q=tbi_q,
            tbi_nq=tbi_nq,
            obi_1l=obi_1l,
            obi_5l=obi_5l,
            microprice=mp,
            microprice_edge_bps=mp_edge_bps,
            momentum_5s=momentum_5s,
            reversal_5s=rev_5s,
            absorption=h08,
            h03_combo=h03,
            h07_continuation=h07,
            h09_action=h09.action,
            h09_reasons=h09.reasons,
            windows=windows,
        )
        self._vectors.append(vector)
        return vector


def feature_digest(vectors: Iterable[FeatureVector]) -> str:
    return hashlib.sha256(
        "\n".join(vector.digest() for vector in vectors).encode("utf-8")
    ).hexdigest()
