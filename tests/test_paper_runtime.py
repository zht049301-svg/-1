"""Paper runtime ledger, risk, resume and reconciliation tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from baq_hft.events import DiffDepth
from baq_hft.obr import OrderBook
from baq_hft.paper_runtime import (
    NoTradeStrategy,
    OneTradeDemoStrategy,
    PaperEngine,
    PaperLedger,
    RiskLimits,
)

SYMBOL = "BTCUSDT"
BASE_NS = 1_700_000_000_000_000_000


def make_book() -> OrderBook:
    book = OrderBook(SYMBOL)
    book.start_buffering()
    # First stored diff is U=1,u=1 and must cover the snapshot id.
    book.apply_snapshot(1, [(100.0, 100.0)], [(100.1, 100.0)])
    return book


def diff(index: int) -> DiffDepth:
    return DiffDepth(
        symbol=SYMBOL,
        E=BASE_NS // 1_000_000 + index * 1_000,
        U=index,
        u=index,
        pu=index - 1,
        bids=((100.0, 100.0),),
        asks=((100.1, 100.0),),
    )


def build_engine(
    tmp_path: Path,
    *,
    strategy=None,
    limits: RiskLimits | None = None,
    session: str = "s1",
    kill_switch: Path | None = None,
    mark_every: int = 3,
) -> tuple[PaperEngine, PaperLedger]:
    ledger = PaperLedger(tmp_path / "ledger.sqlite3")
    engine = PaperEngine(
        session_id=session,
        symbol=SYMBOL,
        book=make_book(),
        strategy=strategy or NoTradeStrategy(),
        ledger=ledger,
        limits=limits or RiskLimits(),
        kill_switch=kill_switch,
        mark_every=mark_every,
    )
    engine.start_or_resume(now_ns=BASE_NS)
    return engine, ledger


def test_no_trade_records_evaluations_and_reconciles(tmp_path: Path) -> None:
    engine, ledger = build_engine(tmp_path)
    summary = engine.run([diff(i) for i in range(1, 11)])
    assert summary["status"] == "RUNNING"
    assert summary["fills"] == 0
    assert summary["decisions"] == 10
    assert summary["last_event_index"] == 9
    reconciliation = ledger.reconcile("s1")
    assert reconciliation["cash_match"]
    assert reconciliation["position_match"]
    assert reconciliation["equity_match"]
    assert reconciliation["recomputed_equity_u"] == pytest.approx(100.0)


def test_demo_round_trip_moves_cash_and_closes_position(tmp_path: Path) -> None:
    strategy = OneTradeDemoStrategy(qty=0.01, hold_events=3)
    engine, ledger = build_engine(tmp_path, strategy=strategy)
    summary = engine.run([diff(i) for i in range(1, 11)])
    assert summary["fills"] == 2
    assert summary["position_qty"] == pytest.approx(0.0, abs=1e-12)
    assert summary["cash_u"] < 100.0
    reconciliation = ledger.reconcile("s1")
    assert reconciliation["position_match"]
    assert reconciliation["equity_match"]
    assert reconciliation["fees_u"] > 0


def test_order_notional_limit_rejects(tmp_path: Path) -> None:
    limits = RiskLimits(max_order_notional_u=1.0, max_position_notional_u=1.0)
    strategy = OneTradeDemoStrategy(qty=0.02, hold_events=3)
    engine, ledger = build_engine(tmp_path, strategy=strategy, limits=limits)
    summary = engine.run([diff(i) for i in range(1, 6)])
    assert summary["fills"] == 0
    rows = ledger.connection.execute(
        "SELECT action, reason FROM decisions WHERE session_id='s1'"
    ).fetchall()
    assert any(row["action"] == "REJECT" for row in rows)
    assert any(row["reason"] == "order_notional_limit" for row in rows)


def test_resume_replays_book_without_duplicate_decisions(tmp_path: Path) -> None:
    first, ledger = build_engine(tmp_path)
    first.run([diff(i) for i in range(1, 6)])
    assert ledger.counts("s1")["decisions"] == 5

    second = PaperEngine(
        session_id="s1",
        symbol=SYMBOL,
        book=make_book(),
        strategy=NoTradeStrategy(),
        ledger=ledger,
        limits=RiskLimits(),
        mark_every=3,
    )
    assert second.start_or_resume() == "RESUMED"
    summary = second.run([diff(i) for i in range(1, 11)])
    assert summary["processed_events"] == 5
    assert summary["last_event_index"] == 9
    assert ledger.counts("s1")["decisions"] == 10
    assert ledger.reconcile("s1")["equity_match"]


def test_daily_loss_halts(tmp_path: Path) -> None:
    limits = RiskLimits(
        max_order_notional_u=500.0,
        max_position_notional_u=500.0,
        max_daily_loss_u=0.01,
    )
    strategy = OneTradeDemoStrategy(qty=1.0, hold_events=50)
    engine, ledger = build_engine(tmp_path, strategy=strategy, limits=limits)
    summary = engine.run([diff(i) for i in range(1, 6)])
    assert summary["status"] == "HALTED_DAILY_LOSS"
    assert ledger.reconcile("s1")["equity_match"]


def test_kill_switch_stops_before_decision(tmp_path: Path) -> None:
    halt = tmp_path / "HALT"
    halt.write_text("stop", encoding="utf-8")
    engine, ledger = build_engine(tmp_path, kill_switch=halt)
    summary = engine.run([diff(i) for i in range(1, 6)])
    assert summary["status"] == "KILL_SWITCH"
    assert summary["decisions"] == 1
    assert ledger.counts("s1")["fills"] == 0
