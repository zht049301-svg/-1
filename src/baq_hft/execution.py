"""Cost-aware execution models for P6/P7.

All queue, latency, slippage, maintenance-margin, and depth-shock numbers in
this module are *research assumptions* unless a caller supplies a measured
quote.  Results are labelled accordingly and never become live-order code.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Iterable


@dataclass(frozen=True)
class Level:
    price: float
    qty: float


@dataclass(frozen=True)
class BookSnapshot:
    timestamp_ns: int
    bids: tuple[Level, ...]
    asks: tuple[Level, ...]
    source: str = "ASSUMED_QUOTE"

    @classmethod
    def from_levels(
        cls,
        timestamp_ns: int,
        bids: Iterable[tuple[float, float]],
        asks: Iterable[tuple[float, float]],
        *,
        source: str = "ASSUMED_QUOTE",
    ) -> "BookSnapshot":
        return cls(
            timestamp_ns=int(timestamp_ns),
            bids=tuple(Level(float(price), float(qty)) for price, qty in bids),
            asks=tuple(Level(float(price), float(qty)) for price, qty in asks),
            source=source,
        )

    def normalized(self) -> "BookSnapshot":
        return BookSnapshot(
            timestamp_ns=self.timestamp_ns,
            bids=tuple(
                sorted(
                    (level for level in self.bids if level.qty > 0),
                    key=lambda level: level.price,
                    reverse=True,
                )
            ),
            asks=tuple(
                sorted(
                    (level for level in self.asks if level.qty > 0),
                    key=lambda level: level.price,
                )
            ),
            source=self.source,
        )

    @property
    def mid(self) -> float | None:
        if not self.bids or not self.asks:
            return None
        return (self.bids[0].price + self.asks[0].price) / 2

    @property
    def spread_bps(self) -> float | None:
        mid = self.mid
        if mid is None or mid <= 0:
            return None
        return (self.asks[0].price - self.bids[0].price) / mid * 10_000


@dataclass(frozen=True)
class Fill:
    side: str
    requested_qty: float
    filled_qty: float
    vwap: float | None
    notional: float
    fee_quote: float
    levels_consumed: int
    complete: bool
    reason: str
    source: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class RoundTrip:
    side: str
    entry: Fill
    exit: Fill
    gross_pnl: float
    fees: float
    funding: float
    net_pnl: float
    net_bps: float
    latency_ms: float
    assumptions: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class OrderCheck:
    allowed: bool
    reason: str
    notional: float
    required_margin: float
    max_notional: float


@dataclass(frozen=True)
class AccountConstraints:
    equity_u: float = 50.0
    leverage: float = 5.0
    min_notional_u: float = 50.0
    qty_step: float = 0.001
    maintenance_margin_rate: float = 0.004
    taker_fee_bps: float = 5.0
    maker_fee_bps: float = 2.0

    def __post_init__(self) -> None:
        if (
            self.equity_u <= 0
            or self.leverage <= 0
            or self.min_notional_u < 0
            or self.qty_step <= 0
            or not 0 <= self.maintenance_margin_rate < 1
        ):
            raise ValueError("invalid account constraints")

    @property
    def max_notional(self) -> float:
        return self.equity_u * self.leverage

    def round_qty(self, qty: float) -> float:
        if qty < 0:
            raise ValueError("qty must be non-negative")
        return math.floor(qty / self.qty_step + 1e-12) * self.qty_step

    def check_notional(self, notional: float) -> OrderCheck:
        required = notional / self.leverage
        if notional < self.min_notional_u:
            return OrderCheck(False, "below_min_notional", notional, required, self.max_notional)
        if required > self.equity_u:
            return OrderCheck(False, "insufficient_margin", notional, required, self.max_notional)
        return OrderCheck(True, "ok", notional, required, self.max_notional)

    def liquidation_price(self, side: str, entry_price: float) -> float:
        """Simple isolated-margin approximation, marked as an assumption.

        It ignores funding, cross-margin offsets, tiered maintenance margin and
        exchange-specific liquidation fees.  It is a stress input, not an
        exchange prediction.
        """
        side = side.upper()
        if side not in {"LONG", "SHORT"} or entry_price <= 0:
            raise ValueError("side must be LONG/SHORT and price positive")
        initial_margin_per_unit = entry_price / self.leverage
        maintenance_per_unit = entry_price * self.maintenance_margin_rate
        buffer_per_unit = max(0.0, initial_margin_per_unit - maintenance_per_unit)
        return entry_price - buffer_per_unit if side == "LONG" else entry_price + buffer_per_unit


def walk_levels(
    levels: Iterable[Level],
    qty: float,
    *,
    buy: bool,
    slippage_bps: float = 0.0,
) -> tuple[float, float, int]:
    """Consume visible levels and return ``(filled_qty, vwap, levels_used)``."""
    if qty <= 0:
        return 0.0, 0.0, 0
    if slippage_bps < 0:
        raise ValueError("slippage_bps must be non-negative")
    remaining = qty
    total_qty = 0.0
    total_quote = 0.0
    used = 0
    slip = slippage_bps / 10_000
    for level in sorted(levels, key=lambda item: item.price, reverse=not buy):
        if level.qty <= 0:
            continue
        take = min(remaining, level.qty)
        if take <= 0:
            break
        price = level.price * (1 + slip if buy else 1 - slip)
        total_qty += take
        total_quote += take * price
        remaining -= take
        used += 1
        if remaining <= 1e-12:
            break
    if total_qty <= 0:
        return 0.0, 0.0, 0
    return total_qty, total_quote / total_qty, used


def taker_fill(
    snapshot: BookSnapshot,
    side: str,
    qty: float,
    *,
    fee_bps: float = 5.0,
    slippage_bps: float = 0.0,
    partial_ratio: float = 1.0,
    source: str | None = None,
) -> Fill:
    side = side.upper()
    if side not in {"LONG", "SHORT"}:
        raise ValueError("side must be LONG or SHORT")
    if not 0 <= partial_ratio <= 1:
        raise ValueError("partial_ratio must be in [0,1]")
    requested = max(0.0, qty)
    target = requested * partial_ratio
    book = snapshot.normalized()
    levels = book.asks if side == "LONG" else book.bids
    filled, vwap, used = walk_levels(
        levels,
        target,
        buy=side == "LONG",
        slippage_bps=slippage_bps,
    )
    notional = filled * vwap
    fee = notional * fee_bps / 10_000
    complete = filled + 1e-12 >= target and target > 0
    reason = "filled" if complete else ("no_liquidity" if filled == 0 else "partial_depth")
    return Fill(
        side=side,
        requested_qty=requested,
        filled_qty=filled,
        vwap=vwap if filled else None,
        notional=notional,
        fee_quote=fee,
        levels_consumed=used,
        complete=complete,
        reason=reason,
        source=source or book.source,
    )


def quote_at_latency(
    quotes: Iterable[BookSnapshot],
    signal_ns: int,
    latency_ms: float,
) -> BookSnapshot | None:
    """Return the first quote at or after ``signal_ns + latency``.

    This keeps the latency scenario separate from price generation.  It does
    not interpolate or use a future quote silently.
    """
    if latency_ms < 0:
        raise ValueError("latency_ms must be non-negative")
    target = int(signal_ns + latency_ms * 1_000_000)
    for quote in sorted(quotes, key=lambda item: item.timestamp_ns):
        if quote.timestamp_ns >= target:
            return quote
    return None


def midprice_return(entry_mid: float, exit_mid: float) -> float:
    """E0 diagnostic return; no spread, fee or fill assumption."""
    if entry_mid <= 0 or exit_mid <= 0:
        raise ValueError("mid prices must be positive")
    return exit_mid / entry_mid - 1


def taker_round_trip(
    *,
    side: str,
    entry: BookSnapshot,
    exit: BookSnapshot,
    qty: float,
    latency_ms: float,
    fee_bps: float = 5.0,
    slippage_bps: float = 0.0,
    partial_ratio: float = 1.0,
    funding_quote: float = 0.0,
) -> RoundTrip:
    if latency_ms < 0:
        raise ValueError("latency_ms must be non-negative")
    entry_fill = taker_fill(
        entry,
        side,
        qty,
        fee_bps=fee_bps,
        slippage_bps=slippage_bps,
        partial_ratio=partial_ratio,
        source=f"{entry.source}+latency:{latency_ms}ms",
    )
    exit_side = "SHORT" if side.upper() == "LONG" else "LONG"
    exit_fill = taker_fill(
        exit,
        exit_side,
        entry_fill.filled_qty,
        fee_bps=fee_bps,
        slippage_bps=slippage_bps,
        source=f"{exit.source}+latency:{latency_ms}ms",
    )
    if entry_fill.vwap is None or exit_fill.vwap is None:
        gross = 0.0
        net_bps = -math.inf
    else:
        direction = 1.0 if side.upper() == "LONG" else -1.0
        gross = direction * (exit_fill.vwap - entry_fill.vwap) * entry_fill.filled_qty
        net = gross - entry_fill.fee_quote - exit_fill.fee_quote - funding_quote
        net_bps = net / max(entry_fill.notional, 1e-12) * 10_000
    net = gross - entry_fill.fee_quote - exit_fill.fee_quote - funding_quote
    return RoundTrip(
        side=side.upper(),
        entry=entry_fill,
        exit=exit_fill,
        gross_pnl=gross,
        fees=entry_fill.fee_quote + exit_fill.fee_quote,
        funding=funding_quote,
        net_pnl=net,
        net_bps=net_bps,
        latency_ms=latency_ms,
        assumptions=(
            "visible depth only",
            "fixed taker fee",
            "fixed slippage bps",
            "latency scenario is ASSUMED, not exchange-measured",
        ),
    )


@dataclass(frozen=True)
class MakerFill:
    side: str
    requested_qty: float
    filled_qty: float
    remaining_qty: float
    queue_ahead: float
    trade_volume: float
    price: float
    complete: bool
    reason: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class MakerRoundTrip:
    entry: MakerFill
    exit: MakerFill
    gross_pnl: float
    fees: float
    net_pnl: float
    net_bps: float
    assumptions: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def maker_queue_fill(
    *,
    side: str,
    price: float,
    qty: float,
    queue_ahead: float,
    trade_volume: float,
    cancel_ahead: float = 0.0,
) -> MakerFill:
    """Conservative maker queue model (E3, not a pass criterion).

    The trade volume at our price first consumes the queue ahead; only the
    residual can fill our order.  This sidesteps the unsupported assumption
    that a touch automatically fills the entire maker order.
    """
    side = side.upper()
    if side not in {"LONG", "SHORT"}:
        raise ValueError("side must be LONG or SHORT")
    if min(price, qty, queue_ahead, trade_volume, cancel_ahead) < 0:
        raise ValueError("maker inputs must be non-negative")
    effective_ahead = max(0.0, queue_ahead - cancel_ahead)
    available = max(0.0, trade_volume - effective_ahead)
    filled = min(qty, available)
    remaining = max(0.0, qty - filled)
    reason = "filled" if remaining <= 1e-12 else "queue_not_reached"
    return MakerFill(
        side=side,
        requested_qty=qty,
        filled_qty=filled,
        remaining_qty=remaining,
        queue_ahead=effective_ahead,
        trade_volume=trade_volume,
        price=price,
        complete=remaining <= 1e-12,
        reason=reason,
    )


def maker_round_trip(
    *,
    entry: BookSnapshot,
    exit: BookSnapshot,
    qty: float,
    entry_queue_ahead: float,
    exit_queue_ahead: float,
    entry_trade_volume: float,
    exit_trade_volume: float,
    maker_fee_bps: float = 2.0,
) -> MakerRoundTrip:
    """E3 maker round trip; queue position is an explicit assumption."""
    entry_book = entry.normalized()
    exit_book = exit.normalized()
    if not entry_book.bids or not exit_book.asks:
        raise ValueError("maker round trip requires bid and ask quotes")
    entry_fill = maker_queue_fill(
        side="LONG",
        price=entry_book.bids[0].price,
        qty=qty,
        queue_ahead=entry_queue_ahead,
        trade_volume=entry_trade_volume,
    )
    exit_fill = maker_queue_fill(
        side="SHORT",
        price=exit_book.asks[0].price,
        qty=entry_fill.filled_qty,
        queue_ahead=exit_queue_ahead,
        trade_volume=exit_trade_volume,
    )
    filled = min(entry_fill.filled_qty, exit_fill.filled_qty)
    gross = (exit_book.asks[0].price - entry_book.bids[0].price) * filled
    fees = (
        entry_book.bids[0].price * entry_fill.filled_qty
        + exit_book.asks[0].price * exit_fill.filled_qty
    ) * maker_fee_bps / 10_000
    net = gross - fees
    entry_notional = entry_book.bids[0].price * max(entry_fill.filled_qty, 1e-12)
    return MakerRoundTrip(
        entry=entry_fill,
        exit=exit_fill,
        gross_pnl=gross,
        fees=fees,
        net_pnl=net,
        net_bps=net / entry_notional * 10_000,
        assumptions=(
            "E3 maker queue, not a pass criterion",
            "queue-ahead supplied as an assumption",
            "visible trade volume only",
            "no funding inside the short horizon",
        ),
    )


@dataclass(frozen=True)
class StressCase:
    name: str
    spread_multiplier: float = 1.0
    slippage_bps: float = 0.0
    latency_ms: float = 50.0
    depth_factor: float = 1.0
    partial_ratio: float = 1.0
    label: str = "ASSUMED"


def stressed_snapshot(snapshot: BookSnapshot, case: StressCase) -> BookSnapshot:
    if case.spread_multiplier <= 0 or case.depth_factor <= 0:
        raise ValueError("stress multipliers must be positive")
    book = snapshot.normalized()
    if not book.bids or not book.asks:
        return book
    mid = (book.bids[0].price + book.asks[0].price) / 2
    half_spread = (book.asks[0].price - book.bids[0].price) / 2 * case.spread_multiplier
    bids = [
        Level(mid - half_spread - (book.bids[0].price - level.price), level.qty / case.depth_factor)
        for level in book.bids
    ]
    asks = [
        Level(mid + half_spread + (level.price - book.asks[0].price), level.qty / case.depth_factor)
        for level in book.asks
    ]
    return BookSnapshot(book.timestamp_ns, tuple(bids), tuple(asks), f"{book.source}+{case.name}")


def run_stress(
    *,
    side: str,
    entry: BookSnapshot,
    exit: BookSnapshot,
    qty: float,
    cases: Iterable[StressCase],
) -> list[dict]:
    results = []
    for case in cases:
        stressed_entry = stressed_snapshot(entry, case)
        stressed_exit = stressed_snapshot(exit, case)
        result = taker_round_trip(
            side=side,
            entry=stressed_entry,
            exit=stressed_exit,
            qty=qty,
            latency_ms=case.latency_ms,
            slippage_bps=case.slippage_bps,
            partial_ratio=case.partial_ratio,
        )
        payload = result.to_dict()
        payload["scenario"] = asdict(case)
        results.append(payload)
    return results


DEFAULT_STRESS_CASES = (
    StressCase("base", spread_multiplier=1.0, slippage_bps=0.0, latency_ms=50.0),
    StressCase("wide_spread", spread_multiplier=2.0, slippage_bps=5.0, latency_ms=100.0),
    StressCase("thin_book", spread_multiplier=1.5, depth_factor=3.0, latency_ms=100.0),
    StressCase("latency_250ms", latency_ms=250.0, slippage_bps=5.0),
    StressCase("latency_500ms", latency_ms=500.0, slippage_bps=10.0),
    StressCase("partial_50pct", partial_ratio=0.5, slippage_bps=10.0),
)
