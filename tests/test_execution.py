"""Execution model tests for depth, partial fills, margin and queue."""

from __future__ import annotations

from baq_hft.events import DiffDepth
from baq_hft.execution import (
    AccountConstraints,
    BookSnapshot,
    StressCase,
    maker_queue_fill,
    maker_round_trip,
    midprice_return,
    quote_at_latency,
    run_stress,
    taker_fill,
    taker_round_trip,
)
from baq_hft.run_sim import build_quote_timeline


def quote() -> BookSnapshot:
    return BookSnapshot.from_levels(
        1,
        [(100.0, 1.0), (99.0, 2.0)],
        [(101.0, 1.0), (102.0, 2.0)],
    )


def test_taker_walks_visible_depth() -> None:
    fill = taker_fill(quote(), "LONG", 2.0)
    assert fill.complete
    assert fill.filled_qty == 2.0
    assert fill.vwap is not None
    assert 101.0 < fill.vwap < 102.0
    assert fill.levels_consumed == 2


def test_partial_fill_is_not_marked_complete() -> None:
    fill = taker_fill(quote(), "SHORT", 4.0)
    assert fill.filled_qty == 3.0
    assert not fill.complete
    assert fill.reason == "partial_depth"


def test_round_trip_charges_both_sides() -> None:
    result = taker_round_trip(
        side="LONG",
        entry=quote(),
        exit=quote(),
        qty=1.0,
        latency_ms=100.0,
    )
    assert result.net_pnl < 0
    assert result.fees > 0
    assert abs(result.net_pnl - (result.gross_pnl - result.fees)) < 1e-12


def test_latency_selects_first_eligible_quote() -> None:
    later = BookSnapshot.from_levels(150_000_000, [(99.0, 1.0)], [(100.0, 1.0)])
    eligible = BookSnapshot.from_levels(250_000_000, [(98.0, 1.0)], [(101.0, 1.0)])
    selected = quote_at_latency(
        [later, eligible],
        signal_ns=0,
        latency_ms=200,
    )
    assert selected is eligible


def test_e0_midprice_return() -> None:
    assert abs(midprice_return(100.0, 101.0) - 0.01) < 1e-12


def test_quote_timeline_uses_only_live_books() -> None:
    snapshot = (100, [(100.0, 1.0)], [(101.0, 1.0)])
    diffs = [
        DiffDepth("BTCUSDT", 1, 95, 105, 90, ((100.0, 2.0),), ()),
        DiffDepth("BTCUSDT", 2, 106, 110, 105, (), ((101.0, 0.0),)),
    ]
    quotes = build_quote_timeline(snapshot, diffs, "BTCUSDT")
    assert len(quotes) == 1
    assert quotes[0].source == "capture_diff"


def test_margin_and_min_notional() -> None:
    constraints = AccountConstraints()
    assert not constraints.check_notional(25.0).allowed
    assert constraints.check_notional(100.0).allowed
    assert not constraints.check_notional(300.0).allowed


def test_maker_queue_does_not_fill_on_touch() -> None:
    result = maker_queue_fill(
        side="LONG",
        price=100.0,
        qty=2.0,
        queue_ahead=10.0,
        trade_volume=5.0,
    )
    assert result.filled_qty == 0
    assert result.reason == "queue_not_reached"
    partial = maker_queue_fill(
        side="LONG",
        price=100.0,
        qty=2.0,
        queue_ahead=10.0,
        trade_volume=11.0,
    )
    assert partial.filled_qty == 1.0
    assert not partial.complete


def test_maker_round_trip_requires_both_queues() -> None:
    entry = BookSnapshot.from_levels(1, [(100.0, 2.0)], [(101.0, 2.0)])
    exit_quote = BookSnapshot.from_levels(2, [(101.0, 2.0)], [(102.0, 2.0)])
    result = maker_round_trip(
        entry=entry,
        exit=exit_quote,
        qty=1.0,
        entry_queue_ahead=2.0,
        exit_queue_ahead=2.0,
        entry_trade_volume=3.0,
        exit_trade_volume=3.0,
    )
    assert result.entry.filled_qty == 1.0
    assert result.exit.filled_qty == 1.0
    assert result.net_pnl > 0


def test_stress_is_labelled_assumed() -> None:
    results = run_stress(
        side="LONG",
        entry=quote(),
        exit=quote(),
        qty=1.0,
        cases=[StressCase("wide", spread_multiplier=2.0)],
    )
    assert results[0]["scenario"]["label"] == "ASSUMED"
    assert results[0]["latency_ms"] == 50.0
